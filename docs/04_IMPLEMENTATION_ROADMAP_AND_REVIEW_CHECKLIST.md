# AquaSense AI — Implementation Roadmap & Pre-Build Review Checklist

> **Purpose:** Keep Phase-1 development strictly aligned ("white-coded") to verified facts, dataset constraints, and approved scope. No application code will be written until the user reviews and confirms the decisions below.

---

## 1. Environment & Tooling Readiness Check

Observed on this Windows workstation during initial workspace scan:
- **Python 3.14.6** (`C:\Users\autka\AppData\Local\Python\pythoncore-3.14-64\python.exe`, `pip 26.2.1`) — **Available**. We will create an isolated virtual environment (`AquaSense-AI/.venv`) and install `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `pandas`, `numpy`, `scikit-learn`, `xgboost`, `joblib`.
- **Node.js / npm** — **Not currently installed** on this system. Required for the React + TypeScript + Vite + Tailwind CSS + Recharts + Leaflet frontend. Can be installed via `winget install OpenJS.NodeJS.LTS` (with user permission) or manual installer before Step 4.

---

## 2. Open Questions & Decisions Requiring User Review

Before starting implementation, please confirm your preference on these **4 key items**:

### Decision 1 — How Manual Prediction Should Present ML vs. Standards-Based Risk
Given our audit of `waterborne_disease_dataset.csv` (`water_quality_index` is synthetically bimodal `[10–45]` vs `[60–100]` with zero correlation to water parameters within each band, and `disease` is not a potability label):
- **Option A (Recommended — Strict Scientific & Prompt Alignment):**
  - Primary Water-Quality Assessment badge (`Safe` / `Moderate Risk` / `High Risk`) is computed transparently by the **BIS IS 10500:2012 & WHO Standards Engine** (with parameter-level range checks and explanations).
  - Certified ML Potability is explicitly displayed as **`Assessment Unavailable`** (explaining that lab-labelled potability ground truth is required).
  - The trained Random Forest / XGBoost pipeline is run and displayed separately as an **Experimental Synthetic CSV Risk-Band Benchmark** (`Lower-Risk WQI Band [60–100]` vs `Elevated-Risk WQI Band [10–45]`) on both the Prediction detail drawer (as a secondary advisory note) and the **Model Performance** page.
- **Option B (Standards-Only Prediction + Offline ML Benchmark):**
  - Keep Manual Prediction purely BIS/WHO Standards-based (showing ML Potability as `Assessment Unavailable`), and show the Random Forest / XGBoost CSV benchmark strictly on the **Model Performance** page without surfacing it on individual predictions.

### Decision 2 — Pune Pilot Localities & Demonstration Seed Data
Since `waterborne_disease_dataset.csv` rows labelled `Pune` have state-wide scattered coordinates (only `99 / 1,697` fall inside Pune district's bounding box), we propose:
- Seeding **8–10 real Pune pilot localities** with accurate coordinates (e.g., *Shivajinagar, Kothrud, Katraj, Hadapsar, Hinjewadi, Kharadi, Pimpri-Chinchwad, Sinhagad Road*) plus **12–16 clearly badged `DEMO_PUNE` sample records** across varied water sources (`Tap`, `Borewell`, `Well`, `River`) and risk levels (`Safe`, `Moderate Risk`, `High Risk`) so the Overview Dashboard, Pune Map, Trends, History, and Alerts work out-of-the-box.
- Confirm: Is `8–10` Pune localities + clearly labelled `DEMO_PUNE` seed data acceptable, and are there specific Pune localities (e.g., around *Trinity College of Engineering / Kondhwa / Katraj*) you want included?

### Decision 3 — Python 3.14 Package Compatibility Fallback
Python `3.14.6` is very new; if any wheel (such as `xgboost` or `scikit-learn`) lacks a prebuilt Windows wheel for Python 3.14, would you prefer:
- Using `uv` / Python `3.12` venv if needed, OR installing whatever builds cleanly on `3.14` (we will test wheel availability first)?

### Decision 4 — Node.js LTS Installation
When we reach the frontend phase, may we install **Node.js LTS** via `winget` (or would you prefer to install Node.js yourself first)?

---

## 3. Confirmed Step-by-Step Build Plan (After Your Approval)

| Step | Milestone | Deliverables & Verification Gate |
|---|---|---|
| **Step 1** | **ML Dataset Audit & Training Pipeline** | `ml/dataset/audit_dataset.py`, `ml/preprocessing/pipeline.py`, `ml/training/train_benchmark.py`, `ml/evaluation/evaluate.py`, `ml/saved_models/benchmark_pipeline.joblib`, `ml/saved_models/model_report.json`, `reports/dataset_audit_summary.json`. Verify metrics, confusion matrix, and leakage-free CV. |
| **Step 2** | **Backend & SQLite Database** | FastAPI app (`backend/app/`), 5 SQLite tables, Pune locality & demo seeding (`DEMO_PUNE`), BIS/WHO standards engine, alert generator, ML service integration, CSV export, and API tests (`pytest` / `TestClient`). |
| **Step 3** | **Frontend Application** | React + TypeScript + Vite + Tailwind CSS + Recharts + Lucide + Leaflet across all 7 required pages wired to live FastAPI endpoints. |
| **Step 4** | **End-to-End Verification & Docs** | Verify backend + frontend build (`tsc`, `vite build`), run live API + browser smoke checks across all 7 pages, confirm CSV export & persistence, and finalize `README.md`. |
