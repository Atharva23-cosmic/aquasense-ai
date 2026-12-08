"""Live database aggregations for the Overview Dashboard."""

from __future__ import annotations

from collections import Counter

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.database.models import PredictionResult, WaterSample
from app.services.alert_service import list_alerts


def get_overview_stats(db: Session, origin_filter: str = "ALL") -> dict:
    """Compute live dashboard KPIs, distributions, and trends using SQL aggregations."""
    origin_upper = (origin_filter or "ALL").upper()

    manual_count = db.query(func.count(WaterSample.id)).filter(WaterSample.data_origin == "USER_MANUAL").scalar() or 0
    demo_count = db.query(func.count(WaterSample.id)).filter(WaterSample.data_origin == "DEMO_PUNE").scalar() or 0

    agg_q = db.query(
        func.count(WaterSample.id),
        func.avg(WaterSample.ph),
        func.avg(WaterSample.tds_mg_l),
        func.avg(WaterSample.turbidity_ntu),
    )
    status_q = (
        db.query(PredictionResult.assessment_status, func.count(PredictionResult.id))
        .join(WaterSample, PredictionResult.sample_id == WaterSample.id)
    )
    samples_q = db.query(WaterSample).options(joinedload(WaterSample.prediction))

    if origin_upper in ("USER_MANUAL", "DEMO_PUNE"):
        agg_q = agg_q.filter(WaterSample.data_origin == origin_upper)
        status_q = status_q.filter(WaterSample.data_origin == origin_upper)
        samples_q = samples_q.filter(WaterSample.data_origin == origin_upper)

    total_filtered, avg_ph, avg_tds, avg_turb = agg_q.one()
    status_counts = {
        "Safe": 0,
        "Moderate Risk": 0,
        "High Risk": 0,
        "Assessment Unavailable": 0,
    }
    for st, cnt in status_q.group_by(PredictionResult.assessment_status).all():
        status_counts[st] = cnt

    # Fetch recent samples for trend series & location distribution
    recent_samples = samples_q.order_by(WaterSample.collected_at.desc(), WaterSample.id.desc()).limit(24).all()
    recent_asc = list(reversed(recent_samples))

    loc_rows = samples_q.with_entities(WaterSample.location_label).all()
    loc_counter: Counter[str] = Counter(r[0].split(",")[0].strip() for r in loc_rows)

    trend_series = [
        {
            "sample_code": s.sample_code,
            "timestamp": s.collected_at.isoformat(),
            "label": s.collected_at.strftime("%b %d %H:%M"),
            "location": s.location_label.split(",")[0].strip(),
            "ph": s.ph,
            "tds_mg_l": s.tds_mg_l,
            "turbidity_ntu": s.turbidity_ntu,
            "temperature_c": s.temperature_c,
            "status": s.prediction.assessment_status if s.prediction else "Assessment Unavailable",
            "data_origin": s.data_origin,
        }
        for s in recent_asc
    ]

    latest_sample = recent_samples[0] if recent_samples else None
    latest_assessment = None
    if latest_sample is not None:
        latest_assessment = {
            "sample_code": latest_sample.sample_code,
            "location_label": latest_sample.location_label,
            "water_source": latest_sample.water_source,
            "assessment_status": (
                latest_sample.prediction.assessment_status
                if latest_sample.prediction
                else "Assessment Unavailable"
            ),
            "predicted_at": latest_sample.collected_at.isoformat(),
            "data_origin": latest_sample.data_origin,
        }

    averages = {
        "ph": round(float(avg_ph), 2) if avg_ph is not None else None,
        "tds_mg_l": round(float(avg_tds), 1) if avg_tds is not None else None,
        "turbidity_ntu": round(float(avg_turb), 2) if avg_turb is not None else None,
    }

    location_distribution = [{"locality": loc, "count": cnt} for loc, cnt in loc_counter.most_common(12)]
    recent_alerts = list_alerts(db=db, data_origin=origin_upper, limit=6)

    return {
        "total_samples": int(total_filtered or 0),
        "manual_samples": int(manual_count),
        "demo_samples": int(demo_count),
        "status_counts": status_counts,
        "latest_assessment": latest_assessment,
        "averages": averages,
        "recent_alerts": recent_alerts,
        "location_distribution": location_distribution,
        "trend_series": trend_series,
        "origin_filter": origin_upper,
    }
