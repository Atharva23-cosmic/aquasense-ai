"""Database seeding for Pune pilot localities, standards, devices, demo samples, and ML metadata."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import MODEL_REPORT_PATH, PARAMETER_STANDARDS, SENSOR_STATUS_VALUE
from app.database.models import (
    AuditLog,
    ModelMetadata,
    SampleLocation,
    SensorCalibration,
    SensorDevice,
    WaterQualityStandard,
    WaterSample,
    WeatherObservation,
)
from app.schemas.sample import SampleAssessRequest
from app.services.sample_service import assess_and_optionally_save

PUNE_PILOT_LOCALITIES = [
    ("Shivajinagar", "PMC-01", 18.5308, 73.8475),
    ("Kothrud", "PMC-02", 18.5074, 73.8077),
    ("Katraj", "PMC-03", 18.4529, 73.8652),
    ("Kondhwa (Near TCOER)", "PMC-04", 18.4660, 73.8903),
    ("Hadapsar", "PMC-05", 18.5089, 73.9260),
    ("Hinjewadi", "PCMC-01", 18.5913, 73.7389),
    ("Kharadi", "PMC-06", 18.5538, 73.9477),
    ("Pimpri-Chinchwad", "PCMC-02", 18.6298, 73.7997),
    ("Sinhagad Road", "PMC-07", 18.4775, 73.8214),
    ("Baner", "PMC-08", 18.5590, 73.7868),
]

DEMO_PUNE_SAMPLES = [
    ("Shivajinagar", "Tap", 7.25, 210.0, 0.7, 23.4, 96),
    ("Kothrud", "Tap", 7.40, 245.0, 0.9, 24.1, 84),
    ("Katraj", "Borewell", 7.65, 680.0, 2.2, 26.2, 72),
    ("Kondhwa (Near TCOER)", "Tap", 7.18, 290.0, 0.8, 24.0, 64),
    ("Hadapsar", "Borewell", 7.80, 920.0, 3.4, 27.5, 56),
    ("Hinjewadi", "Tap", 7.30, 310.0, 1.4, 25.4, 48),
    ("Kharadi", "River", 6.35, 1180.0, 8.6, 29.8, 42),
    ("Pimpri-Chinchwad", "Tap", 7.12, 265.0, 0.85, 23.8, 36),
    ("Sinhagad Road", "Well", 6.95, 540.0, 2.9, 25.8, 30),
    ("Baner", "Tap", 7.45, 225.0, 0.65, 23.2, 24),
    ("Katraj", "Well", 6.20, 2150.0, 7.2, 28.9, 18),
    ("Kondhwa (Near TCOER)", "Borewell", 7.55, 610.0, 1.8, 26.5, 12),
    ("Shivajinagar", "Tap", 7.28, 198.0, 0.6, 23.1, 6),
    ("Hadapsar", "River", 8.72, 1650.0, 11.4, 32.6, 3),
]


def seed_standards(db: Session) -> None:
    if db.query(WaterQualityStandard).count() > 0:
        return
    for param, cfg in PARAMETER_STANDARDS.items():
        db.add(
            WaterQualityStandard(
                parameter=param,
                label=cfg["label"],
                unit=cfg["unit"],
                acceptable_min=cfg.get("acceptable_min", cfg.get("operational_min")),
                acceptable_max=cfg.get("acceptable_max", cfg.get("operational_max")),
                permissible_min=cfg.get("high_risk_min"),
                permissible_max=cfg.get("permissible_max", cfg.get("high_risk_max")),
                caution_low=cfg.get("caution_low"),
                caution_high=cfg.get("caution_high"),
                acceptable_range_text=cfg["acceptable_range"],
                source_citation=cfg["source"],
                is_active=True,
            )
        )
    db.commit()


def seed_initial_data(db: Session) -> None:
    """Idempotently seed standards, Pune locations, Phase-2 device stubs, demo samples, and ML metadata."""
    seed_standards(db)

    existing_locs = db.query(SampleLocation).count()
    loc_by_name: dict[str, SampleLocation] = {}

    if existing_locs == 0:
        for name, ward_code, lat, lon in PUNE_PILOT_LOCALITIES:
            loc = SampleLocation(
                region="Pune, Maharashtra",
                locality_name=name,
                ward_code=ward_code,
                latitude=lat,
                longitude=lon,
                is_pune_pilot=True,
                is_verified_geo=(18.0 <= lat <= 19.5 and 73.3 <= lon <= 75.2),
                location_origin="CURATED_PUNE",
            )
            db.add(loc)
            db.flush()
            loc_by_name[name] = loc
        db.commit()
    else:
        for loc in db.query(SampleLocation).all():
            loc_by_name[loc.locality_name] = loc

    # Phase-2 planned ESP32 prototype node registry (honestly flagged Pending)
    if db.query(SensorDevice).count() == 0:
        kondhwa = loc_by_name.get("Kondhwa (Near TCOER)")
        dev = SensorDevice(
            device_code="ESP32-PUNE-01",
            location_id=kondhwa.id if kondhwa else None,
            microcontroller="ESP32-WROOM-32",
            telemetry_mode="Manual",
            connection_status=SENSOR_STATUS_VALUE,
            firmware_version="Phase-2-Planned",
        )
        db.add(dev)
        db.flush()
        for param in ("ph", "tds_mg_l", "turbidity_ntu", "temperature_c"):
            db.add(
                SensorCalibration(
                    device_id=dev.id,
                    parameter=param,
                    offset_value=0.0,
                    slope_factor=1.0,
                    notes="Pending Phase-2 bench calibration before hardware deployment.",
                )
            )
        db.commit()

    # Seed reference weather baseline row for Kondhwa (Phase-2 ready)
    if db.query(WeatherObservation).count() == 0:
        kondhwa = loc_by_name.get("Kondhwa (Near TCOER)")
        if kondhwa:
            db.add(
                WeatherObservation(
                    location_id=kondhwa.id,
                    observed_date=datetime.now(timezone.utc).date(),
                    avg_temperature_c=27.5,
                    rainfall_mm=0.0,
                    humidity_pct=54.0,
                    flooding_flag=False,
                    source="Seeded Pune Baseline (Phase-2 Weather Hook)",
                )
            )
            db.commit()

    sync_model_metadata(db)

    if db.query(WaterSample).count() == 0:
        now = datetime.now(timezone.utc)
        for locality, source, ph, tds, turb, temp, hours_ago in DEMO_PUNE_SAMPLES:
            loc = loc_by_name.get(locality)
            req = SampleAssessRequest(
                ph=ph,
                tds_mg_l=tds,
                turbidity_ntu=turb,
                temperature_c=temp,
                water_source=source,  # type: ignore[arg-type]
                location_id=loc.id if loc else None,
                region="Pune, Maharashtra",
                locality_name=locality,
                latitude=loc.latitude if loc else None,
                longitude=loc.longitude if loc else None,
                save_to_db=True,
            )
            assess_and_optionally_save(
                db=db,
                req=req,
                data_origin="DEMO_PUNE",
                collected_at=now - timedelta(hours=hours_ago),
            )
        db.add(
            AuditLog(
                actor_label="system_seed",
                action="INITIAL_SEED",
                entity_type="system",
                details={"pune_localities": len(PUNE_PILOT_LOCALITIES), "demo_samples": len(DEMO_PUNE_SAMPLES)},
            )
        )
        db.commit()


def sync_model_metadata(db: Session) -> None:
    """Synchronize model_metadata table from ml/saved_models/model_report.json."""
    if not MODEL_REPORT_PATH.exists():
        return
    report = json.loads(MODEL_REPORT_PATH.read_text(encoding="utf-8"))
    if db.query(ModelMetadata).count() > 0:
        return

    selected = report.get("selected_model")
    for model_name, details in report.get("models", {}).items():
        meta = ModelMetadata(
            model_name=model_name,
            model_version="1.0.0",
            task_description="Synthetic CSV WQI-Band Benchmark (WQI >= 60 vs <= 45)",
            dataset_name=report["dataset_name"],
            dataset_total_rows=report["dataset_total_rows"],
            sampled_rows_used=report["sampled_rows_used"],
            train_size=report["train_size"],
            test_size=report["test_size"],
            features=report["features_used"],
            metrics={**details["test_metrics"], "cv_5fold": details["cv_5fold"]},
            confusion_matrix=details["confusion_matrix"],
            feature_importance=details["permutation_importance"],
            limitation_notice=report["scientific_limitation_notice"],
            artifact_path=report.get("saved_model_path"),
            is_active=(model_name == selected),
        )
        db.add(meta)
    db.commit()
