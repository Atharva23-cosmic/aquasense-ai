# AquaSense AI — Product Requirements Document (PRD) — Phase 1

**Project Title:** AquaSense AI — IoT and Machine Learning-Based Water Quality Monitoring and Risk Assessment System  
**Tagline:** *Smart Water Quality Monitoring & Risk Assessment*  
**Academic Context:** Final-Year BE (IT) Project — Group `PR2026_27/22` (Shrinivas Adhav `IT4001`, Atharva Autkar `IT4002`, Vedant Ingole `IT4030`; Guide: Prof. Pravin Kamble, Trinity College of Engineering and Research, Pune).  
**Document Version:** 1.0 (Phase-1 Software Prototype — Pre-Implementation Review)

---

## 1. Executive Summary & Phase-1 Scope

AquaSense AI is a location-aware water quality monitoring and risk assessment web platform designed with **Pune, Maharashtra, India** as the initial pilot testing region.

### 1.1 In-Scope (Phase 1 — Software Only)
1. Exploratory data analysis and empirical audit of `waterborne_disease_dataset.csv`.
2. Modular ML pipeline (Random Forest & XGBoost benchmark, preprocessing, metrics, confusion matrix, feature importance, saved artifacts) with strict honesty about dataset target limitations.
3. Manual water sample entry and risk assessment with BIS IS 10500:2012 / WHO reference ranges, parameter flags, and explainable outputs.
4. Pune pilot-region monitoring with curated locality coordinates, Leaflet map visualization, locality counts, and trend charts (clearly separating **Demonstration Data** from **User-Submitted Samples** and **Unverified CSV Records**).
5. Persistent SQLite database storing samples, predictions, locations, alerts, and model metadata.
6. Seven-page React + TypeScript environmental monitoring web dashboard connected to FastAPI REST endpoints, including CSV export and rule/assessment-driven alerting.

### 1.2 Explicitly Out-of-Scope (Deferred to Phase 2+)
- Waterborne disease prediction / epidemiological outbreak forecasting (`disease` classification).
- ESP32 microcontroller firmware, LoRa/Wi-Fi telemetry ingestion, or live physical sensor hardware communication.
- Automated SMS/Email gateways or municipal SCADA actuation.
- Diagnostic medical advice, potability certification, or treatment control.

> **Architectural Mandate:** Backend schemas, services, and sensor status endpoints must remain modular so an ESP32 telemetry adapter (`POST /api/v1/telemetry/ingest`) and a Phase-2 Disease Risk service can be attached without refactoring Phase-1 tables or UI routes.

---

## 2. Target Users (Aligned with BE Project UML)

1. **Environmental / Municipal Analyst (System Administrator):** Enters field/manual water samples, monitors Pune localities on the map, reviews alerts and parameter deviations, inspects ML evaluation metrics, and exports CSV reports.
2. **Community / Field Reviewer (End User):** Checks regional water quality overview, reviews individual sample assessments with understandable reference ranges, and views historical trends.

---

## 3. Data Provenance & Integrity Rules (Non-Negotiable)

Every record displayed in the UI or stored in SQLite must carry an explicit `data_origin` classification:
1. **`USER_MANUAL`** — Samples entered live through the AquaSense AI prediction/sample form.
2. **`DEMO_PUNE`** — Clearly labelled demonstration records seeded for Pune localities (used solely so the Pune map, trends, and dashboard can be demonstrated realistically without fabricating real lab measurements).
3. **`CSV_BENCHMARK`** — Aggregated statistics / sample distributions derived from `waterborne_disease_dataset.csv` (never misrepresented as verified Pune field samples).

**Mandatory Disclaimers:**
- Every prediction result must state: *"Advisory assessment only — not a certified laboratory drinking-water test."*
- Sensor page must state: **`Not Connected – Hardware Integration Pending`**.

---

## 4. Reference Standards for Individual Parameters

All parameter checks on the Water Quality Prediction and Alerts pages must cite their exact standard source:

| Parameter | Unit | Acceptable / Normal Range | Permissible / Caution Range | High-Risk / Abnormal Trigger | Authoritative Source |
|---|---|---|---|---|---|
| **pH** | pH scale | `6.5 – 8.5` | Borderline: `6.5–6.8` or `8.2–8.5` (disinfection sensitivity) | `< 6.5` or `> 8.5` | **BIS IS 10500:2012** (No relaxation beyond 6.5–8.5) & **WHO GDWQ (4th ed.)** |
| **TDS** | mg/L | `≤ 500` | `> 500 – 2000` (Acceptable exceeded; permissible in absence of alternate source) | `> 2000` | **BIS IS 10500:2012** (Table 1: 500 acceptable / 2000 permissible) |
| **Turbidity** | NTU | `≤ 1.0` | `> 1.0 – 5.0` | `> 5.0` | **BIS IS 10500:2012** (1 NTU acceptable / 5 NTU permissible) & **WHO GDWQ** (median < 1 NTU; operational < 5 NTU) |
| **Temperature** | °C | `10.0 – 25.0` (aesthetic/operational reference) | `> 25.0 – 32.0` or `< 10.0` (elevated microbial/chlorine decay risk) | `> 32.0` or `< 5.0` | **WHO GDWQ** (no fixed health guideline; cool water preferred; higher temp accelerates microbial growth & taste issues) |

### Status Labels
Only the following four status labels are permitted across the application:
- **`Safe`** — All measured parameters within acceptable limits (and no high-risk flags).
- **`Moderate Risk`** — One or more parameters in permissible/caution range (e.g., TDS `501–2000 mg/L`, Turbidity `1.1–5.0 NTU`, borderline pH/temperature), requiring monitoring or filtration.
- **`High Risk`** — One or more parameters exceed maximum permissible limits (`pH < 6.5` or `> 8.5`, `TDS > 2000 mg/L`, `Turbidity > 5.0 NTU`).
- **`Assessment Unavailable`** — Displayed whenever a valid ML potability classification cannot be claimed (e.g., missing validated target in CSV for certified potability, or incomplete inputs).

---

## 5. Page-by-Page Functional Requirements

### Page A: Overview Dashboard (`/`)
- **KPI Cards (from SQLite DB, never hardcoded):**
  - Total Samples Analysed (broken down by `User Submitted` vs `Pune Demo`)
  - Risk Status Counts (`Safe`, `Moderate Risk`, `High Risk`, `Assessment Unavailable` — only where supported by valid assessments)
  - Latest Water-Quality Assessment (status badge, locality, timestamp)
  - Average pH, Average TDS (mg/L), Average Turbidity (NTU) across active database samples
- **Panels & Charts (Recharts):**
  - Recent Alerts feed (linked to Alerts page)
  - Sample Distribution by Pune Locality (bar chart)
  - Water-Quality Trend Chart over time (multi-series or selectable metric: pH / TDS / Turbidity)
- **Filter Toggle:** Allow viewing `All Samples (Demo + Manual)` vs `Manual Entries Only` so demonstration data is never confused with user-entered records.

### Page B: Water Quality Prediction (`/predict`)
- **Input Form:**
  - `pH` (numeric, physical validation `0.0 – 14.0`)
  - `TDS` (numeric, `mg/L`, `>= 0`)
  - `Turbidity` (numeric, `NTU`, `>= 0`)
  - `Temperature` (numeric, `°C`, `0.0 – 60.0`)
  - `Location` (Region: Pune Pilot or Other; Locality selector from curated Pune localities OR custom locality + optional lat/lon)
  - `Water Source` (`Tap`, `Borewell`, `Well`, `River`, `Other`)
  - Optional checkbox/toggle: Save sample & prediction to database (default: checked, or explicit "Analyse & Save Sample").
- **Post-Submission Output:**
  - Overall Water-Quality Assessment badge (`Safe` / `Moderate Risk` / `High Risk`, plus explicit note on ML Potability status: `Assessment Unavailable` as certified potability or clearly labelled **Synthetic CSV Benchmark Reference** — per user sign-off).
  - Individual parameter cards showing observed value, unit, reference range, source citation (`BIS IS 10500:2012` / `WHO`), and normal/caution/abnormal indicator.
  - Explainable breakdown of why the risk status was assigned (abnormal parameters + feature contribution/rule explanation).
  - Prediction timestamp, sample ID, and selected location.
  - Non-certification disclaimer banner.

### Page C: Pune Monitoring (`/pune-monitoring`)
- **Pilot Region Overview:** Pune, Maharashtra context + clear banner explaining why CSV records labelled `Pune` are excluded from verified geo-analysis (coordinate validation audit summary).
- **Interactive Leaflet Map:** Plot Pune pilot localities and saved samples with color-coded status markers (`Safe` = teal/emerald, `Moderate Risk` = amber, `High Risk` = coral/red) and popups showing origin (`DEMO_PUNE` vs `USER_MANUAL`), readings, and timestamp.
- **Locality Management & Filtering:** Filter by locality, water source, risk status, and data origin (`All` / `Manual Only` / `Demo Only`).
- **Locality Breakdown & Trends:** Sample counts by locality + locality trend chart when sufficient time-ordered samples exist (`>= 2` samples).
- **Add/Verify Locality:** Ability to inspect sample details in a drawer/table or add a custom locality with coordinates.

### Page D: Sample History (`/history`)
- Searchable, filterable, paginated table of all stored `water_samples` joined with `prediction_results`.
- Columns: Sample ID, Timestamp, Location / Locality, Water Source, pH, TDS, Turbidity, Temp, Assessment Status, Data Origin (`User` / `Demo`).
- Filters: Search text, Location/Locality, Water Source, Risk Status, Date range, Data Origin.
- **CSV Export:** Server-backed endpoint (`GET /api/v1/samples/export`) downloading filtered records as `.csv`.

### Page E: Sensor Information (`/sensors`)
- Hardware readiness card for the **ESP32 Portable Sensor Node (Phase 2)** showing explicit badge: **`Not Connected – Hardware Integration Pending`**.
- Specification cards for the 4 planned parameters (`pH`, `TDS`, `Turbidity`, `Temperature`): planned transducer type, measurement unit, expected operating range, calibration notes, and current source mode (`Manual Entry / Demo Values Only`).
- Clear CTA button linking directly to `/predict` for manual entry.

### Page F: Alerts and Notifications (`/alerts`)
- Alerts automatically generated when a saved sample triggers caution/abnormal BIS/WHO thresholds or `High Risk` / `Moderate Risk` assessment.
- Fields displayed: Alert ID, Alert Type (e.g., `Threshold Exceedance`, `High Risk Sample`), Parameter, Observed Reading, Reference Threshold + Source, Severity (`Critical` / `Warning` / `Info`), Date & Time, Related Sample Location, Acknowledge/Status action.
- Filters by Severity, Parameter, Location, and Acknowledged state.

### Page G: Model Performance (`/model-performance`)
- Displays **honest, dynamically loaded metrics** from `ml/saved_models/model_report.json` & SQLite `model_metadata` (zero hardcoded numbers):
  - Dataset Overview (`waterborne_disease_dataset.csv`: 1,048,575 rows, 41 columns, audit findings).
  - Target & Limitation Notice: Explicit scientific explanation of why `disease` and `water_quality_index` cannot support a certified `Safe/Unsafe` drinking-water classifier without lab-verified potability labels.
  - Benchmark Comparison (Random Forest vs. XGBoost on the synthetic WQI risk-band benchmark `[WQI >= 60 vs <= 45]` using Phase-1 features): Training/Test split sizes, CV details, Accuracy, Precision, Recall, F1-score, Confusion Matrix heatmap/grid, and Feature Importance bar chart.

---

## 6. UI/UX Design Direction

- **Brand:** `AquaSense AI` | `Smart Water Quality Monitoring & Risk Assessment`
- **Visual Style:** Clean scientific environmental analytics platform.
  - Backgrounds: `#F8FAFC` (light slate-grey canvas), `#FFFFFF` cards with crisp `1px solid #E2E8F0` borders.
  - Brand Palette: Deep Navy (`#0F2942` / `#1E3A5F` sidebar & headings) + Scientific Teal (`#0D9488` / `#0F766E` primary actions & healthy status).
  - Status Badges: `Safe` (Emerald/Teal), `Moderate Risk` (Amber), `High Risk` (Rose/Red), `Assessment Unavailable` (Slate).
  - Data Origin Badges: `Manual` (Navy/Blue outline), `Demo` (Slate dashed badge).
- **Layout:** Persistent left sidebar navigation (collapsible on mobile), top context bar showing pilot region (`Pune, Maharashtra`) & hardware status pill (`Sensors: Pending Phase 2`), clean tabular numerals (`tabular-nums`), minimal purposeful transitions.
