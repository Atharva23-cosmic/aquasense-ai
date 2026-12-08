"""Water sample assessment, persistence, filtering, audit logging, and CSV export service."""

from __future__ import annotations

import csv
import io
import uuid
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import desc, or_, text
from sqlalchemy.orm import Session, joinedload

from app.config import IS_POSTGRES
from app.database.models import AuditLog, ModelMetadata, PredictionResult, SampleLocation, WaterSample
from app.schemas.sample import (
    PredictionDetailSchema,
    SampleAssessRequest,
    SampleAssessResponse,
    SampleRecordSchema,
)
from app.services.alert_service import generate_alerts_for_sample
from app.services.ml_service import ml_service
from app.services.standards_engine import evaluate_parameters

DISCLAIMER_TEXT = (
    "Advisory screening only based on BIS IS 10500:2012 / WHO physicochemical reference ranges. "
    "Not a certified laboratory drinking-water potability test."
)


def _is_pune_bbox(lat: float | None, lon: float | None) -> bool:
    if lat is None or lon is None:
        return False
    return 18.0 <= lat <= 19.5 and 73.3 <= lon <= 75.2


def _allocate_sample_code(db: Session) -> str:
    """Concurrency-safe sample code using Postgres SEQUENCE (or flush-based fallback on SQLite)."""
    dialect_name = db.get_bind().dialect.name if db.get_bind() is not None else ("postgresql" if IS_POSTGRES else "sqlite")
    if dialect_name == "postgresql":
        seq_val = db.execute(text("SELECT nextval('public.water_sample_code_seq')")).scalar_one()
        return f"AQ-2026-{int(seq_val):04d}"
    return f"TMP-{uuid.uuid4().hex[:12]}"


def log_audit_event(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: str | int | None = None,
    details: dict | None = None,
    actor_label: str = "api_user",
) -> None:
    db.add(
        AuditLog(
            actor_label=actor_label,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            details=details or {},
        )
    )


def _resolve_location(
    db: Session, req: SampleAssessRequest
) -> tuple[SampleLocation | None, str, float | None, float | None]:
    loc: SampleLocation | None = None
    if req.location_id is not None:
        loc = db.query(SampleLocation).filter(SampleLocation.id == req.location_id).first()

    if loc is None and req.locality_name:
        loc = (
            db.query(SampleLocation)
            .filter(
                SampleLocation.locality_name.ilike(req.locality_name.strip()),
                SampleLocation.region.ilike(req.region.strip()),
            )
            .first()
        )

    if loc is None and req.save_to_db:
        is_pune = "pune" in req.region.lower()
        loc = SampleLocation(
            region=req.region.strip(),
            locality_name=req.locality_name.strip(),
            latitude=req.latitude,
            longitude=req.longitude,
            is_pune_pilot=is_pune,
            is_verified_geo=_is_pune_bbox(req.latitude, req.longitude),
            location_origin="USER_CUSTOM",
        )
        db.add(loc)
        db.flush()

    if loc is not None:
        label = f"{loc.locality_name}, {loc.region}"
        lat = req.latitude if req.latitude is not None else loc.latitude
        lon = req.longitude if req.longitude is not None else loc.longitude
        return loc, label, lat, lon

    label = f"{req.locality_name.strip()}, {req.region.strip()}"
    return None, label, req.latitude, req.longitude


def _to_sample_schema(sample: WaterSample) -> SampleRecordSchema:
    pred_schema = None
    if sample.prediction is not None:
        p = sample.prediction
        checks = p.parameter_checks if isinstance(p.parameter_checks, list) else []
        pred_schema = PredictionDetailSchema(
            assessment_status=p.assessment_status,  # type: ignore[arg-type]
            assessment_basis=p.assessment_basis,
            ml_potability_status=p.ml_potability_status,
            ml_benchmark_band=p.ml_benchmark_band,
            ml_benchmark_confidence=p.ml_benchmark_confidence,
            explanation_text=p.explanation_text,
            parameter_checks=checks,
            is_certified_test=p.is_certified_test,
            disclaimer=DISCLAIMER_TEXT,
            predicted_at=p.predicted_at,
        )

    return SampleRecordSchema(
        id=sample.id,
        sample_code=sample.sample_code,
        location_id=sample.location_id,
        location_label=sample.location_label,
        latitude=sample.latitude,
        longitude=sample.longitude,
        water_source=sample.water_source,
        ph=sample.ph,
        tds_mg_l=sample.tds_mg_l,
        turbidity_ntu=sample.turbidity_ntu,
        temperature_c=sample.temperature_c,
        data_origin=sample.data_origin,
        collected_at=sample.collected_at,
        prediction=pred_schema,
    )


def assess_and_optionally_save(
    db: Session,
    req: SampleAssessRequest,
    data_origin: str = "USER_MANUAL",
    collected_at: datetime | None = None,
) -> SampleAssessResponse:
    now = collected_at or datetime.now(timezone.utc)
    status, checks, summary = evaluate_parameters(
        ph=req.ph,
        tds_mg_l=req.tds_mg_l,
        turbidity_ntu=req.turbidity_ntu,
        temperature_c=req.temperature_c,
    )
    ml_band, ml_conf = ml_service.predict_benchmark_band(
        ph=req.ph,
        tds_mg_l=req.tds_mg_l,
        turbidity_ntu=req.turbidity_ntu,
        temperature_c=req.temperature_c,
        water_source=req.water_source,
    )

    checks_dicts = [asdict(c) for c in checks]
    ml_potability_status = "Assessment Unavailable"
    basis = "HYBRID_STANDARDS_AND_BENCHMARK" if ml_band else "BIS_WHO_STANDARDS"

    full_explanation = (
        f"{summary} "
        "Note: Certified ML potability classification is 'Assessment Unavailable' because the source "
        "dataset lacks verified lab potability ground truth."
    )
    if ml_band is not None:
        full_explanation += (
            f" Experimental CSV benchmark (RF/XGBoost WQI-band): {ml_band}"
            + (f" ({ml_conf * 100:.1f}% confidence)." if ml_conf is not None else ".")
        )

    pred_detail = PredictionDetailSchema(
        assessment_status=status,  # type: ignore[arg-type]
        assessment_basis=basis,
        ml_potability_status=ml_potability_status,
        ml_benchmark_band=ml_band,
        ml_benchmark_confidence=ml_conf,
        explanation_text=full_explanation,
        parameter_checks=checks_dicts,  # type: ignore[arg-type]
        is_certified_test=False,
        disclaimer=DISCLAIMER_TEXT,
        predicted_at=now,
    )

    if not req.save_to_db:
        return SampleAssessResponse(saved=False, sample=None, prediction=pred_detail, alerts_triggered=0)

    loc, loc_label, lat, lon = _resolve_location(db, req)
    sample = WaterSample(
        sample_code=_allocate_sample_code(db),
        location_id=loc.id if loc else None,
        location_label=loc_label,
        latitude=lat,
        longitude=lon,
        is_pune_bbox_verified=_is_pune_bbox(lat, lon),
        water_source=req.water_source,
        ph=round(req.ph, 2),
        tds_mg_l=round(req.tds_mg_l, 2),
        turbidity_ntu=round(req.turbidity_ntu, 2),
        temperature_c=round(req.temperature_c, 2),
        data_origin=data_origin,
        collected_at=now,
        created_at=now,
    )
    db.add(sample)
    db.flush()

    if sample.sample_code.startswith("TMP-"):
        sample.sample_code = f"AQ-2026-{sample.id:04d}"

    active_model = db.query(ModelMetadata.id).filter(ModelMetadata.is_active == True).first()  # noqa: E712
    pred_row = PredictionResult(
        sample_id=sample.id,
        model_id=active_model[0] if active_model else None,
        assessment_status=status,
        assessment_basis=basis,
        ml_benchmark_band=ml_band,
        ml_benchmark_confidence=ml_conf,
        ml_potability_status=ml_potability_status,
        parameter_checks=checks_dicts,
        explanation_text=full_explanation,
        is_certified_test=False,
        predicted_at=now,
    )
    db.add(pred_row)
    alerts = generate_alerts_for_sample(db, sample, status, checks)

    if data_origin == "USER_MANUAL":
        log_audit_event(
            db=db,
            action="CREATE_SAMPLE",
            entity_type="water_samples",
            entity_id=sample.sample_code,
            details={"status": status, "location": loc_label, "alerts": len(alerts)},
        )

    db.commit()
    db.refresh(sample)

    return SampleAssessResponse(
        saved=True,
        sample=_to_sample_schema(sample),
        prediction=pred_detail,
        alerts_triggered=len(alerts),
    )


def query_samples(
    db: Session,
    location_id: int | None = None,
    locality: str | None = None,
    water_source: str | None = None,
    status: str | None = None,
    data_origin: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[int, list[SampleRecordSchema]]:
    query = (
        db.query(WaterSample)
        .options(joinedload(WaterSample.prediction))
        .outerjoin(PredictionResult, WaterSample.id == PredictionResult.sample_id)
    )

    if location_id is not None:
        query = query.filter(WaterSample.location_id == location_id)
    if locality:
        query = query.filter(WaterSample.location_label.ilike(f"%{locality.strip()}%"))
    if water_source:
        query = query.filter(WaterSample.water_source == water_source)
    if status:
        query = query.filter(PredictionResult.assessment_status == status)
    if data_origin and data_origin.upper() != "ALL":
        query = query.filter(WaterSample.data_origin == data_origin.upper())
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                WaterSample.sample_code.ilike(term),
                WaterSample.location_label.ilike(term),
                WaterSample.water_source.ilike(term),
            )
        )
    if date_from:
        try:
            dt_from = datetime.fromisoformat(date_from)
            query = query.filter(WaterSample.collected_at >= dt_from)
        except ValueError:
            pass
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to)
            query = query.filter(WaterSample.collected_at <= dt_to)
        except ValueError:
            pass

    total = query.count()
    offset = max(0, (page - 1) * page_size)
    rows = query.order_by(desc(WaterSample.collected_at), desc(WaterSample.id)).offset(offset).limit(page_size).all()
    return total, [_to_sample_schema(r) for r in rows]


def export_samples_csv(
    db: Session,
    location_id: int | None = None,
    locality: str | None = None,
    water_source: str | None = None,
    status: str | None = None,
    data_origin: str | None = None,
    search: str | None = None,
) -> str:
    _, items = query_samples(
        db=db,
        location_id=location_id,
        locality=locality,
        water_source=water_source,
        status=status,
        data_origin=data_origin,
        search=search,
        page=1,
        page_size=50000,
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "sample_code",
            "collected_at",
            "location_label",
            "latitude",
            "longitude",
            "water_source",
            "ph",
            "tds_mg_l",
            "turbidity_ntu",
            "temperature_c",
            "assessment_status",
            "ml_potability_status",
            "ml_benchmark_band",
            "data_origin",
            "is_certified_test",
        ]
    )
    for s in items:
        writer.writerow(
            [
                s.sample_code,
                s.collected_at.isoformat(),
                s.location_label,
                s.latitude if s.latitude is not None else "",
                s.longitude if s.longitude is not None else "",
                s.water_source,
                s.ph,
                s.tds_mg_l,
                s.turbidity_ntu,
                s.temperature_c,
                s.prediction.assessment_status if s.prediction else "Assessment Unavailable",
                s.prediction.ml_potability_status if s.prediction else "Assessment Unavailable",
                s.prediction.ml_benchmark_band if s.prediction and s.prediction.ml_benchmark_band else "",
                s.data_origin,
                s.prediction.is_certified_test if s.prediction else False,
            ]
        )
    return buf.getvalue()
