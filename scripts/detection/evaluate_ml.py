from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    ConfusionMatrixDisplay
)

from benchmark_models import (
    compute_metrics,
    anomaly_scores
)

from prepare_ml_dataset import FEATURES


DATA_DIR = Path("data/processed/ml")
MODEL_DIR = Path("models/ml")
REPORT_DIR = Path("reports/ml")

SELECTED_MODEL = "isolation_forest"


def main():

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    test = pd.read_csv(DATA_DIR / "test.csv")

    X_test = test[FEATURES]
    y_test = test["label"].to_numpy()

    assert len(test) == 336
    assert set(y_test) == {0, 1}

    results = []

    predictions_df = test[
        [
            "source",
            "source_ip",
            "window_start",
            "scenarios",
            "label"
        ]
    ].copy()

    print("Observations Test :", len(test))
    print("Comportements normaux :", sum(y_test == 0))
    print("Attaques :", sum(y_test == 1))
    print("Modele retenu :", SELECTED_MODEL)

    for name in [
        "isolation_forest",
        "lof",
        "one_class_svm"
    ]:

        artifact = joblib.load(
            MODEL_DIR / f"{name}.joblib"
        )

        assert artifact["features"] == FEATURES

        model = artifact["model"]
        threshold = artifact["threshold"]

        scores = anomaly_scores(model, X_test)

        assert np.isfinite(scores).all()

        predictions = (
            scores >= threshold
        ).astype(int)

        metrics = compute_metrics(
            y_test, predictions
        )

        metrics["model"] = name
        metrics["threshold"] = threshold

        metrics["roc_auc"] = roc_auc_score(
            y_test, scores
        )

        metrics["average_precision"] = (
            average_precision_score(
                y_test, scores
            )
        )

        results.append(metrics)

        predictions_df[name] = predictions
        predictions_df[name + "_score"] = scores

        print("\n===== " + name.upper() + " =====")

        for key, value in metrics.items():
            print(key, ":", value)

        ConfusionMatrixDisplay.from_predictions(
            y_test,
            predictions,
            labels=[0, 1],
            display_labels=["Normal", "Attaque"],
            cmap="Blues"
        )

        plt.title(name)
        plt.tight_layout()

        plt.savefig(
            REPORT_DIR / f"confusion_{name}.png",
            dpi=150
        )

        plt.close()

    # Comparaison avec la reference sans ML

    baseline_scores = test[
        "total_attempts"
    ].to_numpy()

    baseline_pred = (
        baseline_scores >= 5
    ).astype(int)

    baseline = compute_metrics(
        y_test, baseline_pred
    )

    baseline["model"] = "baseline"
    baseline["threshold"] = 5

    baseline["roc_auc"] = roc_auc_score(
        y_test, baseline_scores
    )

    baseline["average_precision"] = (
        average_precision_score(
            y_test, baseline_scores
        )
    )

    results.append(baseline)

    predictions_df["baseline"] = baseline_pred

    comparison = pd.DataFrame(results)

    comparison.to_csv(
        REPORT_DIR / "test_comparison.csv",
        index=False
    )

    predictions_df.to_csv(
        REPORT_DIR / "test_predictions.csv",
        index=False
    )

    columns = [
        "model",
        "accuracy",
        "precision",
        "recall",
        "f1_score",
        "roc_auc",
        "average_precision",
        "TN",
        "FP",
        "FN",
        "TP"
    ]

    print("\n===== COMPARAISON FINALE =====")

    print(
        comparison[columns]
        .round(4)
        .to_string(index=False)
    )

    print("\n===== DETECTION PAR SCENARIO =====")

    print(pd.crosstab(
        predictions_df["scenarios"],
        predictions_df[SELECTED_MODEL],
        margins=True
    ))

    print("\n===== DETECTION PAR SOURCE =====")

    for source, group in predictions_df.groupby(
        "source"
    ):

        metrics = compute_metrics(
            group["label"],
            group[SELECTED_MODEL]
        )

        print(source, ":", metrics)

    print("\n===== PROTOCOLE =====")
    print("Aucun reentrainement")
    print("Aucune modification des seuils")
    print("Modele selectionne avant le test")

    print("\nEvaluation terminee")


if __name__ == "__main__":
    main()
