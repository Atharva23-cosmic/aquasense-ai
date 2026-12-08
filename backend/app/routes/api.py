"""FastAPI REST API routes for AquaSense AI (Phase 1 + Supabase Postgres Backend)."""

from __future__ import annotations

import math
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, text
from sqlalchemy.orm import Session, joinedload

from app.config import DATABASE_BACKEND, IS_POSTGRES, PARAMETER_STANDARDS, SENSOR_STATUS_VALUE
from app.database.connection import get_db
from app.database.models import (
    Alert,
    AuditLog,
    PredictionResult,
    SampleLocation,
    SensorCalibration,
    SensorDevice,
    WaterQualityStandard,
    WaterSample,
    WeatherObservation,
)
from app.schemas.monitoring import (
    AlertOut,
    DashboardOverviewOut,
    LocationCreate,
    LocationOut,
    LocationTrendPoint,
    LocationTrendsOut,
    SensorParamInfo,
    SensorStatusOut,
)
from app.schemas.sample import SampleAssessRequest, SampleAssessResponse, SampleListResponse
from app.services.alert_service import list_alerts
from app.services.dashboard_service import get_overview_stats
from app.services.ml_service import ml_service
from app.services.sample_service import (
    _is_pune_bbox,
    assess_and_optionally_save,
    export_samples_csv,
    log_audit_event,
    query_samples,
)

router = APIRouter(prefix="/api/v1")


class WeatherCreate(BaseModel):
    location_id: int
    observed_date: date
    avg_temperature_c: float | None = Field(default=None, ge=-20.0, le=60.0)
    rainfall_mm: float | None = Field(default=None, ge=0.0, le=2000.0)
    humidity_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    flooding_flag: bool = False
    source: str = "Manual / IMD Reference"


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "service": "AquaSense AI Backend",
        "phase": "Phase 1 (Software Prototype)",
        "database_backend": DATABASE_BACKEND,
        "db_connected": db_ok,
        "ml_benchmark_ready": ml_service.is_ready,
    }


@router.get("/dashboard/overview", response_model=DashboardOverviewOut)
def dashboard_overview(
    origin: str = Query(default="ALL", description="ALL | USER_MANUAL | DEMO_PUNE"),
    db: Session = Depends(get_db),
):
    return get_overview_stats(db=db, origin_filter=origin)


@router.post("/predictions/assess", response_model=SampleAssessResponse)
def assess_water_sample(req: SampleAssessRequest, db: Session = Depends(get_db)):
    return assess_and_optionally_save(db=db, req=req, data_origin="USER_MANUAL")


@router.post("/samples", response_model=SampleAssessResponse)
def create_water_sample(req: SampleAssessRequest, db: Session = Depends(get_db)):
    req.save_to_db = True
    return assess_and_optionally_save(db=db, req=req, data_origin="USER_MANUAL")


@router.get("/samples", response_model=SampleListResponse)
def get_samples(
    location_id: int | None = None,
    locality: str | None = None,
    water_source: str | None = None,
    status: str | None = None,
    data_origin: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    total, items = query_samples(
        db=db,
        location_id=location_id,
        locality=locality,
        water_source=water_source,
        status=status,
        data_origin=data_origin,
        search=search,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    return SampleListResponse(total=total, page=page, page_size=page_size, items=items)


@router.get("/samples/export")
def export_samples(
    location_id: int | None = None,
    locality: str | None = None,
    water_source: str | None = None,
    status: str | None = None,
    data_origin: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    csv_text = export_samples_csv(
        db=db,
        location_id=location_id,
        locality=locality,
        water_source=water_source,
        status=status,
        data_origin=data_origin,
        search=search,
    )
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="aquasense_samples_export.csv"'},
    )


@router.get("/locations", response_model=list[LocationOut])
def get_locations(
    pune_only: bool = False,
    origin: str = Query(default="ALL", description="ALL | USER_MANUAL | DEMO_PUNE"),
    db: Session = Depends(get_db),
):
    loc_q = db.query(SampleLocation)
    if pune_only:
        loc_q = loc_q.filter(SampleLocation.is_pune_pilot == True)  # noqa: E712
    locs = loc_q.order_by(SampleLocation.is_pune_pilot.desc(), SampleLocation.locality_name.asc()).all()
    if not locs:
        return []

    origin_up = origin.upper()
    count_q = db.query(
        WaterSample.location_id,
        func.count(WaterSample.id),
        func.max(WaterSample.collected_at),
    ).filter(WaterSample.location_id.isnot(None))
    if origin_up in ("USER_MANUAL", "DEMO_PUNE"):
        count_q = count_q.filter(WaterSample.data_origin == origin_up)

    stats_by_loc: dict[int, tuple[int, datetime | None]] = {
        int(loc_id): (int(cnt), latest_dt)
        for loc_id, cnt, latest_dt in count_q.group_by(WaterSample.location_id).all()
    }

    # Fetch latest status per location in one query ordered newest-first
    latest_q = (
        db.query(WaterSample.location_id, PredictionResult.assessment_status)
        .join(PredictionResult, PredictionResult.sample_id == WaterSample.id)
        .filter(WaterSample.location_id.isnot(None))
    )
    if origin_up in ("USER_MANUAL", "DEMO_PUNE"):
        latest_q = latest_q.filter(WaterSample.data_origin == origin_up)

    latest_status_by_loc: dict[int, str] = {}
    for loc_id, st in latest_q.order_by(desc(WaterSample.collected_at), desc(WaterSample.id)).all():
        lid = int(loc_id)
        if lid not in latest_status_by_loc:
            latest_status_by_loc[lid] = st

    return [
        LocationOut(
            id=loc.id,
            region=loc.region,
            locality_name=loc.locality_name,
            latitude=loc.latitude,
            longitude=loc.longitude,
            is_pune_pilot=loc.is_pune_pilot,
            location_origin=loc.location_origin,
            sample_count=stats_by_loc.get(loc.id, (0, None))[0],
            latest_status=latest_status_by_loc.get(loc.id),
            latest_sample_at=stats_by_loc.get(loc.id, (0, None))[1],
        )
        for loc in locs
    ]


@router.get("/locations/nearby")
def get_nearby_locations(
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
    radius_km: float = Query(default=5.0, gt=0.0, le=100.0),
    db: Session = Depends(get_db),
):
    """Find monitored locations within radius_km (PostGIS ST_DWithin on Supabase, Haversine on SQLite)."""
    dialect_name = db.get_bind().dialect.name if db.get_bind() is not None else ("postgresql" if IS_POSTGRES else "sqlite")
    if dialect_name == "postgresql":
        rows = db.execute(
            text(
                """
                SELECT id, region, locality_name, ward_code, latitude, longitude, is_verified_geo,
                       round((extensions.ST_Distance(
                         location_point,
                         extensions.ST_SetSRID(extensions.ST_MakePoint(:lon, :lat), 4326)::extensions.geography
                       ) / 1000.0)::numeric, 2) AS distance_km
                FROM public.sample_locations
                WHERE location_point IS NOT NULL
                  AND extensions.ST_DWithin(
                    location_point,
                    extensions.ST_SetSRID(extensions.ST_MakePoint(:lon, :lat), 4326)::extensions.geography,
                    :radius_m
                  )
                ORDER BY distance_km ASC
                """
            ),
            {"lat": lat, "lon": lon, "radius_m": radius_km * 1000.0},
        ).mappings().all()
        return {"engine": "postgis", "radius_km": radius_km, "items": [dict(r) for r in rows]}

    def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
        return 2 * r * math.asin(math.sqrt(a))

    locs = db.query(SampleLocation).filter(SampleLocation.latitude.isnot(None), SampleLocation.longitude.isnot(None)).all()
    items = []
    for l in locs:
        dist = haversine(lat, lon, l.latitude, l.longitude)  # type: ignore[arg-type]
        if dist <= radius_km:
            items.append(
                {
                    "id": l.id,
                    "region": l.region,
                    "locality_name": l.locality_name,
                    "ward_code": l.ward_code,
                    "latitude": l.latitude,
                    "longitude": l.longitude,
                    "is_verified_geo": l.is_verified_geo,
                    "distance_km": round(dist, 2),
                }
            )
    items.sort(key=lambda x: x["distance_km"])
    return {"engine": "haversine_sqlite", "radius_km": radius_km, "items": items}


@router.post("/locations", response_model=LocationOut)
def create_location(payload: LocationCreate, db: Session = Depends(get_db)):
    existing = (
        db.query(SampleLocation)
        .filter(
            SampleLocation.locality_name.ilike(payload.locality_name.strip()),
            SampleLocation.region.ilike(payload.region.strip()),
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Location already exists for this region.")

    loc = SampleLocation(
        region=payload.region.strip(),
        locality_name=payload.locality_name.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        is_pune_pilot=payload.is_pune_pilot,
        is_verified_geo=_is_pune_bbox(payload.latitude, payload.longitude),
        location_origin="USER_CUSTOM",
    )
    db.add(loc)
    db.flush()
    log_audit_event(
        db=db,
        action="CREATE_LOCATION",
        entity_type="sample_locations",
        entity_id=loc.id,
        details={"locality": loc.locality_name, "region": loc.region},
    )
    db.commit()
    db.refresh(loc)
    return LocationOut(
        id=loc.id,
        region=loc.region,
        locality_name=loc.locality_name,
        latitude=loc.latitude,
        longitude=loc.longitude,
        is_pune_pilot=loc.is_pune_pilot,
        location_origin=loc.location_origin,
        sample_count=0,
    )


@router.get("/locations/{location_id}/trends", response_model=LocationTrendsOut)
def get_location_trends(location_id: int, db: Session = Depends(get_db)):
    loc = db.query(SampleLocation).filter(SampleLocation.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found.")

    samples = (
        db.query(WaterSample)
        .options(joinedload(WaterSample.prediction))
        .filter(WaterSample.location_id == location_id)
        .order_by(WaterSample.collected_at.asc(), WaterSample.id.asc())
        .all()
    )

    points = [
        LocationTrendPoint(
            sample_code=s.sample_code,
            collected_at=s.collected_at,
            ph=s.ph,
            tds_mg_l=s.tds_mg_l,
            turbidity_ntu=s.turbidity_ntu,
            temperature_c=s.temperature_c,
            assessment_status=s.prediction.assessment_status if s.prediction else "Assessment Unavailable",
            data_origin=s.data_origin,
        )
        for s in samples
    ]
    loc_out = LocationOut(
        id=loc.id,
        region=loc.region,
        locality_name=loc.locality_name,
        latitude=loc.latitude,
        longitude=loc.longitude,
        is_pune_pilot=loc.is_pune_pilot,
        location_origin=loc.location_origin,
        sample_count=len(points),
        latest_status=points[-1].assessment_status if points else None,
        latest_sample_at=points[-1].collected_at if points else None,
    )
    return LocationTrendsOut(
        location=loc_out,
        sufficient_for_trend=len(points) >= 2,
        points=points,
    )


@router.get("/alerts", response_model=list[AlertOut])
def get_alerts(
    severity: str | None = None,
    parameter: str | None = None,
    location_id: int | None = None,
    acknowledged: bool | None = None,
    data_origin: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return list_alerts(
        db=db,
        severity=severity,
        parameter=parameter,
        location_id=location_id,
        acknowledged=acknowledged,
        data_origin=data_origin,
        limit=limit,
    )


@router.patch("/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.is_acknowledged = True
    alert.acknowledged_at = datetime.now(timezone.utc)
    log_audit_event(
        db=db,
        action="ACK_ALERT",
        entity_type="alerts",
        entity_id=alert.id,
        details={"parameter": alert.parameter, "severity": alert.severity},
    )
    db.commit()
    return {"id": alert.id, "is_acknowledged": True, "acknowledged_at": alert.acknowledged_at}


@router.get("/sensors/status", response_model=SensorStatusOut)
def get_sensors_status():
    return SensorStatusOut(
        hardware_platform="ESP32 Microcontroller + Multi-Parameter Probe Array (Planned Phase 2)",
        connection_status=SENSOR_STATUS_VALUE,
        phase_note=(
            "Phase 1 operates strictly on manual water sample entry and clearly labelled Pune demonstration records. "
            "Hardware probe drivers and Wi-Fi/LoRa telemetry ingestion are deferred to Phase 2."
        ),
        parameters=[
            SensorParamInfo(
                parameter="ph",
                label="pH Sensor",
                unit=PARAMETER_STANDARDS["ph"]["unit"],
                planned_sensor="Analog Glass-Electrode pH Probe (BNC / ESP32 ADC)",
                operating_range="0.0 – 14.0 pH",
                reference_limit="6.5 – 8.5 pH (BIS IS 10500:2012)",
                current_mode="Manual Input / Demo Values",
                connection_status=SENSOR_STATUS_VALUE,
            ),
            SensorParamInfo(
                parameter="tds_mg_l",
                label="TDS / Electrical Conductivity Sensor",
                unit=PARAMETER_STANDARDS["tds_mg_l"]["unit"],
                planned_sensor="Gravity TDS Meter (EC-to-TDS Temperature Compensated)",
                operating_range="0 – 2000+ mg/L",
                reference_limit="≤ 500 mg/L acceptable, ≤ 2000 mg/L permissible (BIS IS 10500:2012)",
                current_mode="Manual Input / Demo Values",
                connection_status=SENSOR_STATUS_VALUE,
            ),
            SensorParamInfo(
                parameter="turbidity_ntu",
                label="Optical Turbidity Sensor",
                unit=PARAMETER_STANDARDS["turbidity_ntu"]["unit"],
                planned_sensor="Optical Backscatter / Nephelometric Turbidity Transducer",
                operating_range="0 – 1000 NTU",
                reference_limit="≤ 1.0 NTU acceptable, ≤ 5.0 NTU permissible (BIS IS 10500:2012)",
                current_mode="Manual Input / Demo Values",
                connection_status=SENSOR_STATUS_VALUE,
            ),
            SensorParamInfo(
                parameter="temperature_c",
                label="Water Temperature Sensor",
                unit=PARAMETER_STANDARDS["temperature_c"]["unit"],
                planned_sensor="DS18B20 Waterproof Digital Temperature Probe",
                operating_range="-10 – 85 °C",
                reference_limit="10.0 – 25.0 °C operational reference (WHO GDWQ)",
                current_mode="Manual Input / Demo Values",
                connection_status=SENSOR_STATUS_VALUE,
            ),
        ],
    )


@router.get("/standards")
def get_standards(db: Session = Depends(get_db)):
    rows = db.query(WaterQualityStandard).filter(WaterQualityStandard.is_active == True).all()  # noqa: E712
    return [
        {
            "parameter": r.parameter,
            "label": r.label,
            "unit": r.unit,
            "acceptable_min": r.acceptable_min,
            "acceptable_max": r.acceptable_max,
            "permissible_max": r.permissible_max,
            "acceptable_range_text": r.acceptable_range_text,
            "source_citation": r.source_citation,
        }
        for r in rows
    ]


@router.get("/devices")
def get_devices(db: Session = Depends(get_db)):
    devs = db.query(SensorDevice).all()
    return [
        {
            "id": d.id,
            "device_code": d.device_code,
            "location_id": d.location_id,
            "microcontroller": d.microcontroller,
            "telemetry_mode": d.telemetry_mode,
            "connection_status": d.connection_status,
            "firmware_version": d.firmware_version,
            "last_heartbeat_at": d.last_heartbeat_at,
        }
        for d in devs
    ]


@router.get("/devices/{device_code}/calibrations")
def get_device_calibrations(device_code: str, db: Session = Depends(get_db)):
    dev = db.query(SensorDevice).filter(SensorDevice.device_code == device_code).first()
    if not dev:
        raise HTTPException(status_code=404, detail="Sensor device not found.")
    cals = db.query(SensorCalibration).filter(SensorCalibration.device_id == dev.id).all()
    return {
        "device_code": dev.device_code,
        "connection_status": dev.connection_status,
        "calibrations": [
            {
                "parameter": c.parameter,
                "offset_value": c.offset_value,
                "slope_factor": c.slope_factor,
                "calibrated_at": c.calibrated_at,
                "notes": c.notes,
            }
            for c in cals
        ],
    }


@router.get("/weather")
def list_weather(location_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(WeatherObservation)
    if location_id is not None:
        q = q.filter(WeatherObservation.location_id == location_id)
    rows = q.order_by(desc(WeatherObservation.observed_date)).limit(100).all()
    return [
        {
            "id": r.id,
            "location_id": r.location_id,
            "observed_date": r.observed_date,
            "avg_temperature_c": r.avg_temperature_c,
            "rainfall_mm": r.rainfall_mm,
            "humidity_pct": r.humidity_pct,
            "flooding_flag": r.flooding_flag,
            "source": r.source,
        }
        for r in rows
    ]


@router.post("/weather")
def create_weather_observation(payload: WeatherCreate, db: Session = Depends(get_db)):
    loc = db.query(SampleLocation).filter(SampleLocation.id == payload.location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found.")
    obs = WeatherObservation(
        location_id=payload.location_id,
        observed_date=payload.observed_date,
        avg_temperature_c=payload.avg_temperature_c,
        rainfall_mm=payload.rainfall_mm,
        humidity_pct=payload.humidity_pct,
        flooding_flag=payload.flooding_flag,
        source=payload.source,
    )
    db.add(obs)
    db.commit()
    db.refresh(obs)
    return {"id": obs.id, "location_id": obs.location_id, "observed_date": obs.observed_date}


@router.get("/audit-logs")
def get_audit_logs(limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    rows = db.query(AuditLog).order_by(desc(AuditLog.created_at), desc(AuditLog.id)).limit(limit).all()
    return [
        {
            "id": r.id,
            "actor_label": r.actor_label,
            "action": r.action,
            "entity_type": r.entity_type,
            "entity_id": r.entity_id,
            "details": r.details,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/model/performance")
def get_model_performance():
    return ml_service.get_performance_payload()
