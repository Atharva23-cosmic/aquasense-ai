# AquaSense AI — Smart Water Quality Monitoring & Risk Assessment

**Phase 1 Software Prototype** for the Final-Year BE (IT) Project **AquaSense AI** (Group `PR2026_27/22`, Trinity College of Engineering and Research, Pune).

---

## 1. Repository Structure

```text
AquaSense-AI/
├── .gitignore
├── CONTRIBUTING.md                     # Collaborator onboarding & Git workflow
├── README.md                           # Project overview & setup instructions
├── start_aquasense.ps1                 # Windows one-click launcher (FastAPI + Vite)
├── docs/                               # Audit, PRD, Architecture, Roadmap & Exam Docs
├── reports/
│   └── dataset_audit_summary.json      # Empirical audit of waterborne_disease_dataset.csv
├── ml/                                 # Offline ML pipeline & saved artifacts
│   ├── dataset/audit_dataset.py
│   ├── preprocessing/pipeline.py
│   ├── training/train_benchmark.py
│   ├── evaluation/evaluate.py
│   └── saved_models/
│       ├── benchmark_pipeline.joblib   # Trained Random Forest benchmark pipeline
│       └── model_report.json           # Dynamic CV, test metrics, CM & feature importance
├── backend/                            # FastAPI + SQLAlchemy + Supabase Postgres / SQLite
│   ├── .env.example                    # Safe environment variable template (copy to .env)
│   ├── requirements.txt
│   ├── migrations/
│   │   ├── 001_supabase_production_schema.sql
│   │   └── apply_schema.py
│   ├── tests/test_api.py
│   └── app/
│       ├── config.py                   # Env loader, DB URL builder, BIS/WHO limits
│       ├── main.py                     # FastAPI app, CORS, startup seed
│       ├── database/                   # connection.py, models.py (11 tables), seed.py
│       ├── schemas/                    # Pydantic v2 request/response schemas
│       ├── services/                   # standards, ml, sample, alert, dashboard, phase2_interfaces
│       └── routes/api.py               # REST API endpoints (/api/v1/*)
└── frontend/                           # React 18 + TypeScript + Tailwind + Recharts + Leaflet
    ├── .env.example                    # Optional Phase-2 client env template
    ├── package.json
    └── src/
        ├── api/client.ts
        ├── types/api.ts
        ├── components/                 # Layout.tsx, Badges.tsx
        └── pages/                      # 7 dashboard & monitoring pages
```

---

## 2. Phase-1 Scope & Architecture

AquaSense AI assesses drinking-water quality using deterministic **BIS IS 10500:2012 / WHO GDWQ** standards alongside a reproducible **Machine Learning Benchmark Pipeline** (`Random Forest` & `XGBoost`), with **Pune, Maharashtra, India** as the pilot region.

- **Database Backend:** Supports **Supabase PostgreSQL 17 + PostGIS** (11 tables, RLS enabled, `SECURITY INVOKER` views, atomic `water_sample_code_seq`, spatial bounding-box triggers) via `backend/.env`, with automatic fallback to local **SQLite** when `DATABASE_URL` is omitted.
- **7 Frontend Pages:** Overview Dashboard (`/`), Water Quality Prediction (`/predict`), Pune Monitoring (`/pune-monitoring`), Sample History & CSV Export (`/history`), Sensor Information (`/sensors` — `Not Connected – Hardware Integration Pending`), Alerts & Notifications (`/alerts`), and Model Performance (`/model-performance`).
- **Deferred to Phase 2:** ESP32 microcontroller hardware probes & LoRa/Wi-Fi telemetry (`backend/app/services/phase2_interfaces.py` + `sensor_devices` / `sensor_calibrations` tables) and epidemiological outbreak forecasting (`weather_observations` table).

---

## 3. Dataset Audit & Scientific Integrity Notice

An empirical audit (`ml/dataset/audit_dataset.py` → `reports/dataset_audit_summary.json`) of `waterborne_disease_dataset.csv` (`1,048,575` rows) established:
1. **Pune Coordinate Mismatch:** Only `99 / 1,697` (`5.83%`) rows labelled `district="Pune"` fall inside Pune's geographic bounding box (`18.0–19.5° N, 73.3–75.2° E`). Unverified CSV rows are excluded from the Pune map; curated Pune localities and clearly badged `DEMO_PUNE` / `USER_MANUAL` samples are used instead.
2. **Synthetic Bimodal Target:** `water_quality_index` appears strictly in `[10.0, 45.0]` or `[60.0, 100.0]` (`0` rows in `(45.0, 60.0)`) with near-zero within-band correlation to chemistry. Thus, **Certified ML Potability** is reported as `Assessment Unavailable` while RF/XGBoost are evaluated transparently as a **Synthetic CSV WQI-Band Benchmark**.

---

## 4. Setup & Execution

### Prerequisites
- **Python 3.11+** (tested on `3.14.6`)
- **Node.js LTS (`20+`)**

### Step 1: Backend Setup
```powershell
cd AquaSense-AI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

# Copy env template and add your Supabase credentials (or leave blank for local SQLite)
Copy-Item backend\.env.example backend\.env
```

*(If initializing a fresh Supabase database, run the SQL migration once:)*
```powershell
.\.venv\Scripts\python.exe backend\migrations\apply_schema.py
```

Start FastAPI (`http://127.0.0.1:8000`, Swagger UI at `/docs`):
```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### Step 2: Frontend Setup (`http://localhost:5173`)
```powershell
cd AquaSense-AI\frontend
npm install
npm run dev
```

*(On Windows, you can also launch both together using `.\start_aquasense.ps1`.)*

### Step 3: Optional ML Retraining (Requires `../waterborne_disease_dataset.csv`)
Because `waterborne_disease_dataset.csv` (~200 MB) exceeds GitHub's 100 MB limit, it is excluded from Git. Pre-trained artifacts are already included in `ml/saved_models/`. To retrain locally, place the CSV in the parent directory of `AquaSense-AI/` and run:
```powershell
.\.venv\Scripts\python.exe ml\dataset\audit_dataset.py
.\.venv\Scripts\python.exe ml\training\train_benchmark.py
```

### Step 4: Verification Tests
```powershell
# Backend API & DB test suite (isolated temp SQLite)
.\.venv\Scripts\python.exe -m pytest backend\tests\test_api.py -v

# Frontend TypeScript check & production build
cd frontend && npm run build
```
