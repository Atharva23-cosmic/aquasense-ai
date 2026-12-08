"""Feature schema and preprocessing pipeline for AquaSense AI Phase 1.

Uses strictly the input parameters available during Phase 1 manual entry:
- ph
- tds_mg_l
- turbidity_ntu
- avg_temperature_c
- water_source

Laboratory-only columns (fecal coliform, BOD, DO, nitrate, fluoride, arsenic)
and clinical/weather columns are excluded to prevent target leakage and
deployment mismatch.
"""

from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC_FEATURES = [
    "ph",
    "tds_mg_l",
    "turbidity_ntu",
    "avg_temperature_c",
]

CATEGORICAL_FEATURES = [
    "water_source",
]

ALL_PHASE1_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Map Phase-1 UI water source choices cleanly onto CSV vocabulary.
UI_TO_DATASET_WATER_SOURCE = {
    "Tap": "Piped",
    "Piped": "Piped",
    "Borewell": "Borewell",
    "Well": "Open Well",
    "Open Well": "Open Well",
    "River": "River",
    "Pond": "Pond",
    "Tanker": "Tanker",
    "Rainwater": "Rainwater",
    "Other": "Other",
}


def normalize_water_source(source: str) -> str:
    cleaned = (source or "Other").strip()
    return UI_TO_DATASET_WATER_SOURCE.get(cleaned, cleaned)


def build_preprocessor() -> ColumnTransformer:
    """Create leakage-free preprocessing transformer (fit inside CV/train only)."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )
