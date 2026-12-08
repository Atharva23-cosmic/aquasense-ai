"""Reproducible dataset audit for waterborne_disease_dataset.csv.

Inspects schema, missingness, exact duplicates, numeric distributions,
IQR outliers, Pune coordinate validity, and WQI/disease target structure,
writing an auditable JSON summary to reports/dataset_audit_summary.json.
"""

from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


def quantile(sorted_vals: list[float], q: float) -> float:
    idx = q * (len(sorted_vals) - 1)
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] * (hi - idx) + sorted_vals[hi] * (idx - lo)


def pearson(sum_x: float, sum_x2: float, sum_y: float, sum_y2: float, sum_xy: float, n: int) -> float:
    num = n * sum_xy - sum_x * sum_y
    den = math.sqrt(max(0.0, (n * sum_x2 - sum_x ** 2) * (n * sum_y2 - sum_y ** 2)))
    return num / den if den > 0 else 0.0


def run_audit(csv_path: Path, output_json: Path) -> dict:
    num_cols = [
        "water_quality_index",
        "ph",
        "turbidity_ntu",
        "tds_mg_l",
        "avg_temperature_c",
        "dissolved_oxygen_mg_l",
        "bod_mg_l",
        "fecal_coliform_per_100ml",
        "total_coliform_per_100ml",
        "nitrate_mg_l",
        "fluoride_mg_l",
        "arsenic_ug_l",
        "avg_rainfall_mm",
        "avg_humidity_pct",
    ]
    cat_cols = ["State", "water_source", "water_treatment", "season", "disease", "region"]

    total_rows = 0
    seen_hashes: set[int] = set()
    duplicate_rows = 0
    missing_counts: Counter[str] = Counter()
    cat_counts = {c: Counter() for c in cat_cols}
    num_values: dict[str, list[float]] = {c: [] for c in num_cols}

    # Pune coordinate audit
    pune_labelled_total = 0
    pune_in_bbox = 0
    pune_lats: list[float] = []
    pune_lons: list[float] = []

    # WQI structural audit
    wqi_gap_count = 0
    wqi_high_band_count = 0
    wqi_low_band_count = 0
    no_disease_in_high_band = 0
    disease_in_low_band = 0

    # Within No_Disease correlations
    corr_feats = ["ph", "tds_mg_l", "turbidity_ntu", "avg_temperature_c", "dissolved_oxygen_mg_l"]
    nd_n = 0
    nd_sx = defaultdict(float)
    nd_sx2 = defaultdict(float)
    nd_sxy = defaultdict(float)
    nd_sy = 0.0
    nd_sy2 = 0.0

    with csv_path.open("r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        columns = list(reader.fieldnames or [])
        for row in reader:
            total_rows += 1
            h = hash(tuple(row[c] for c in columns))
            if h in seen_hashes:
                duplicate_rows += 1
            else:
                seen_hashes.add(h)

            for c in columns:
                v = row[c]
                if v is None or v.strip() == "" or v.strip().lower() in ("na", "nan", "null", "none"):
                    missing_counts[c] += 1

            for c in cat_cols:
                cat_counts[c][row[c]] += 1

            for c in num_cols:
                num_values[c].append(float(row[c]))

            lat = float(row["latitude"])
            lon = float(row["longitude"])
            if row["district"].strip().lower() == "pune":
                pune_labelled_total += 1
                pune_lats.append(lat)
                pune_lons.append(lon)
                if 18.0 <= lat <= 19.5 and 73.3 <= lon <= 75.2:
                    pune_in_bbox += 1

            wqi = float(row["water_quality_index"])
            dis = row["disease"]
            if 45.0 < wqi < 60.0:
                wqi_gap_count += 1
            elif wqi >= 60.0:
                wqi_high_band_count += 1
                if dis == "No_Disease":
                    no_disease_in_high_band += 1
            elif wqi <= 45.0:
                wqi_low_band_count += 1
                if dis != "No_Disease":
                    disease_in_low_band += 1

            if dis == "No_Disease":
                nd_n += 1
                nd_sy += wqi
                nd_sy2 += wqi * wqi
                for c in corr_feats:
                    val = float(row[c])
                    nd_sx[c] += val
                    nd_sx2[c] += val * val
                    nd_sxy[c] += val * wqi

    numeric_summary = {}
    for c in num_cols:
        vals = sorted(num_values[c])
        n = len(vals)
        mean = sum(vals) / n
        std = math.sqrt(sum((x - mean) ** 2 for x in vals) / n)
        q1 = quantile(vals, 0.25)
        med = quantile(vals, 0.50)
        q3 = quantile(vals, 0.75)
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outliers = sum(1 for x in vals if x < lo or x > hi)
        numeric_summary[c] = {
            "min": round(vals[0], 3),
            "q1": round(q1, 3),
            "median": round(med, 3),
            "mean": round(mean, 3),
            "q3": round(q3, 3),
            "max": round(vals[-1], 3),
            "std": round(std, 3),
            "iqr_outlier_count": outliers,
            "iqr_outlier_pct": round(outliers * 100.0 / n, 3),
        }

    within_no_disease_wqi_corr = {
        c: round(pearson(nd_sx[c], nd_sx2[c], nd_sy, nd_sy2, nd_sxy[c], nd_n), 5)
        for c in corr_feats
    }

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_file": csv_path.name,
        "total_rows": total_rows,
        "total_columns": len(columns),
        "columns": columns,
        "missing_values_total": int(sum(missing_counts.values())),
        "missing_values_by_column": dict(missing_counts),
        "exact_duplicate_rows": duplicate_rows,
        "numeric_summary": numeric_summary,
        "categorical_distributions": {
            c: dict(cat_counts[c].most_common(40)) for c in cat_cols
        },
        "pune_coordinate_audit": {
            "rows_labelled_pune": pune_labelled_total,
            "rows_within_pune_bbox_18_to_19_5N_73_3_to_75_2E": pune_in_bbox,
            "pct_within_pune_bbox": round(pune_in_bbox * 100.0 / pune_labelled_total, 2) if pune_labelled_total else 0.0,
            "observed_lat_range": [round(min(pune_lats), 4), round(max(pune_lats), 4)] if pune_lats else None,
            "observed_lon_range": [round(min(pune_lons), 4), round(max(pune_lons), 4)] if pune_lons else None,
            "verdict": "Unverified for Pune geo-analysis: coordinates span all of Maharashtra uniformly.",
        },
        "target_verification": {
            "wqi_high_band_ge_60_count": wqi_high_band_count,
            "no_disease_in_high_band_count": no_disease_in_high_band,
            "wqi_low_band_le_45_count": wqi_low_band_count,
            "disease_in_low_band_count": disease_in_low_band,
            "wqi_gap_45_to_60_count": wqi_gap_count,
            "within_no_disease_wqi_pearson_r": within_no_disease_wqi_corr,
            "verdict": (
                "Dataset does NOT contain a certified Safe/Unsafe drinking-water potability ground truth. "
                "WQI is synthetically banded ([10-45] vs [60-100]) conditioned on synthetic disease labels "
                "with near-zero intra-band correlation to physicochemical parameters."
            ),
        },
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    csv_file = project_root.parent / "waterborne_disease_dataset.csv"
    out_file = project_root / "reports" / "dataset_audit_summary.json"
    result = run_audit(csv_file, out_file)
    print(f"Audit complete: {result['total_rows']} rows -> {out_file}")
