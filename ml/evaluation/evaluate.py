"""Evaluation utilities for AquaSense AI benchmark classifiers."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def evaluate_classifier(
    pipeline: Any,
    X_test,
    y_test,
    feature_names: list[str],
    random_state: int = 42,
) -> dict:
    """Compute classification metrics, confusion matrix, and permutation importance."""
    y_pred = pipeline.predict(X_test)
    y_prob = pipeline.predict_proba(X_test)[:, 1] if hasattr(pipeline, "predict_proba") else None

    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4) if y_prob is not None else None,
        "confusion_matrix": {
            "labels": ["Elevated-Risk WQI Band (10-45)", "Lower-Risk WQI Band (60-100)"],
            "matrix": cm.tolist(),
            "tn": int(cm[0, 0]),
            "fp": int(cm[0, 1]),
            "fn": int(cm[1, 0]),
            "tp": int(cm[1, 1]),
        },
    }

    # Permutation importance on raw input columns (leakage-free, directly interpretable)
    perm = permutation_importance(
        pipeline,
        X_test,
        y_test,
        n_repeats=5,
        random_state=random_state,
        scoring="f1",
        n_jobs=1,
    )
    perm_items = [
        {
            "feature": col,
            "importance_mean": round(float(mean), 5),
            "importance_std": round(float(std), 5),
        }
        for col, mean, std in zip(feature_names, perm.importances_mean, perm.importances_std)
    ]
    perm_items.sort(key=lambda x: x["importance_mean"], reverse=True)

    # Transformed model feature importances (post-OneHot)
    clf = pipeline.named_steps["classifier"]
    pre = pipeline.named_steps["preprocessor"]
    transformed_names = list(pre.get_feature_names_out())
    model_imp = []
    if hasattr(clf, "feature_importances_"):
        raw_imp = np.asarray(clf.feature_importances_, dtype=float)
        for name, val in zip(transformed_names, raw_imp):
            clean_name = name.replace("num__", "").replace("cat__", "")
            model_imp.append({"feature": clean_name, "importance": round(float(val), 5)})
        model_imp.sort(key=lambda x: x["importance"], reverse=True)

    metrics["permutation_importance"] = perm_items
    metrics["model_feature_importance"] = model_imp
    return metrics
