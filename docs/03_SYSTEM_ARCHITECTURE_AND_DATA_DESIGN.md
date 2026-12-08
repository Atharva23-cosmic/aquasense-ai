# AquaSense AI — System Architecture & Data Design (Phase 1)

> **Goal:** Define a clean, modular, locally runnable architecture for Phase 1 while preserving clean interfaces for Phase 2 (ESP32 IoT telemetry & epidemiological risk modeling).

---

## 1. Repository & Directory Structure

```text
BE Project/
├── BE Poject Stage-1 Review-I PPT Format_1.pptx   # Existing project presentation (untouched)
├── review paper BE.pdf                             # Existing IJRTI review paper (untouched)
├── waterborne_disease_dataset.csv                  # Existing 1.04M-row dataset (untouched, read-only)
└── AquaSense-AI/
    ├── docs/
    │   ├── 01_DATASET_AUDIT_AND_ML_FEASIBILITY.md
    │   ├── 02_PRD_AQUASENSE_AI_PHASE1.md
    │   ├── 03_SYSTEM_ARCHITECTURE_AND_DATA_DESIGN.md
    │   └── 04_IMPLEMENTATION_ROADMAP_AND_REVIEW_CHECKLIST.md
    ├── ml/
    │   ├── dataset/
    │   │   └── audit_dataset.py                    # Reproducible EDA & coordinate/target validation
    │   ├── preprocessing/
    │   │   └── pipeline.py                         # ColumnTransformer (numeric + categorical encoding)
    │   ├── training/
    │   │   └── train_benchmark.py                  # Leakage-free stratified split + RF & XGBoost CV
    │   ├── evaluation/
    │   │   └── evaluate.py                         # Metrics, confusion matrix, feature importance, SHAP/perm
    │   └── saved_models/
    │       ├── benchmark_pipeline.joblib           # Serialized preprocessor + best benchmark model
    │       └── model_report.json                   # Dynamic metrics consumed by backend & UI
    ├── backend/
    │   ├── requirements.txt
    │   └── app/
    │       ├── main.py                             # FastAPI app, CORS, startup DB init & seeding
    │       ├── config.py                           # Paths, standards thresholds, Pune bounds
    │       ├── database/
    │       │   ├── connection.py                   # SQLite engine & session lifecycle
    │       │   ├── models.py                       # SQLAlchemy ORM models (5 core tables)
    │       │   └── seed.py                         # Curated Pune localities + labelled DEMO_PUNE records
    │       ├── schemas/
    │       │   ├── sample.py
    │       │   ├── prediction.py
    │       │   ├── location.py
    │       │   ├── alert.py
    │       │   ├── dashboard.py
    │       │   └── model_info.py
    │       ├── services/
    │       │   ├── standards_engine.py             # BIS IS 10500:2012 / WHO deterministic assessment & explanations
    │       │   ├── ml_service.py                   # Loads saved_models/benchmark_pipeline.joblib + model_report.json
    │       │   ├── alert_service.py                # Evaluates thresholds & persists Alert rows
    │       │   ├── sample_service.py               # CRUD, filtering, CSV export
    │       │   ├── dashboard_service.py            # Live SQL aggregations
    │       │   └── phase2_interfaces.py            # Abstract interfaces for future ESP32 & Disease Risk modules
    │       └── routes/
    │           ├── health.py
    │           ├── samples.py
    │           ├── predictions.py
    │           ├── locations.py
    │           ├── dashboard.py
    │           ├── alerts.py
    │           ├── sensors.py
    │           └── model_performance.py
    ├── frontend/
    │   ├── package.json
    │   ├── vite.config.ts
    │   ├── tailwind.config.js
    │   └── src/
    │       ├── api/                                # Typed Axios/Fetch client for FastAPI endpoints
    │       ├── types/                              # Shared TypeScript interfaces matching Pydantic schemas
    │       ├── components/                         # Sidebar, StatusBadge, OriginBadge, ParameterCard, KpiCard
    │       └── pages/
    │           ├── OverviewDashboard.tsx
    │           ├── WaterQualityPrediction.tsx
    │           ├── PuneMonitoring.tsx
    │           ├── SampleHistory.tsx
    │           ├── SensorInformation.tsx
    │           ├── AlertsNotifications.tsx
    │           └── ModelPerformance.tsx
    ├── reports/
    │   └── dataset_audit_summary.json              # Exported EDA stats for traceability
    └── README.md                                   # Setup, architecture, and run instructions
```

---

## 2. High-Level Architecture Diagram

```mermaid
flowchart LR
    subgraph Client["Frontend (React + TypeScript + Tailwind)"]
        UI["7 Dashboard & Monitoring Pages\n(Recharts + Leaflet + Lucide)"]
    end

    subgraph API["Backend (Python FastAPI REST API)"]
        Routes["REST Routers (/api/v1/*)"]
        Standards["BIS/WHO Standards Engine\n(Safe / Moderate Risk / High Risk)"]
        MLSvc["ML Benchmark Service\n(Loads .joblib & model_report.json)"]
        Alerts["Alert Rule Service"]
        P2["Phase-2 Extension Seams\n(IoT Telemetry / Disease Hook)"]
    end

    subgraph Storage["Persistence & Artifacts"]
        DB[("SQLite DB\n(samples, predictions, locations,\nalerts, model_metadata)")]
        Artifacts["ml/saved_models/\n(benchmark_pipeline.joblib,\nmodel_report.json)"]
    end

    UI <-->|JSON / CSV over HTTP| Routes
    Routes --> Standards
    Routes --> MLSvc
    Routes --> Alerts
    Routes <--> DB
    MLSvc --> Artifacts
    P2 -. "Phase 2" .-> Routes
```

---

## 3. SQLite Database Schema (5 Core Tables)

### 3.1 `sample_locations`
Stores curated Pune pilot localities and user-added locations.
- `id` (INTEGER PK)
- `region` (TEXT, e.g., `"Pune, Maharashtra"`)
- `locality_name` (TEXT UNIQUE within region, e.g., `"Shivajinagar"`, `"Kothrud"`, `"Katraj"`, `"Hadapsar"`, `"Hinjewadi"`, `"Pimpri-Chinchwad"`, `"Kharadi"`, `"Sinhagad Road"`)
- `latitude` (REAL, nullable for custom non-geocoded locations)
- `longitude` (REAL, nullable)
- `is_pune_pilot` (BOOLEAN, default `True` for Pune localities)
- `location_origin` (TEXT: `CURATED_PUNE` | `USER_CUSTOM`)
- `created_at` (DATETIME)

### 3.2 `water_samples`
Stores every manual or demonstration water sample linked to a location.
- `id` (INTEGER PK)
- `sample_code` (TEXT UNIQUE, e.g., `AQ-2026-0001`)
- `location_id` (INTEGER FK → `sample_locations.id`)
- `location_label` (TEXT — denormalized display string for query convenience)
- `latitude` (REAL, nullable)
- `longitude` (REAL, nullable)
- `water_source` (TEXT: `Tap` | `Borewell` | `Well` | `River` | `Other`)
- `ph` (REAL)
- `tds_mg_l` (REAL)
- `turbidity_ntu` (REAL)
- `temperature_c` (REAL)
- `data_origin` (TEXT: `USER_MANUAL` | `DEMO_PUNE`)
- `collected_at` (DATETIME)
- `created_at` (DATETIME)

### 3.3 `prediction_results`
Stores the assessment tied to each sample (1-to-1 or 1-to-many versioned).
- `id` (INTEGER PK)
- `sample_id` (INTEGER FK → `water_samples.id`)
- `assessment_status` (TEXT: `Safe` | `Moderate Risk` | `High Risk` | `Assessment Unavailable`)
- `assessment_basis` (TEXT: `BIS_WHO_STANDARDS` | `HYBRID_STANDARDS_AND_BENCHMARK`)
- `ml_benchmark_band` (TEXT, nullable — e.g., `Lower-Risk WQI Band (60-100)` / `Elevated-Risk WQI Band (10-45)` / `Unavailable`)
- `ml_benchmark_confidence` (REAL, nullable)
- `ml_potability_status` (TEXT: `Assessment Unavailable` — explicitly honest until certified potability labels exist)
- `abnormal_parameters_json` (TEXT — JSON array of parameter findings with observed value, reference range, source citation, severity)
- `explanation_text` (TEXT — human-readable summary of risk drivers)
- `is_certified_test` (BOOLEAN — always `False`)
- `predicted_at` (DATETIME)

### 3.4 `alerts`
Stores alerts generated automatically from threshold violations or High/Moderate risk assessments.
- `id` (INTEGER PK)
- `sample_id` (INTEGER FK → `water_samples.id`)
- `location_id` (INTEGER FK → `sample_locations.id`)
- `alert_type` (TEXT: `THRESHOLD_EXCEEDANCE` | `HIGH_RISK_SAMPLE` | `CAUTION_ADVISORY`)
- `parameter` (TEXT: `pH` | `TDS` | `Turbidity` | `Temperature` | `Composite`)
- `observed_value` (REAL)
- `unit` (TEXT)
- `reference_threshold` (TEXT, e.g., `"6.5 - 8.5 (BIS IS 10500:2012)"`)
- `severity` (TEXT: `Critical` | `Warning` | `Info`)
- `message` (TEXT)
- `is_acknowledged` (BOOLEAN, default `False`)
- `created_at` (DATETIME)

### 3.5 `model_metadata`
Stores evaluated ML pipeline runs read from `ml/saved_models/model_report.json` (zero hardcoded metrics).
- `id` (INTEGER PK)
- `model_name` (TEXT, e.g., `"Random Forest"` / `"XGBoost"`)
- `task_description` (TEXT, e.g., `"Synthetic WQI Band Benchmark (WQI >= 60 vs <= 45)"`)
- `dataset_name` (TEXT)
- `dataset_total_rows` (INTEGER)
- `sampled_rows_used` (INTEGER)
- `train_size` (INTEGER)
- `test_size` (INTEGER)
- `features_json` (TEXT)
- `accuracy` (REAL)
- `precision` (REAL)
- `recall` (REAL)
- `f1_score` (REAL)
- `confusion_matrix_json` (TEXT)
- `feature_importance_json` (TEXT)
- `limitation_notice` (TEXT)
- `trained_at` (DATETIME)

---

## 4. REST API Contract (`/api/v1`)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Backend, SQLite, and ML artifact readiness status |
| `GET` | `/api/v1/dashboard/overview` | Total samples, status counts, averages (pH, TDS, Turbidity), recent alerts, locality distribution, time-series trends (supports `?origin=all|USER_MANUAL|DEMO_PUNE`) |
| `POST` | `/api/v1/predictions/assess` | Assess manual sample input (`ph`, `tds_mg_l`, `turbidity_ntu`, `temperature_c`, `water_source`, `location`, optional `save_to_db`); returns assessment, parameter-level BIS/WHO breakdown, explanation, and optional saved record |
| `POST` | `/api/v1/samples` | Create and assess a water sample (persists sample + prediction + generated alerts) |
| `GET` | `/api/v1/samples` | Paginated sample history with filters (`location_id`, `locality`, `water_source`, `status`, `data_origin`, `search`, `date_from`, `date_to`) |
| `GET` | `/api/v1/samples/export` | Streams filtered sample history as downloadable `.csv` |
| `GET` | `/api/v1/locations` | List all Pune pilot localities + user-added locations with sample counts & latest risk status |
| `POST` | `/api/v1/locations` | Add a new custom locality (optional lat/lon) |
| `GET` | `/api/v1/locations/{id}/trends` | Locality-specific chronological parameter readings & risk history |
| `GET` | `/api/v1/alerts` | List alerts with filters (`severity`, `parameter`, `location_id`, `acknowledged`) |
| `PATCH` | `/api/v1/alerts/{id}/acknowledge` | Mark an alert as acknowledged |
| `GET` | `/api/v1/sensors/status` | Returns planned ESP32 sensors (`pH`, `TDS`, `Turbidity`, `Temperature`), units, and `status: "Not Connected – Hardware Integration Pending"` |
| `GET` | `/api/v1/model/performance` | Returns audited dataset summary, target-validity limitation notice, RF vs XGBoost comparison metrics, confusion matrix, and feature importance |

---

## 5. ML Pipeline Design & Leakage Prevention

1. **Feature Scope Alignment:** Only use features genuinely available in Phase 1 (`ph`, `tds_mg_l`, `turbidity_ntu`, `avg_temperature_c`, `water_source`). **Exclude** post-hoc or unavailable laboratory/clinical features (`fecal_coliform_per_100ml`, `bod_mg_l`, `dissolved_oxygen_mg_l`, `nitrate_mg_l`, `arsenic_ug_l`, `symptom_*`, `water_quality_index`, `disease`) from predictors to prevent target leakage and unrealistic deployment assumptions.
2. **Splitting & Cross-Validation:**
   - Because `waterborne_disease_dataset.csv` has `1,048,575` rows and synthetic uniform sampling, take a reproducible **stratified sample** (e.g., `100,000` rows stratified by `WQI Band` + `water_source`) or full-fit if fast, then perform an **80/20 stratified train-test split** (`random_state=42`) **before** any imputation/scaling/encoding.
   - Fit `ColumnTransformer` (`StandardScaler` for numeric + `OneHotEncoder(handle_unknown="ignore")` for `water_source`) strictly inside a `scikit-learn` `Pipeline` on training folds only (`5-fold StratifiedKFold` CV).
3. **Models Compared:**
   - `RandomForestClassifier`
   - `XGBClassifier` (`xgboost`)
4. **Evaluation & Persistence:**
   - Compute `Accuracy`, `Precision`, `Recall`, `F1-score`, `Confusion Matrix`, and `Feature Importance` (mean decrease in impurity / gain + permutation importance on held-out test set).
   - Persist `benchmark_pipeline.joblib` and `model_report.json` — consumed dynamically by FastAPI and displayed verbatim on the **Model Performance** page.

---

## 6. Phase-2 Modular Extension Seams

To ensure Phase 2 (ESP32 IoT hardware + Disease Risk model) plugs in cleanly without breaking Phase 1:
- `backend/app/services/phase2_interfaces.py` defines clean Python `Protocol` / ABC interfaces:
  - `TelemetryIngestionAdapter`: future ESP32 Wi-Fi/LoRa JSON payload mapper → calls the same `sample_service.create_and_assess()` pipeline.
  - `DiseaseRiskPredictor`: optional secondary predictor consuming water + weather + historical health inputs once validated Phase-2 epidemiological data is integrated.
- `water_samples.data_origin` is a string enum ready to accept `ESP32_IOT` in Phase 2 alongside `USER_MANUAL` and `DEMO_PUNE`.
