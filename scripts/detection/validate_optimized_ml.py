import json
import random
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

from kan59_rules import (
    detect_brute_force,
    detect_password_spraying
)


DATA_DIR = Path("data/processed/ml")
REPORT_DIR = Path("reports/ml")
MODEL_DIR = Path("models/ml")

KEYS = [
    "source",
    "source_ip",
    "window_start"
]


def generate_independent_events():

    original = pd.read_csv(
        DATA_DIR / "ml_dataset.csv"
    )

    calibration = pd.read_csv(
        DATA_DIR / "challenge_dataset.csv"
    )

    used_ips = (
        set(original["source_ip"])
        | set(calibration["source_ip"])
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

    random.Random(2029).shuffle(available_ips)

    batches = []
    profiles = {}

    for batch, seed in enumerate(
        [2027, 2028], start=1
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
            f"IND-{batch}-" + events["event_id"]
        )

        events["timestamp"] += pd.Timedelta(
            days=batch
        )

        batches.append(events)

    events = pd.concat(
        batches,
        ignore_index=True
    )

    assert not set(events["source_ip"]) & used_ips
    assert events["event_id"].is_unique

    return events, profiles


def apply_rules(events):

    events = events.copy()

    events["window_start"] = (
        events["timestamp"].dt.floor("5min")
    )

    r01_ids = set()
    r02_ids = set()

    for source, group in events.groupby("source"):

        records = []

        for row in group.to_dict("records"):

            records.append({
                "event_id": row["event_id"],
                "@timestamp": row["timestamp"].isoformat(),
                "timestamp": row["timestamp"].isoformat(),
                "source_ip": row["source_ip"],
                "username": row["username"],
                "service": "ssh",
                "status": row["status"]
            })

        r01_ids.update(
            detect_brute_force(records)
        )

        r02_ids.update(
            detect_password_spraying(records)
        )

    events["r01"] = (
        events["event_id"].isin(r01_ids)
    ).astype(int)

    events["r02"] = (
        events["event_id"].isin(r02_ids)
    ).astype(int)

    return (
        events.groupby(KEYS)[["r01", "r02"]]
        .max()
        .reset_index()
    )


def main():

    events, profiles = generate_independent_events()

    dataset = build_features(events)

    dataset["profile"] = dataset["source_ip"].map(
        profiles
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

    assert (
        dataset["total_attempts"].sum()
        == len(events)
    )

    artifact = joblib.load(
        MODEL_DIR / "isolation_forest.joblib"
    )

    with open(
        REPORT_DIR / "threshold_candidate.json",
        encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    old_threshold = artifact["threshold"]
    new_threshold = metadata["candidate_threshold"]

    assert old_threshold == metadata["original_threshold"]
    assert artifact["features"] == FEATURES

    scores = anomaly_scores(
        artifact["model"],
        dataset[FEATURES]
    )

    assert np.isfinite(scores).all()

    dataset["ml_score"] = scores

    dataset["baseline"] = (
        dataset["total_attempts"] >= 5
    ).astype(int)

    dataset["rules"] = (
        (dataset["r01"] == 1)
        | (dataset["r02"] == 1)
    ).astype(int)

    dataset["ml_original"] = (
        scores >= old_threshold
    ).astype(int)

    dataset["ml_optimized"] = (
        scores >= new_threshold
    ).astype(int)

    dataset["hybrid_original"] = (
        (dataset["rules"] == 1)
        | (dataset["ml_original"] == 1)
    ).astype(int)

    dataset["hybrid_optimized"] = (
        (dataset["rules"] == 1)
        | (dataset["ml_optimized"] == 1)
    ).astype(int)

    approaches = [
        "baseline",
        "rules",
        "ml_original",
        "ml_optimized",
        "hybrid_original",
        "hybrid_optimized"
    ]

    results = []

    for approach in approaches:

        metrics = compute_metrics(
            dataset["label"],
            dataset[approach]
        )

        metrics["approach"] = approach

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

    print("===== DATASET INDEPENDANT =====")
    print("Evenements :", len(events))
    print("Observations :", len(dataset))
    print("Normales :", sum(dataset["label"] == 0))
    print("Attaques :", sum(dataset["label"] == 1))
    print("Nouvelles IP :", dataset["source_ip"].nunique())

    print("\n===== SEUILS =====")
    print("Original :", old_threshold)
    print("Optimise :", new_threshold)

    print("\n===== COMPARAISON INDEPENDANTE =====")

    print(
        comparison[columns]
        .round(4)
        .to_string(index=False)
    )

    print("\n===== DETECTIONS PAR PROFIL =====")

    print(
        dataset.groupby("profile")[
            ["label", "rules", "ml_original",
             "ml_optimized", "hybrid_optimized"]
        ].sum().to_string()
    )

    additional_attacks = dataset[
        (dataset["label"] == 1)
        & (dataset["rules"] == 0)
        & (dataset["ml_optimized"] == 1)
    ]

    additional_fp = dataset[
        (dataset["label"] == 0)
        & (dataset["rules"] == 0)
        & (dataset["ml_optimized"] == 1)
    ]

    print("\n===== VALEUR AJOUTEE DU ML =====")
    print("Attaques supplementaires :", len(additional_attacks))
    print("Fausses alertes supplementaires :", len(additional_fp))

    rules_metrics = compute_metrics(
        dataset["label"], dataset["rules"]
    )

    hybrid_metrics = compute_metrics(
        dataset["label"], dataset["hybrid_optimized"]
    )

    improvement_confirmed = (
        len(additional_attacks) > 0
        and len(additional_fp) == 0
        and hybrid_metrics["f1_score"]
        > rules_metrics["f1_score"]
    )

    print("\n===== DECISION EXPERIMENTALE =====")

    if improvement_confirmed:
        print("Amelioration confirmee sur ce dataset")
    else:
        print("Amelioration non confirmee")

    events.to_csv(
        DATA_DIR / "independent_events.csv",
        index=False
    )

    dataset.to_csv(
        REPORT_DIR / "independent_predictions.csv",
        index=False
    )

    comparison.to_csv(
        REPORT_DIR / "independent_comparison.csv",
        index=False
    )

    print("\nValidation independante terminee")
    print("Aucun reentrainement")
    print("Aucune modification des seuils")


if __name__ == "__main__":
    main()
