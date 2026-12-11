import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from benchmark_models import compute_metrics


REPORT_DIR = Path("reports/ml")
MODEL_DIR = Path("models/ml")


def main():

    df = pd.read_csv(
        REPORT_DIR / "hybrid_predictions.csv"
    )

    artifact = joblib.load(
        MODEL_DIR / "isolation_forest.joblib"
    )

    original_threshold = float(
        artifact["threshold"]
    )

    y = df["label"].to_numpy()
    scores = df["ml_score"].to_numpy()
    rules = df["rules_prediction"].to_numpy()

    assert np.isfinite(scores).all()

    rules_metrics = compute_metrics(y, rules)

    max_fp = rules_metrics["FP"]

    thresholds = np.unique(
        np.append(scores, original_threshold)
    )

    thresholds = thresholds[
        thresholds <= original_threshold
    ]

    results = []

    for threshold in thresholds:

        ml_pred = (
            scores >= threshold
        ).astype(int)

        hybrid_pred = (
            (rules == 1) | (ml_pred == 1)
        ).astype(int)

        ml_metrics = compute_metrics(
            y, ml_pred
        )

        hybrid_metrics = compute_metrics(
            y, hybrid_pred
        )

        ml_only = int(
            (
                (y == 1)
                & (rules == 0)
                & (ml_pred == 1)
            ).sum()
        )

        results.append({
            "threshold": float(threshold),
            "ml_precision": ml_metrics["precision"],
            "ml_recall": ml_metrics["recall"],
            "ml_f1": ml_metrics["f1_score"],
            "ml_FP": ml_metrics["FP"],
            "ml_FN": ml_metrics["FN"],
            "hybrid_accuracy": hybrid_metrics["accuracy"],
            "hybrid_precision": hybrid_metrics["precision"],
            "hybrid_recall": hybrid_metrics["recall"],
            "hybrid_f1": hybrid_metrics["f1_score"],
            "hybrid_FP": hybrid_metrics["FP"],
            "hybrid_FN": hybrid_metrics["FN"],
            "hybrid_TP": hybrid_metrics["TP"],
            "additional_attacks": ml_only
        })

    comparison = pd.DataFrame(results)

    # Ne pas augmenter les fausses alertes
    eligible = comparison[
        comparison["hybrid_FP"] <= max_fp
    ].copy()

    eligible = eligible.sort_values(
        [
            "hybrid_f1",
            "hybrid_recall",
            "threshold"
        ],
        ascending=False
    )

    assert not eligible.empty

    best = eligible.iloc[0]

    print("===== SEUIL ORIGINAL =====")
    print(original_threshold)

    print("\n===== SEUILS TESTES =====")
    print(len(comparison))

    print("\n===== FAUSSES ALERTES AUTORISEES =====")
    print(max_fp)

    print("\n===== MEILLEURS SEUILS =====")

    columns = [
        "threshold",
        "hybrid_precision",
        "hybrid_recall",
        "hybrid_f1",
        "hybrid_FP",
        "hybrid_FN",
        "additional_attacks"
    ]

    print(
        eligible[columns]
        .head(10)
        .round(6)
        .to_string(index=False)
    )

    print("\n===== SEUIL CANDIDAT =====")
    print(best.to_string())

    comparison.to_csv(
        REPORT_DIR / "threshold_comparison.csv",
        index=False
    )

    metadata = {
        "original_threshold": original_threshold,
        "candidate_threshold": float(
            best["threshold"]
        ),
        "calibration_dataset": "challenge",
        "max_hybrid_fp": int(max_fp),
        "hybrid_f1": float(best["hybrid_f1"]),
        "hybrid_recall": float(best["hybrid_recall"]),
        "additional_attacks": int(
            best["additional_attacks"]
        ),
        "independent_validation": False
    }

    with open(
        REPORT_DIR / "threshold_candidate.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(metadata, file, indent=4)

    print("\n===== MODELE =====")
    print("Modele original conserve")
    print("Aucun reentrainement")
    print("Seuil candidat non deploye")


if __name__ == "__main__":
    main()
