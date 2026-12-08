"""Modular Phase-2 extension contracts (ESP32 IoT & Disease Risk).

Phase 1 implements manual and demonstration water-quality entry only.
These Protocol interfaces allow Phase 2 hardware telemetry and epidemiological
models to plug in without changing Phase-1 database schemas or UI contracts.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol


class TelemetryReadingPayload(Protocol):
    device_id: str
    location_id: int | None
    ph: float
    tds_mg_l: float
    turbidity_ntu: float
    temperature_c: float
    recorded_at: datetime


class TelemetryIngestionAdapter(Protocol):
    """Contract for future ESP32 Wi-Fi / LoRa telemetry ingestion."""

    def ingest_reading(self, payload: TelemetryReadingPayload) -> int: ...


class DiseaseRiskPredictor(Protocol):
    """Contract for future Phase-2 waterborne disease-risk forecasting."""

    def predict_outbreak_risk(self, sample_id: int, rainfall_mm: float, humidity_pct: float) -> dict: ...
