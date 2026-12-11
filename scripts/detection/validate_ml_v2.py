import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

import evaluate_ml_challenge as challenge

from prepare_ml_dataset import FEATURES, build_features

from benchmark_models import (
    compute_metrics,
    anomaly_scores
)

from validate_optimized_ml import apply_rules


DATA_DIR = Path("data/processed/ml")
REPORT_DIR = Path("reports/ml")
MODEL_DIR = Path("models/ml")

KEYS = [
    "source",
    "source_ip",
    "window_start"
]


def generate_events():

    used_ips = set()

    for path in [
        DATA_DIR / "ml_dataset.csv",
        DATA_DIR / "challenge_dataset.csv",
        DATA_DIR / "train_v2.csv",
        REPORT_DIR / "independent_predictions.csv"
    ]:

        used_ips.update(
            pd.read_csv(path)["source_ip"]
        )

    available_ips = [
        f"198.18.0.{i}"
        for i in range(1, 255)
        if f"198.18.0.{i}" not in used_ips
    ]

    batches = []
    profiles = {}

    for batch, seed in enumerate(
        [2031, 2032], start=1
    ):

        challenge.rng.seed(seed)

        events, old_profiles = (
            challenge.generate_events()
        )

        ip_mapping = {
            ip: available_ips.pop()
            for ip in sorted(
                events["source_ip"].unique()
            )
        }

        for old_ip, new_ip in ip_mapping.items():

            profiles[new_ip] = old_profiles[old_ip]

        events["source_ip"] = (
            events["source_ip"].map(ip_mapping)
        )

        events["event_id"] = (
            f"V2-TEST-{batch}-"
            + events["event_id"]
        )

        events["timestamp"] += pd.Timedelta(
            days=10 + batch
        )

        batches.append(events)

    events = pd.concat(
        batches,
        ignore_index=True
    )

    assert not set(events["source_ip"]) & used_ips
    assert events["event_id"].is_unique

    return events, profiles


def main():

    events, profiles = generate_events()

    dataset = build_features(events)

    dataset["profile"] = (
        dataset["source_ip"].map(profiles)
    )

    dataset = dataset.merge(
        apply_rules(events),
        on=KEYS,
        how="left",
        validate="one_to_one"
    )

    assert len(dataset) == 240
    assert dataset["label"].sum() == 80
    assert dataset.isna().sum().sum() == 0

    assert dataset["total_attempts"].sum() == len(events)

    with open(
        REPORT_DIR / "v2_candidate.json",
        encoding="utf-8"
    ) as file:

        candidate = json.load(file)

    assert candidate["improvement_on_calibration"]

    v2_name = candidate["candidate_model"]

    v2_artifact = joblib.load(
        MODEL_DIR / f"{v2_name}_v2.joblib"
    )

    v1_artifact = joblib.load(
        MODEL_DIR / "isolation_forest.joblib"
    )

    with open(
        REPORT_DIR / "threshold_candidate.json",
        encoding="utf-8"
    ) as file:

        v1_metadata = json.load(file)

    v1_threshold = v1_metadata["candidate_threshold"]
    v2_threshold = v2_artifact["threshold"]

    assert v2_threshold == candidate["candidate_threshold"]

    assert v1_artifact["features"] == FEATURES
    assert v2_artifact["features"] == FEATURES

    X = dataset[FEATURES]
    y = dataset["label"].to_numpy()

    scores_v1 = anomaly_scores(
        v1_artifact["model"], X
    )

    scores_v2 = anomaly_scores(
        v2_artifact["model"], X
    )

    assert np.isfinite(scores_v1).all()
    assert np.isfinite(scores_v2).all()

    dataset["ml_v1_score"] = scores_v1
    dataset["ml_v2_score"] = scores_v2

    dataset["baseline"] = (
        dataset["total_attempts"] >= 5
    ).astype(int)

    dataset["rules"] = (
        (dataset["r01"] == 1)
        | (dataset["r02"] == 1)
    ).astype(int)

    dataset["ml_v1"] = (
        scores_v1 >= v1_threshold
    ).astype(int)

    dataset["ml_v2"] = (
        scores_v2 >= v2_threshold
    ).astype(int)

    dataset["hybrid_v1"] = (
        (dataset["rules"] == 1)
        | (dataset["ml_v1"] == 1)
    ).astype(int)

    dataset["hybrid_v2"] = (
        (dataset["rules"] == 1)
        | (dataset["ml_v2"] == 1)
    ).astype(int)

    approaches = [
        "baseline",
        "rules",
        "ml_v1",
        "ml_v2",
        "hybrid_v1",
        "hybrid_v2"
    ]

    results = []

    for name in approaches:

        metrics = compute_metrics(
            y, dataset[name]
        )

        metrics["approach"] = name

        results.append(metrics)

    comparison = pd.DataFrame(results)

    columns = [
        "approach",
        "accuracy",
        "precision",
        "recall",
        "f1_score",
        "TN", "FP", "FN", "TP"
    ]

    print("===== DATASET INDEPENDANT V2 =====")
    print("Evenements :", len(events))
    print("Observations :", len(dataset))
    print("Normales :", sum(y == 0))
    print("Attaques :", sum(y == 1))
    print("Nouvelles IP :", dataset["source_ip"].nunique())

    print("\n===== MODELES =====")
    print("V1 : Isolation Forest")
    print("Seuil V1 :", v1_threshold)
    print("V2 :", v2_name)
    print("Seuil V2 :", v2_threshold)

    print("\n===== COMPARAISON FINALE =====")

    print(
        comparison[columns]
        .round(4)
        .to_string(index=False)
    )

    print("\n===== DETECTIONS PAR PROFIL =====")

    print(
        dataset.groupby("profile")[
            [
                "label",
                "rules",
                "ml_v1",
                "ml_v2",
                "hybrid_v1",
                "hybrid_v2"
            ]
        ].sum().to_string()
    )

    additional_attacks = int(
        (
            (dataset["label"] == 1)
            & (dataset["rules"] == 0)
            & (dataset["ml_v2"] == 1)
        ).sum()
    )

    additional_fp = int(
        (
            (dataset["label"] == 0)
            & (dataset["rules"] == 0)
            & (dataset["ml_v2"] == 1)
        ).sum()
    )

    print("\n===== VALEUR AJOUTEE V2 =====")

    print(
        "Attaques supplementaires :",
        additional_attacks
    )

    print(
        "Fausses alertes supplementaires :",
        additional_fp
    )

    rules_metrics = compute_metrics(
        y, dataset["rules"]
    )

    hybrid_v1_metrics = compute_metrics(
        y, dataset["hybrid_v1"]
    )

    hybrid_v2_metrics = compute_metrics(
        y, dataset["hybrid_v2"]
    )

    confirmed = bool(
        additional_attacks > 0
        and additional_fp == 0
        and hybrid_v2_metrics["f1_score"]
        > rules_metrics["f1_score"]
        and hybrid_v2_metrics["f1_score"]
        > hybrid_v1_metrics["f1_score"]
    )

    decision = {
        "candidate_model": v2_name,
        "candidate_threshold": float(v2_threshold),
        "version": "v2",
        "additional_attacks": additional_attacks,
        "additional_fp": additional_fp,
        "hybrid_f1": float(
            hybrid_v2_metrics["f1_score"]
        ),
        "independent_validation_completed": True,
        "improvement_confirmed": confirmed,
        "deployment_approved": False
    }

    events.to_csv(
        DATA_DIR / "v2_independent_events.csv",
        index=False
    )

    dataset.to_csv(
        REPORT_DIR / "v2_independent_predictions.csv",
        index=False
    )

    comparison.to_csv(
        REPORT_DIR / "v2_independent_comparison.csv",
        index=False
    )

    with open(
        REPORT_DIR / "v2_final_decision.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(decision, file, indent=4)

    print("\n===== DECISION FINALE =====")

    if confirmed:
        print("Amelioration V2 confirmee")
        print("Candidat valide pour le prototype")
    else:
        print("Amelioration V2 non confirmee")

    print("Aucun reentrainement")
    print("Aucune modification des seuils")
    print("Aucun deploiement effectue")


if __name__ == "__main__":
    main()
