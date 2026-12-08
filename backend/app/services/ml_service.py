"""ML service loading saved benchmark pipeline and dynamic evaluation report."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import pandas as pd

from app.config import DATASET_AUDIT_PATH, ML_DIR, MODEL_REPORT_PATH, PROJECT_ROOT, SAVED_MODEL_PATH

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.preprocessing.pipeline import normalize_water_source


class MLBenchmarkService:
    """Loads benchmark_pipeline.joblib & model_report.json without hardcoding metrics."""

    def __init__(self) -> None:
        self._pipeline = None
        self._report: dict | None = None
        self._audit: dict | None = None

    def reload(self) -> None:
        if SAVED_MODEL_PATH.exists():
            self._pipeline = joblib.load(SAVED_MODEL_PATH)
        else:
            self._pipeline = None

        if MODEL_REPORT_PATH.exists():
            self._report = json.loads(MODEL_REPORT_PATH.read_text(encoding="utf-8"))
        else:
            self._report = None

        if DATASET_AUDIT_PATH.exists():
            self._audit = json.loads(DATASET_AUDIT_PATH.read_text(encoding="utf-8"))
        else:
            self._audit = None

    @property
    def is_ready(self) -> bool:
        if self._pipeline is None:
            self.reload()
        return self._pipeline is not None and self._report is not None

    def predict_benchmark_band(
        self,
        ph: float,
        tds_mg_l: float,
        turbidity_ntu: float,
        temperature_c: float,
        water_source: str,
    ) -> tuple[str | None, float | None]:
        """Run the synthetic CSV WQI-band benchmark model for advisory comparison."""
        if not self.is_ready:
            return None, None

        mapped_source = normalize_water_source(water_source)
        row = pd.DataFrame(
            [
                {
                    "ph": float(ph),
                    "tds_mg_l": float(tds_mg_l),
                    "turbidity_ntu": float(turbidity_ntu),
                    "avg_temperature_c": float(temperature_c),
                    "water_source": mapped_source,
                }
            ]
        )
        pred = int(self._pipeline.predict(row)[0])
        prob = None
        if hasattr(self._pipeline, "predict_proba"):
            probs = self._pipeline.predict_proba(row)[0]
            prob = round(float(probs[pred]), 4)

        band_label = (
            "Lower-Risk WQI Band (60-100)" if pred == 1 else "Elevated-Risk WQI Band (10-45)"
        )
        return band_label, prob

    def get_performance_payload(self) -> dict:
        if self._report is None or self._audit is None:
            self.reload()
        return {
            "model_available": self.is_ready,
            "model_report": self._report,
            "dataset_audit": self._audit,
        }


ml_service = MLBenchmarkService()
