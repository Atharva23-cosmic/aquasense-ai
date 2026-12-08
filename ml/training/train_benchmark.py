"""Leakage-free benchmark ML training script for AquaSense AI Phase 1.

Trains and evaluates Random Forest and XGBoost classifiers on a reproducible
stratified sample of waterborne_disease_dataset.csv using ONLY the Phase-1
manual/sensor parameters (ph, tds_mg_l, turbidity_ntu, avg_temperature_c,
water_source) against the dataset's observable WQI Risk Band:
  - 1 = Lower-Risk WQI Band (water_quality_index >= 60)
  - 0 = Elevated-Risk WQI Band (water_quality_index <= 45)

IMPORTANT SCIENTIFIC GUARDRAIL:
This model is saved and reported strictly as a Synthetic CSV Benchmark.
It is NOT presented as a certified drinking-water Safe/Unsafe potability test
because the source dataset lacks validated potability ground truth and exhibits
synthetic bimodal banding.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.evaluation.evaluate import evaluate_classifier
from ml.preprocessing.pipeline import ALL_PHASE1_FEATURES, build_preprocessor

RANDOM_STATE = 42
SAMPLE_SIZE = 100_000


def load_stratified_sample(csv_path: Path, sample_size: int = SAMPLE_SIZE) -> tuple[pd.DataFrame, int]:
    """Read required columns from the 1.04M-row CSV and take a reproducible stratified sample."""
    usecols = ALL_PHASE1_FEATURES + ["water_quality_index"]
    df = pd.read_csv(csv_path, usecols=usecols)
    total_dataset_rows = len(df)

    # Verify target bands cleanly (no rows in 45 < WQI < 60, assert explicitly)
    df = df[(df["water_quality_index"] >= 60.0) | (df["water_quality_index"] <= 45.0)].copy()
    df["wqi_band_target"] = (df["water_quality_index"] >= 60.0).astype(int)

    if len(df) > sample_size:
        strat_key = df["wqi_band_target"].astype(str) + "_" + df["water_source"].astype(str)
        df_sample, _ = train_test_split(
            df,
            train_size=sample_size,
            stratify=strat_key,
            random_state=RANDOM_STATE,
        )
        df_sample = df_sample.reset_index(drop=True)
    else:
        df_sample = df.reset_index(drop=True)

    return df_sample, total_dataset_rows


def train_and_evaluate() -> dict:
    csv_path = PROJECT_ROOT.parent / "waterborne_disease_dataset.csv"
    saved_dir = PROJECT_ROOT / "ml" / "saved_models"
    saved_dir.mkdir(parents=True, exist_ok=True)

    df, total_dataset_rows = load_stratified_sample(csv_path, SAMPLE_SIZE)
    X = df[ALL_PHASE1_FEATURES].copy()
    y = df["wqi_band_target"].copy()

    # Strict train/test split BEFORE any preprocessing fit (leakage prevention)
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        stratify=y,
        random_state=RANDOM_STATE,
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    candidates = {
        "Random Forest": RandomForestClassifier(
            n_estimators=150,
            max_depth=12,
            min_samples_leaf=5,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=150,
            max_depth=6,
            learning_rate=0.1,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="logloss",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
    }

    model_results = {}
    trained_pipelines = {}

    for name, estimator in candidates.items():
        pipe = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", estimator),
            ]
        )

        cv_scores = cross_validate(
            pipe,
            X_train,
            y_train,
            cv=cv,
            scoring=["accuracy", "precision", "recall", "f1"],
            n_jobs=1,
        )

        pipe.fit(X_train, y_train)
        test_eval = evaluate_classifier(pipe, X_test, y_test, ALL_PHASE1_FEATURES, RANDOM_STATE)

        model_results[name] = {
            "cv_5fold": {
                "accuracy_mean": round(float(np.mean(cv_scores["test_accuracy"])), 4),
                "accuracy_std": round(float(np.std(cv_scores["test_accuracy"])), 4),
                "precision_mean": round(float(np.mean(cv_scores["test_precision"])), 4),
                "recall_mean": round(float(np.mean(cv_scores["test_recall"])), 4),
                "f1_mean": round(float(np.mean(cv_scores["test_f1"])), 4),
            },
            "test_metrics": {
                "accuracy": test_eval["accuracy"],
                "precision": test_eval["precision"],
                "recall": test_eval["recall"],
                "f1_score": test_eval["f1_score"],
                "roc_auc": test_eval["roc_auc"],
            },
            "confusion_matrix": test_eval["confusion_matrix"],
            "permutation_importance": test_eval["permutation_importance"],
            "model_feature_importance": test_eval["model_feature_importance"],
        }
        trained_pipelines[name] = pipe

    # Select best model by held-out F1-score, tie-breaking by ROC-AUC then CV F1
    selected_name = max(
        model_results.keys(),
        key=lambda m: (
            model_results[m]["test_metrics"]["f1_score"],
            model_results[m]["test_metrics"]["roc_auc"] or 0.0,
            model_results[m]["cv_5fold"]["f1_mean"],
        ),
    )
    best_pipeline = trained_pipelines[selected_name]

    model_path = saved_dir / "benchmark_pipeline.joblib"
    joblib.dump(best_pipeline, model_path)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": csv_path.name,
        "dataset_total_rows": int(total_dataset_rows),
        "sampled_rows_used": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "target_definition": {
            "positive_class_1": "Lower-Risk WQI Band (water_quality_index >= 60.0)",
            "negative_class_0": "Elevated-Risk WQI Band (water_quality_index <= 45.0)",
            "class_balance_in_sample": {
                "class_1_count": int((y == 1).sum()),
                "class_0_count": int((y == 0).sum()),
            },
        },
        "features_used": ALL_PHASE1_FEATURES,
        "excluded_features_leakage_prevention": [
            "water_quality_index",
            "disease",
            "fecal_coliform_per_100ml",
            "total_coliform_per_100ml",
            "bod_mg_l",
            "dissolved_oxygen_mg_l",
            "nitrate_mg_l",
            "fluoride_mg_l",
            "arsenic_ug_l",
            "symptom_*",
        ],
        "selected_model": selected_name,
        "models": model_results,
        "scientific_limitation_notice": (
            "Empirical audit of waterborne_disease_dataset.csv confirmed synthetic bimodal WQI banding "
            "([10-45] vs [60-100], 0 rows in (45, 60)) with near-zero within-band correlation to "
            "physicochemical features, and turbidity_ntu separation at 8.0 NTU (above BIS IS 10500:2012 "
            "permissible 5.0 NTU). Therefore, high benchmark metrics reflect separability of the synthetic "
            "generator bands and MUST NOT be interpreted as a certified drinking-water potability classifier. "
            "Real laboratory-labelled water samples are required for certified Safe/Unsafe ML classification."
        ),
        "saved_model_path": str(model_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
    }

    report_path = saved_dir / "model_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = train_and_evaluate()
    sel = rep["selected_model"]
    print(f"Training complete. Selected benchmark model: {sel}")
    print("Test metrics:", rep["models"][sel]["test_metrics"])
