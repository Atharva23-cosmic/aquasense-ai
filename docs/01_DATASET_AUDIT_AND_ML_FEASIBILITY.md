# AquaSense AI — Dataset Audit & ML Feasibility Report

> **Document Purpose:** Empirical inspection of `waterborne_disease_dataset.csv` prior to any ML training or backend implementation, establishing ground-truth constraints so no assumptions, fabricated labels, or invalid claims enter the codebase.

---

## 1. Dataset Overview

| Property | Observed Value |
|---|---|
| Source File | `waterborne_disease_dataset.csv` (209,195,874 bytes / ~199.5 MB) |
| Total Rows | **1,048,575** (exact Excel `.xlsx` 1,048,576-row limit minus header) |
| Total Columns | **41** |
| Missing / Null / Empty Values | **0** across all 41 columns |
| Exact Duplicate Rows | **0** |
| Geographic Coverage | **36** Indian States/UTs; within Maharashtra (`61,002` rows), **36** districts |

### 1.1 Column Inventory (41 Columns)

- **Location & Demographics (9):** `State`, `district`, `region`, `latitude`, `longitude`, `is_urban`, `population_density`, `age`, `gender`
- **Water Source & Treatment (2):** `water_source`, `water_treatment`
- **Water Quality & Microbial Indicators (11):** `water_quality_index`, `ph`, `turbidity_ntu`, `dissolved_oxygen_mg_l`, `bod_mg_l`, `fecal_coliform_per_100ml`, `total_coliform_per_100ml`, `tds_mg_l`, `nitrate_mg_l`, `fluoride_mg_l`, `arsenic_ug_l`
- **Sanitation & Hygiene (4):** `open_defecation_rate`, `toilet_access`, `sewage_treatment_pct`, `handwashing_practice`
- **Temporal & Meteorological (6):** `month`, `season`, `avg_temperature_c`, `avg_rainfall_mm`, `avg_humidity_pct`, `flooding`
- **Clinical Symptoms & Label (9):** `symptom_diarrhea`, `symptom_vomiting`, `symptom_fever`, `symptom_abdominal_pain`, `symptom_dehydration`, `symptom_jaundice`, `symptom_bloody_stool`, `symptom_skin_rash`, `disease`

---

## 2. Statistical & Outlier Summary (Full 1,048,575 Rows)

| Column | Min | Q1 (25%) | Median | Mean | Q3 (75%) | Max | Std Dev | IQR Outliers |
|---|---|---|---|---|---|---|---|---|
| `water_quality_index` | 10.00 | 24.60 | 35.40 | 48.12 | 75.10 | 100.00 | 27.76 | 0 (0.00%) |
| `ph` | 6.00 | 6.93 | 7.33 | 7.34 | 7.75 | 8.50 | 0.55 | 0 (0.00%) |
| `turbidity_ntu` | 0.00 | 5.00 | 15.40 | 17.08 | 28.00 | 50.00 | 13.09 | 0 (0.00%) |
| `tds_mg_l` | 50.00 | 319.40 | 528.50 | 656.12 | 969.60 | 2000.00 | 428.06 | 3,057 (0.29%) |
| `avg_temperature_c` | 5.00 | 24.50 | 29.50 | 28.86 | 34.00 | 48.00 | 8.26 | 29,188 (2.78%) |
| `dissolved_oxygen_mg_l` | 2.00 | 4.50 | 6.30 | 7.11 | 9.60 | 14.00 | 3.23 | 0 (0.00%) |
| `bod_mg_l` | 0.00 | 3.10 | 10.50 | 10.82 | 17.60 | 30.00 | 8.10 | 0 (0.00%) |
| `fecal_coliform_per_100ml` | 0.00 | 63.00 | 926.00 | 1168.07 | 1979.00 | 5000.00 | 1192.22 | 3,121 (0.30%) |
| `total_coliform_per_100ml` | 0.00 | 187.00 | 2039.00 | 2608.05 | 4547.00 | 10000.00 | 2588.78 | 0 (0.00%) |
| `nitrate_mg_l` | 0.00 | 11.90 | 21.80 | 28.04 | 44.00 | 80.00 | 19.96 | 0 (0.00%) |
| `fluoride_mg_l` | 0.00 | 0.48 | 0.83 | 0.98 | 1.43 | 3.00 | 0.65 | 4,993 (0.48%) |
| `arsenic_ug_l` | 0.00 | 5.80 | 13.30 | 20.84 | 34.30 | 80.00 | 18.50 | 3,716 (0.35%) |
| `avg_rainfall_mm` | 5.00 | 25.60 | 58.30 | 191.11 | 315.30 | 1000.00 | 230.97 | 37,580 (3.58%) |
| `avg_humidity_pct` | 20.00 | 48.10 | 62.40 | 63.48 | 79.80 | 98.00 | 18.83 | 0 (0.00%) |

### Categorical Distributions

- `water_source`: `Piped` (220,191), `River` (187,434), `Borewell` (187,015), `Open Well` (168,232), `Pond` (146,468), `Tanker` (76,079), `Rainwater` (63,156).
- `water_treatment`: `Untreated` (499,510), `Chlorinated` (213,029), `Filtered` (189,117), `Boiled` (146,919).
- `season`: `Monsoon` (384,121), `Post-Monsoon` (255,946), `Summer` (222,092), `Winter` (186,416).
- `disease`: `No_Disease` (420,072 / 40.06%), `Typhoid` (126,004 / 12.02%), `Dysentery` (104,807 / 10.00%), `Giardiasis` (104,684 / 9.98%), `Hepatitis_A` (83,885 / 8.00%), `Cholera` (83,796 / 7.99%), `Hepatitis_E` (73,053 / 6.97%), `Leptospirosis` (52,274 / 4.99%).

---

## 3. Critical Data Validity Findings

### Finding 1 — District vs. Coordinate Mismatch (Pune Cannot Be Used Directly from CSV)
- There are **1,697** rows with `State = "Maharashtra"` and `district = "Pune"`.
- However, their coordinates span `latitude: 15.5053° to 21.9991° N` and `longitude: 72.5017° to 80.4993° E` — the **entire state of Maharashtra** (e.g., coordinates near Kolhapur, Gondia, and Nandurbar).
- Only **99 / 1,697 (5.83%)** fall inside Pune district's geographic bounding box (`18.0–19.5° N, 73.3–75.2° E`), and only **73 / 1,697** fall inside `18.2–19.3° N, 73.3–75.1° E` — essentially identical to non-Pune districts in that same box (`Gondia: 84`, `Gadchiroli: 80`, `Hingoli: 78`).
- **Conclusion:** Coordinates were generated uniformly across each state independent of the `district` field. Unverified CSV records labelled `Pune` **must not** be presented as confirmed Pune water-quality samples or plotted on the Pune pilot map as real Pune field readings.

### Finding 2 — Synthetic Bimodal Target Structure & Zero Within-Band WQI Correlation
- `water_quality_index` has **0 rows** strictly between `45.0` and `60.0`:
  - **Mode A (`WQI ∈ [60.0, 100.0]`):** `420,072` rows (`40.06%`). **100%** have `disease == "No_Disease"`.
  - **Mode B (`WQI ∈ [10.0, 45.0]`):** `628,503` rows (`59.94%`). **100%** have a non-`No_Disease` label (`Cholera [10–35]`, `Dysentery [12–38]`, `Hepatitis_E [12–38]`, `Typhoid [15–40]`, `Hepatitis_A [15–40]`, `Leptospirosis [15–40]`, `Giardiasis [18–45]`).
- Within `No_Disease` (`n = 420,072`), `water_quality_index` is uniformly distributed across `[60, 100]` (~52,400 rows per 5-point bin) with near-zero Pearson correlation to every water parameter:
  - `ph`: $r = -0.00170$
  - `tds_mg_l`: $r = +0.00183$
  - `turbidity_ntu`: $r = +0.00076$
  - `avg_temperature_c`: $r = -0.00097$
  - `dissolved_oxygen_mg_l`: $r = +0.00216$
- **Conclusion:** `water_quality_index` in this CSV was **not calculated from physicochemical parameters** (such as NSF-WQI or Weighted Arithmetic WQI); it was independently generated inside synthetic bands conditioned on the `disease` column.

### Finding 3 — Feature-Space Separation & Missing Real-World Failure Modes
- Across the two modes (`No_Disease / WQI >= 60` vs. `Disease / WQI <= 45`):
  - `turbidity_ntu`: `0.0–8.0 NTU` vs. `8.0–50.0 NTU` (almost 100% hard-threshold separation at `8.0 NTU`).
  - `ph`: `6.8–8.5` vs. `6.0–8.2` (never `< 6.0` or `> 8.5` anywhere in the 1M rows).
  - `tds_mg_l`: `50–500 mg/L` vs. `250–2000 mg/L`.
  - `avg_temperature_c`: `5.0–48.0 °C` in both modes ($r = -0.0799$ with WQI).
- Note that `No_Disease` allows `turbidity_ntu` up to `8.0 NTU`, whereas **BIS IS 10500:2012** drinking-water standards specify `1 NTU` (acceptable) and `5 NTU` (permissible limit in absence of alternate source).

---

## 4. Target-Variable Verification & ML Feasibility Conclusion

1. **Is `disease` a valid water-potability label?**
   **No.** `disease` reflects synthetic clinical/epidemiological outcomes coupled with hygiene, sanitation, and weather columns (`open_defecation_rate`, `toilet_access`, `handwashing_practice`, `flooding`, `symptom_*`). Phase 1 explicitly excludes disease prediction.
2. **Does `water_quality_index` provide a certified Safe / Moderate Risk / High Risk drinking-water classification target?**
   **No.** Because `WQI` is synthetically banded (`[10–45]` vs `[60–100]` with a gap at `(45, 60)` and zero intra-band correlation with water chemistry), it does **not** constitute a validated drinking-water potability ground truth, and contains no `Moderate Risk` class.
3. **What happens if a classifier is trained naively on `(pH, TDS, Turbidity, Temperature)` using `WQI >= 60` as "Safe"?**
   - A Random Forest or XGBoost model will achieve artificially high CV/test metrics (~99%+) simply by learning the synthetic generator boundary (`turbidity_ntu <= 8.0`, `tds_mg_l <= 500`, `ph >= 6.8`).
   - On real manual samples outside the synthetic support (e.g., `pH = 4.5`, `pH = 9.8`, `Turbidity = 6.5 NTU` exceeding BIS 5 NTU, or `TDS = 1200 mg/L` with `Turbidity = 0.5 NTU`), a naive model trained solely on this CSV would behave unreliably or contradict BIS/WHO drinking-water guidelines.

### Required Additional Data for a Certified Safe/Unsafe ML Classifier
To train a genuine, deployable drinking-water potability classifier in a future phase, AquaSense AI requires:
- **Laboratory-labelled field water samples** (e.g., Pune Municipal Corporation / GSDA / CPCB monitoring records paired with certified BIS IS 10500:2012 or WHO potability determinations), **or** a real-world potability dataset containing true parameter-derived Safe / Moderate Risk / High Risk labels across full operating ranges (`pH 0–14`, extreme TDS, microbiological confirmation).

### Recommended Phase-1 Assessment & ML Strategy (Subject to User Confirmation)
1. **ML Pipeline (Honest Experimental Benchmark):** Train and rigorously evaluate **Random Forest** and **XGBoost** on a leakage-free, stratified subset of `waterborne_disease_dataset.csv` using only the Phase-1 accessible inputs (`ph`, `tds_mg_l`, `turbidity_ntu`, `avg_temperature_c`, `water_source`) against the dataset's observable **Synthetic Risk Band** (`WQI >= 60` vs. `WQI <= 45`) — **explicitly labelled everywhere in the UI and reports as a Synthetic Dataset Benchmark (`WQI Band Classifier`), NOT a certified Safe/Unsafe drinking-water test**.
2. **Primary Water-Quality Assessment (Manual Entry):** Use a **transparent, deterministic Standards-Based Risk Engine (BIS IS 10500:2012 & WHO Guidelines)** to assign `Safe`, `Moderate Risk`, or `High Risk`, compute parameter-by-parameter flags & explanations, and either:
   - Display `Assessment Unavailable` for **certified ML potability** alongside the **Standards-Based Risk Tier** + optional **Experimental CSV Benchmark Risk Score**, **OR**
   - Strictly restrict the classification badge to the **Standards-Based Risk Assessment** while clearly documenting the CSV ML limitation on the Model Performance page. *(See Review Checklist in Doc 04 for final sign-off.)*
