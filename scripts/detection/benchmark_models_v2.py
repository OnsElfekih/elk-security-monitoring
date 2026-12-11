import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

import evaluate_ml_challenge as challenge

from prepare_ml_dataset import FEATURES, build_features

from benchmark_models import (
    build_model,
    anomaly_scores,
    compute_metrics
)


DATA_DIR = Path("data/processed/ml")
REPORT_DIR = Path("reports/ml")
MODEL_DIR = Path("models/ml")


def prepare_training_data():

    train = pd.read_csv(DATA_DIR / "train.csv")

    normal_train = train[
        train["label"] == 0
    ].copy()

    used_ips = set()

    for path in [
        DATA_DIR / "ml_dataset.csv",
        DATA_DIR / "challenge_dataset.csv",
        REPORT_DIR / "independent_predictions.csv"
    ]:

        used_ips.update(
            pd.read_csv(path)["source_ip"]
        )

    available_ips = [
        f"{prefix}.{i}"
        for prefix in [
            "192.0.2",
            "198.51.100",
            "203.0.113"
        ]
        for i in range(1, 255)
        if f"{prefix}.{i}" not in used_ips
    ]

    challenge.rng.seed(2030)

    events, _ = challenge.generate_events()

    events = events[
        events["label"] == 0
    ].copy()

    ip_mapping = {
        ip: available_ips.pop()
        for ip in sorted(
            events["source_ip"].unique()
        )
    }

    events["source_ip"] = (
        events["source_ip"].map(ip_mapping)
    )

    events["timestamp"] += pd.Timedelta(days=7)

    events["event_id"] = (
        "V2-" + events["event_id"]
    )

    new_normal = build_features(events)

    assert not set(new_normal["source_ip"]) & used_ips

    enriched_train = pd.concat(
        [normal_train, new_normal],
        ignore_index=True
    )

    assert len(new_normal) == 80
    assert len(enriched_train) == 1005
    assert set(enriched_train["label"]) == {0}

    enriched_train.to_csv(
        DATA_DIR / "train_v2.csv",
        index=False
    )

    print("Train normal initial :", len(normal_train))
    print("Nouvelles observations :", len(new_normal))
    print("Train V2 :", len(enriched_train))

    return enriched_train


def main():

    train = prepare_training_data()

    calibration = pd.read_csv(
        REPORT_DIR / "hybrid_predictions.csv"
    )

    X_train = train[FEATURES]
    X_cal = calibration[FEATURES]

    y = calibration["label"].to_numpy()

    rules = calibration[
        "rules_prediction"
    ].to_numpy()

    assert not (
        set(train["source_ip"])
        & set(calibration["source_ip"])
    )

    rules_metrics = compute_metrics(y, rules)

    max_fp = rules_metrics["FP"]

    with open(
        REPORT_DIR / "threshold_candidate.json",
        encoding="utf-8"
    ) as file:

        v1_metadata = json.load(file)

    v1_f1 = v1_metadata["hybrid_f1"]

    results = []
    artifacts = {}

    for name in [
        "isolation_forest",
        "lof",
        "one_class_svm"
    ]:

        old_artifact = joblib.load(
            MODEL_DIR / f"{name}.joblib"
        )

        params = old_artifact["parameters"]

        model = build_model(name, params)

        model.fit(X_train)

        scores = anomaly_scores(
            model, X_cal
        )

        assert np.isfinite(scores).all()

        thresholds = np.append(
            np.unique(scores),
            np.nextafter(scores.max(), np.inf)
        )

        candidates = []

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

            if hybrid_metrics["FP"] > max_fp:
                continue

            additional_attacks = int(
                (
                    (y == 1)
                    & (rules == 0)
                    & (ml_pred == 1)
                ).sum()
            )

            candidates.append({
                "model": name,
                "threshold": float(threshold),
                "ml_precision": ml_metrics["precision"],
                "ml_recall": ml_metrics["recall"],
                "ml_f1": ml_metrics["f1_score"],
                "ml_FP": ml_metrics["FP"],
                "hybrid_precision": hybrid_metrics["precision"],
                "hybrid_recall": hybrid_metrics["recall"],
                "hybrid_f1": hybrid_metrics["f1_score"],
                "hybrid_FP": hybrid_metrics["FP"],
                "hybrid_FN": hybrid_metrics["FN"],
                "hybrid_TP": hybrid_metrics["TP"],
                "additional_attacks": additional_attacks
            })

        best = max(
            candidates,
            key=lambda row: (
                row["hybrid_f1"],
                row["hybrid_recall"],
                row["ml_f1"],
                row["threshold"]
            )
        )

        results.append(best)

        artifacts[name] = {
            "model_name": name,
            "model": model,
            "threshold": best["threshold"],
            "features": FEATURES,
            "parameters": params,
            "version": "v2",
            "training_strategy": "normal_only",
            "calibration_metrics": best
        }

        joblib.dump(
            artifacts[name],
            MODEL_DIR / f"{name}_v2.joblib"
        )

    comparison = pd.DataFrame(results)

    comparison = comparison.sort_values(
        ["hybrid_f1", "hybrid_recall", "ml_f1"],
        ascending=False
    )

    comparison.to_csv(
        REPORT_DIR / "v2_comparison.csv",
        index=False
    )

    print("\n===== REFERENCE V1 OPTIMISEE =====")
    print("F1 hybride :", round(v1_f1, 4))

    print("\n===== COMPARAISON V2 =====")

    print(
        comparison.round(4)
        .to_string(index=False)
    )

    best = comparison.iloc[0]

    improved = bool(
        best["hybrid_f1"] > v1_f1
        and best["additional_attacks"] > 0
        and best["hybrid_FP"] <= max_fp
    )

    decision = {
        "candidate_model": best["model"],
        "candidate_threshold": float(
            best["threshold"]
        ),
        "hybrid_f1": float(best["hybrid_f1"]),
        "additional_attacks": int(
            best["additional_attacks"]
        ),
        "improvement_on_calibration": improved,
        "independent_validation": False,
        "deployment_approved": False
    }

    with open(
        REPORT_DIR / "v2_candidate.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(decision, file, indent=4)

    print("\n===== DECISION =====")

    if improved:

        print("Candidat V2 retenu pour validation")
        print("Modele :", best["model"])

    else:

        print("Aucune amelioration suffisante")
        print("Ne pas deployer V2")

    print("Modeles V1 conserves")
    print("Aucun changement dans Flask ou Docker")


if __name__ == "__main__":
    main()
