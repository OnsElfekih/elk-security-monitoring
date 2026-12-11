import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import ParameterGrid

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix
)

from prepare_ml_dataset import FEATURES


DATA_DIR = Path("data/processed/ml")
REPORT_DIR = Path("reports/ml")
MODEL_DIR = Path("models/ml")

RANDOM_STATE = 42


def compute_metrics(y_true, y_pred):

    tn, fp, fn, tp = confusion_matrix(
        y_true, y_pred, labels=[0, 1]
    ).ravel()

    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(
            y_true, y_pred, zero_division=0
        ),
        "recall": recall_score(
            y_true, y_pred, zero_division=0
        ),
        "f1_score": f1_score(
            y_true, y_pred, zero_division=0
        ),
        "TN": int(tn),
        "FP": int(fp),
        "FN": int(fn),
        "TP": int(tp)
    }


def find_best_threshold(y_true, scores):

    thresholds = np.unique(scores)

    thresholds = np.append(
        thresholds,
        np.nextafter(scores.max(), np.inf)
    )

    best = None

    for threshold in thresholds:

        predictions = (
            scores >= threshold
        ).astype(int)

        metrics = compute_metrics(
            y_true, predictions
        )

        result = {
            "threshold": float(threshold),
            **metrics
        }

        ranking = (
            result["f1_score"],
            result["recall"],
            result["precision"]
        )

        if best is None or ranking > best[0]:
            best = (ranking, result)

    return best[1]


def build_model(name, params):

    if name == "isolation_forest":

        return IsolationForest(
            **params,
            contamination="auto",
            random_state=RANDOM_STATE,
            n_jobs=1
        )

    if name == "lof":

        return Pipeline([
            ("scaler", StandardScaler()),
            ("model", LocalOutlierFactor(
                **params,
                novelty=True,
                contamination="auto",
                n_jobs=1
            ))
        ])

    if name == "one_class_svm":

        return Pipeline([
            ("scaler", StandardScaler()),
            ("model", OneClassSVM(
                **params,
                kernel="rbf"
            ))
        ])

    raise ValueError("Modele inconnu")


def anomaly_scores(model, X):

    # Score eleve = comportement plus anormal
    return -model.score_samples(X)


def main():

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    train = pd.read_csv(DATA_DIR / "train.csv")
    validation = pd.read_csv(DATA_DIR / "validation.csv")

    X_train = train[FEATURES]
    X_val = validation[FEATURES]
    y_val = validation["label"].to_numpy()

    print("Train :", X_train.shape)
    print("Validation :", X_val.shape)
    print("Test : non utilise")

    grids = {
        "isolation_forest": {
            "n_estimators": [100, 200],
            "max_samples": [128, "auto"]
        },
        "lof": {
            "n_neighbors": [10, 20, 35, 50]
        },
        "one_class_svm": {
            "nu": [0.01, 0.03, 0.05],
            "gamma": ["scale", 0.1, 1.0]
        }
    }

    all_results = []
    best_results = []

    for name, grid in grids.items():

        print("\n===== MODELE :", name, "=====")

        best_result = None
        best_model = None
        best_rank = None

        for params in ParameterGrid(grid):

            model = build_model(name, params)

            start = time.perf_counter()

            # Aucun label fourni au modele
            model.fit(X_train)

            training_time = time.perf_counter() - start

            prediction_times = []

            for _ in range(5):

                start = time.perf_counter()
                scores = anomaly_scores(model, X_val)

                prediction_times.append(
                    time.perf_counter() - start
                )

            assert np.isfinite(scores).all()

            prediction_time = float(
                np.median(prediction_times)
            )

            metrics = find_best_threshold(
                y_val, scores
            )

            result = {
                "model": name,
                "parameters": json.dumps(params),
                **metrics,
                "roc_auc": roc_auc_score(
                    y_val, scores
                ),
                "average_precision": average_precision_score(
                    y_val, scores
                ),
                "training_time_s": training_time,
                "prediction_time_s": prediction_time
            }

            all_results.append(result)

            ranking = (
                result["f1_score"],
                result["recall"],
                result["precision"],
                result["average_precision"]
            )

            if best_rank is None or ranking > best_rank:

                best_rank = ranking
                best_result = result
                best_model = model

            print(
                params,
                "| F1:", round(result["f1_score"], 4),
                "| Recall:", round(result["recall"], 4),
                "| FP:", result["FP"]
            )

        best_results.append(best_result)

        joblib.dump({
            "model_name": name,
            "model": best_model,
            "threshold": best_result["threshold"],
            "features": FEATURES,
            "parameters": json.loads(
                best_result["parameters"]
            ),
            "validation_metrics": best_result
        }, MODEL_DIR / f"{name}.joblib")

    results = pd.DataFrame(all_results)
    best = pd.DataFrame(best_results)

    best = best.sort_values(
        [
            "f1_score",
            "recall",
            "precision",
            "average_precision"
        ],
        ascending=False,
        kind="stable"
    )

    results.to_csv(
        REPORT_DIR / "all_configurations.csv",
        index=False
    )

    best.to_csv(
        REPORT_DIR / "validation_comparison.csv",
        index=False
    )

    # Reference simple, independante du ML
    baseline_scores = validation[
        "total_attempts"
    ].to_numpy()

    baseline_pred = (
        baseline_scores >= 5
    ).astype(int)

    baseline = compute_metrics(
        y_val, baseline_pred
    )

    baseline["roc_auc"] = roc_auc_score(
        y_val, baseline_scores
    )

    baseline["average_precision"] = average_precision_score(
        y_val, baseline_scores
    )

    pd.DataFrame([baseline]).to_csv(
        REPORT_DIR / "baseline_validation.csv",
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
        "FP",
        "FN",
        "training_time_s",
        "prediction_time_s"
    ]

    print("\n===== COMPARAISON VALIDATION =====")

    print(
        best[columns]
        .round(4)
        .to_string(index=False)
    )

    print("\n===== MEILLEURS PARAMETRES =====")

    print(
        best[["model", "parameters", "threshold"]]
        .to_string(index=False)
    )

    print("\n===== BASELINE =====")
    print("Regle simple : total_attempts >= 5")
    print(json.dumps(baseline, indent=2))

    print("\nConfigurations testees :", len(results))
    print("Modeles sauvegardes :", len(best))
    print("Test final : non utilise")


if __name__ == "__main__":
    main()
