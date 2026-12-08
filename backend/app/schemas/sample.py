"""Pydantic schemas for water samples, predictions, locations, alerts, and dashboard."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

WaterSourceLiteral = Literal["Tap", "Borewell", "Well", "River", "Other"]
StatusLiteral = Literal["Safe", "Moderate Risk", "High Risk", "Assessment Unavailable"]


class ParameterCheckSchema(BaseModel):
    parameter: str
    label: str
    observed_value: float
    unit: str
    reference_range: str
    source: str
    status: Literal["Normal", "Caution", "Abnormal"]
    explanation: str


class SampleAssessRequest(BaseModel):
    ph: float = Field(..., ge=0.0, le=14.0, description="pH scale (0.0 to 14.0)")
    tds_mg_l: float = Field(..., ge=0.0, le=50000.0, description="Total Dissolved Solids in mg/L")
    turbidity_ntu: float = Field(..., ge=0.0, le=1000.0, description="Turbidity in NTU")
    temperature_c: float = Field(..., ge=0.0, le=70.0, description="Water temperature in °C")
    water_source: WaterSourceLiteral = "Tap"
    location_id: int | None = None
    region: str = Field(default="Pune, Maharashtra", max_length=120)
    locality_name: str = Field(default="Shivajinagar", min_length=1, max_length=120)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    save_to_db: bool = True


class PredictionDetailSchema(BaseModel):
    assessment_status: StatusLiteral
    assessment_basis: str
    ml_potability_status: str
    ml_benchmark_band: str | None = None
    ml_benchmark_confidence: float | None = None
    explanation_text: str
    parameter_checks: list[ParameterCheckSchema]
    is_certified_test: bool = False
    disclaimer: str
    predicted_at: datetime


class SampleRecordSchema(BaseModel):
    id: int
    sample_code: str
    location_id: int | None = None
    location_label: str
    latitude: float | None = None
    longitude: float | None = None
    water_source: str
    ph: float
    tds_mg_l: float
    turbidity_ntu: float
    temperature_c: float
    data_origin: str
    collected_at: datetime
    prediction: PredictionDetailSchema | None = None


class SampleAssessResponse(BaseModel):
    saved: bool
    sample: SampleRecordSchema | None = None
    prediction: PredictionDetailSchema
    alerts_triggered: int = 0


class SampleListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[SampleRecordSchema]
