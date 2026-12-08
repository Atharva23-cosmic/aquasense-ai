"""Alert generation and retrieval service based on BIS/WHO validation rules."""

from __future__ import annotations

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database.models import Alert, WaterSample
from app.services.standards_engine import ParameterCheck


def generate_alerts_for_sample(
    db: Session,
    sample: WaterSample,
    assessment_status: str,
    checks: list[ParameterCheck],
) -> list[Alert]:
    """Persist Alert rows for parameter caution/abnormal triggers and High Risk assessments."""
    created_alerts: list[Alert] = []

    for chk in checks:
        if chk.status == "Normal":
            continue
        severity = "Critical" if chk.status == "Abnormal" else "Warning"
        alert_type = "THRESHOLD_EXCEEDANCE" if chk.status == "Abnormal" else "CAUTION_ADVISORY"
        alert = Alert(
            sample_id=sample.id,
            location_id=sample.location_id,
            location_label=sample.location_label,
            alert_type=alert_type,
            parameter=chk.label,
            observed_value=chk.observed_value,
            unit=chk.unit,
            reference_threshold=f"{chk.reference_range} | {chk.source}",
            severity=severity,
            message=chk.explanation,
            is_acknowledged=False,
            created_at=sample.collected_at,
        )
        db.add(alert)
        created_alerts.append(alert)

    if assessment_status == "High Risk" and not any(a.severity == "Critical" for a in created_alerts):
        alert = Alert(
            sample_id=sample.id,
            location_id=sample.location_id,
            location_label=sample.location_label,
            alert_type="HIGH_RISK_SAMPLE",
            parameter="Composite",
            observed_value=0.0,
            unit="-",
            reference_threshold="BIS IS 10500:2012 / WHO GDWQ",
            severity="Critical",
            message=f"Sample {sample.sample_code} at {sample.location_label} classified as High Risk.",
            is_acknowledged=False,
            created_at=sample.collected_at,
        )
        db.add(alert)
        created_alerts.append(alert)

    return created_alerts


def list_alerts(
    db: Session,
    severity: str | None = None,
    parameter: str | None = None,
    location_id: int | None = None,
    acknowledged: bool | None = None,
    data_origin: str | None = None,
    limit: int = 100,
) -> list[dict]:
    query = db.query(Alert, WaterSample.sample_code).join(WaterSample, Alert.sample_id == WaterSample.id)
    if severity:
        query = query.filter(Alert.severity == severity)
    if parameter:
        query = query.filter(Alert.parameter.ilike(f"%{parameter}%"))
    if location_id is not None:
        query = query.filter(Alert.location_id == location_id)
    if acknowledged is not None:
        query = query.filter(Alert.is_acknowledged == acknowledged)
    if data_origin and data_origin.upper() != "ALL":
        query = query.filter(WaterSample.data_origin == data_origin.upper())

    rows = query.order_by(desc(Alert.created_at), desc(Alert.id)).limit(limit).all()
    results = []
    for alert, sample_code in rows:
        results.append(
            {
                "id": alert.id,
                "sample_id": alert.sample_id,
                "sample_code": sample_code,
                "location_id": alert.location_id,
                "location_label": alert.location_label,
                "alert_type": alert.alert_type,
                "parameter": alert.parameter,
                "observed_value": alert.observed_value,
                "unit": alert.unit,
                "reference_threshold": alert.reference_threshold,
                "severity": alert.severity,
                "message": alert.message,
                "is_acknowledged": alert.is_acknowledged,
                "created_at": alert.created_at,
            }
        )
    return results
