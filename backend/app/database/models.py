"""SQLAlchemy 2.0 ORM models mapped to the 11-table AquaSense AI schema.

Supports both Supabase PostgreSQL 17 (JSONB, BigInteger Identity, UUID, TIMESTAMPTZ)
and local SQLite for isolated pytest runs via SQLAlchemy type variants.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

BIGINT_ID = BigInteger().with_variant(Integer, "sqlite")
JSON_PAYLOAD = JSON().with_variant(JSONB, "postgresql")
UUID_STR = UUID(as_uuid=False).with_variant(String(36), "sqlite")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[str] = mapped_column(UUID_STR, primary_key=True)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    role: Mapped[str] = mapped_column(Text, default="analyst", nullable=False)
    organization: Mapped[str] = mapped_column(
        Text, default="Trinity College of Engineering and Research, Pune", nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class SampleLocation(Base):
    __tablename__ = "sample_locations"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    region: Mapped[str] = mapped_column(Text, default="Pune, Maharashtra", nullable=False)
    locality_name: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    ward_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_pune_pilot: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified_geo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    location_origin: Mapped[str] = mapped_column(Text, default="CURATED_PUNE", nullable=False)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("user_profiles.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    samples: Mapped[list["WaterSample"]] = relationship("WaterSample", back_populates="location")
    devices: Mapped[list["SensorDevice"]] = relationship("SensorDevice", back_populates="location")


class SensorDevice(Base):
    __tablename__ = "sensor_devices"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    device_code: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("sample_locations.id"), nullable=True, index=True)
    microcontroller: Mapped[str] = mapped_column(Text, default="ESP32", nullable=False)
    telemetry_mode: Mapped[str] = mapped_column(Text, default="Manual", nullable=False)
    connection_status: Mapped[str] = mapped_column(
        Text, default="Not Connected – Hardware Integration Pending", nullable=False
    )
    firmware_version: Mapped[str | None] = mapped_column(Text, nullable=True)
    battery_voltage: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    location: Mapped[SampleLocation | None] = relationship("SampleLocation", back_populates="devices")
    calibrations: Mapped[list["SensorCalibration"]] = relationship(
        "SensorCalibration", back_populates="device", cascade="all, delete-orphan"
    )


class SensorCalibration(Base):
    __tablename__ = "sensor_calibrations"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("sensor_devices.id"), nullable=False, index=True)
    parameter: Mapped[str] = mapped_column(Text, nullable=False)
    offset_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    slope_factor: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    calibrated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    next_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    calibrated_by: Mapped[str | None] = mapped_column(ForeignKey("user_profiles.id"), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    device: Mapped[SensorDevice] = relationship("SensorDevice", back_populates="calibrations")


class WaterQualityStandard(Base):
    __tablename__ = "water_quality_standards"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    parameter: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    unit: Mapped[str] = mapped_column(Text, nullable=False)
    acceptable_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    acceptable_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    permissible_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    permissible_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    caution_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    caution_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    acceptable_range_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_citation: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class WaterSample(Base):
    __tablename__ = "water_samples"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    sample_code: Mapped[str] = mapped_column(Text, unique=True, nullable=False, index=True)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("sample_locations.id"), nullable=True, index=True)
    device_id: Mapped[int | None] = mapped_column(ForeignKey("sensor_devices.id"), nullable=True, index=True)
    submitted_by: Mapped[str | None] = mapped_column(ForeignKey("user_profiles.id"), nullable=True, index=True)
    location_label: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_pune_bbox_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    water_source: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    water_treatment: Mapped[str | None] = mapped_column(Text, nullable=True)
    ph: Mapped[float] = mapped_column(Float, nullable=False)
    tds_mg_l: Mapped[float] = mapped_column(Float, nullable=False)
    turbidity_ntu: Mapped[float] = mapped_column(Float, nullable=False)
    temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    dissolved_oxygen_mg_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    data_origin: Mapped[str] = mapped_column(Text, default="USER_MANUAL", nullable=False, index=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    location: Mapped[SampleLocation | None] = relationship("SampleLocation", back_populates="samples")
    prediction: Mapped["PredictionResult | None"] = relationship(
        "PredictionResult", back_populates="sample", uselist=False, cascade="all, delete-orphan"
    )
    alerts: Mapped[list["Alert"]] = relationship(
        "Alert", back_populates="sample", cascade="all, delete-orphan"
    )


class ModelMetadata(Base):
    __tablename__ = "model_metadata"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    model_name: Mapped[str] = mapped_column(Text, nullable=False)
    model_version: Mapped[str] = mapped_column(Text, default="1.0.0", nullable=False)
    task_description: Mapped[str] = mapped_column(Text, nullable=False)
    dataset_name: Mapped[str] = mapped_column(Text, nullable=False)
    dataset_total_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    sampled_rows_used: Mapped[int] = mapped_column(Integer, nullable=False)
    train_size: Mapped[int] = mapped_column(Integer, nullable=False)
    test_size: Mapped[int] = mapped_column(Integer, nullable=False)
    features: Mapped[list] = mapped_column(JSON_PAYLOAD, nullable=False)
    metrics: Mapped[dict] = mapped_column(JSON_PAYLOAD, nullable=False)
    confusion_matrix: Mapped[dict] = mapped_column(JSON_PAYLOAD, nullable=False)
    feature_importance: Mapped[list] = mapped_column(JSON_PAYLOAD, nullable=False)
    limitation_notice: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PredictionResult(Base):
    __tablename__ = "prediction_results"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    sample_id: Mapped[int] = mapped_column(ForeignKey("water_samples.id"), unique=True, nullable=False)
    model_id: Mapped[int | None] = mapped_column(ForeignKey("model_metadata.id"), nullable=True)
    assessment_status: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    assessment_basis: Mapped[str] = mapped_column(Text, default="BIS_WHO_STANDARDS", nullable=False)
    ml_benchmark_band: Mapped[str | None] = mapped_column(Text, nullable=True)
    ml_benchmark_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    ml_potability_status: Mapped[str] = mapped_column(Text, default="Assessment Unavailable", nullable=False)
    parameter_checks: Mapped[list] = mapped_column(JSON_PAYLOAD, nullable=False)
    shap_values: Mapped[dict | None] = mapped_column(JSON_PAYLOAD, nullable=True)
    explanation_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_certified_test: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    predicted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    sample: Mapped[WaterSample] = relationship("WaterSample", back_populates="prediction")


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    sample_id: Mapped[int] = mapped_column(ForeignKey("water_samples.id"), nullable=False, index=True)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("sample_locations.id"), nullable=True, index=True)
    location_label: Mapped[str] = mapped_column(Text, nullable=False)
    alert_type: Mapped[str] = mapped_column(Text, nullable=False)
    parameter: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    observed_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(Text, nullable=False)
    reference_threshold: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    acknowledged_by: Mapped[str | None] = mapped_column(ForeignKey("user_profiles.id"), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    sample: Mapped[WaterSample] = relationship("WaterSample", back_populates="alerts")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("user_profiles.id"), nullable=True)
    actor_label: Mapped[str] = mapped_column(Text, default="system", nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict] = mapped_column(JSON_PAYLOAD, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class WeatherObservation(Base):
    __tablename__ = "weather_observations"

    id: Mapped[int] = mapped_column(BIGINT_ID, primary_key=True, index=True)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("sample_locations.id"), nullable=True, index=True)
    observed_date: Mapped[date] = mapped_column(Date, nullable=False)
    avg_temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    rainfall_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    flooding_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column(Text, default="Manual / IMD Reference", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
