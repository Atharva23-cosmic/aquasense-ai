"""Application configuration, environment loading, and BIS/WHO standards."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import dotenv_values

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
DATABASE_PATH = BACKEND_DIR / "aquasense.db"

# Load .env (or .env.txt fallback from Windows Notepad)
_env_file = BACKEND_DIR / ".env"
if not _env_file.exists():
    _env_file = BACKEND_DIR / ".env.txt"
_file_env = dotenv_values(_env_file) if _env_file.exists() else {}


def _get_env(key: str, default: str = "") -> str:
    return os.environ.get(key) or (_file_env.get(key) or default)


def _build_database_url() -> tuple[str, str]:
    raw_url = _get_env("DATABASE_URL", "").strip().strip('"').strip("'")
    if raw_url and raw_url.startswith("postgres"):
        normalized = raw_url.replace("postgresql+psycopg://", "postgresql://")
        scheme, rest = normalized.split("://", 1)
        if "@" in rest:
            creds, host_db = rest.rsplit("@", 1)
            if ":" in creds:
                user, pwd = creds.split(":", 1)
                # Ensure special characters like @, !, # are safely URL-encoded
                if "%" not in pwd:
                    pwd = quote_plus(pwd)
                return f"postgresql+psycopg://{user}:{pwd}@{host_db}", "supabase_postgresql"
        return f"postgresql+psycopg://{rest}", "supabase_postgresql"
    return f"sqlite:///{DATABASE_PATH.as_posix()}", "sqlite"


DATABASE_URL, DATABASE_BACKEND = _build_database_url()
IS_POSTGRES = DATABASE_BACKEND == "supabase_postgresql"
SUPABASE_URL = _get_env("SUPABASE_URL", "").strip()
SUPABASE_PUBLISHABLE_KEY = _get_env("SUPABASE_PUBLISHABLE_KEY", "").strip()

ML_DIR = PROJECT_ROOT / "ml"
SAVED_MODEL_PATH = ML_DIR / "saved_models" / "benchmark_pipeline.joblib"
MODEL_REPORT_PATH = ML_DIR / "saved_models" / "model_report.json"
DATASET_AUDIT_PATH = PROJECT_ROOT / "reports" / "dataset_audit_summary.json"

VALID_STATUS_LABELS = (
    "Safe",
    "Moderate Risk",
    "High Risk",
    "Assessment Unavailable",
)

VALID_WATER_SOURCES = ("Tap", "Borewell", "Well", "River", "Other")

PARAMETER_STANDARDS = {
    "ph": {
        "label": "pH",
        "unit": "pH scale",
        "acceptable_range": "6.5 - 8.5",
        "acceptable_min": 6.5,
        "acceptable_max": 8.5,
        "caution_low": 6.8,
        "caution_high": 8.2,
        "source": "BIS IS 10500:2012 (Acceptable: 6.5–8.5, No relaxation) & WHO GDWQ (4th ed.)",
    },
    "tds_mg_l": {
        "label": "Total Dissolved Solids (TDS)",
        "unit": "mg/L",
        "acceptable_range": "≤ 500 mg/L (Permissible ≤ 2000 mg/L)",
        "acceptable_max": 500.0,
        "permissible_max": 2000.0,
        "source": "BIS IS 10500:2012 (Table 1: 500 mg/L acceptable, 2000 mg/L permissible)",
    },
    "turbidity_ntu": {
        "label": "Turbidity",
        "unit": "NTU",
        "acceptable_range": "≤ 1.0 NTU (Permissible ≤ 5.0 NTU)",
        "acceptable_max": 1.0,
        "permissible_max": 5.0,
        "source": "BIS IS 10500:2012 (1 NTU acceptable, 5 NTU permissible) & WHO GDWQ",
    },
    "temperature_c": {
        "label": "Temperature",
        "unit": "°C",
        "acceptable_range": "10.0 - 25.0 °C (Operational / Aesthetic)",
        "operational_min": 10.0,
        "operational_max": 25.0,
        "high_risk_max": 32.0,
        "high_risk_min": 5.0,
        "source": "WHO GDWQ (No fixed health limit; cool water <25°C limits microbial growth & chlorine decay)",
    },
}

SENSOR_STATUS_VALUE = "Not Connected – Hardware Integration Pending"
