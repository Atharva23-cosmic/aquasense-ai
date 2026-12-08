"""Pydantic schemas for locations, alerts, dashboard, sensors, and model info."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class LocationOut(BaseModel):
    id: int
    region: str
    locality_name: str
    latitude: float | None = None
    longitude: float | None = None
    is_pune_pilot: bool
    location_origin: str
    sample_count: int = 0
    latest_status: str | None = None
    latest_sample_at: datetime | None = None


class LocationCreate(BaseModel):
    region: str = Field(default="Pune, Maharashtra", min_length=2, max_length=120)
    locality_name: str = Field(..., min_length=2, max_length=120)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    is_pune_pilot: bool = True


class LocationTrendPoint(BaseModel):
    sample_code: str
    collected_at: datetime
    ph: float
    tds_mg_l: float
    turbidity_ntu: float
    temperature_c: float
    assessment_status: str
    data_origin: str


class LocationTrendsOut(BaseModel):
    location: LocationOut
    sufficient_for_trend: bool
    points: list[LocationTrendPoint]


class AlertOut(BaseModel):
    id: int
    sample_id: int
    sample_code: str | None = None
    location_id: int | None = None
    location_label: str
    alert_type: str
    parameter: str
    observed_value: float
    unit: str
    reference_threshold: str
    severity: str
    message: str
    is_acknowledged: bool
    created_at: datetime


class DashboardOverviewOut(BaseModel):
    total_samples: int
    manual_samples: int
    demo_samples: int
    status_counts: dict[str, int]
    latest_assessment: dict[str, Any] | None = None
    averages: dict[str, float | None]
    recent_alerts: list[AlertOut]
    location_distribution: list[dict[str, Any]]
    trend_series: list[dict[str, Any]]
    origin_filter: str


class SensorParamInfo(BaseModel):
    parameter: str
    label: str
    unit: str
    planned_sensor: str
    operating_range: str
    reference_limit: str
    current_mode: str
    connection_status: str


class SensorStatusOut(BaseModel):
    hardware_platform: str
    connection_status: str
    phase_note: str
    parameters: list[SensorParamInfo]
