import random
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from prepare_ml_dataset import FEATURES, build_features
from benchmark_models import compute_metrics, anomaly_scores


DATA_DIR = Path("data/processed/ml")
MODEL_DIR = Path("models/ml")
REPORT_DIR = Path("reports/ml")

RANDOM_STATE = 2026
rng = random.Random(RANDOM_STATE)

PROFILES = {
    "normal_low": 0,
    "isolated_failure": 0,
    "normal_high_activity": 0,
    "normal_retry_success": 0,
    "brute_force_variable": 1,
    "password_spraying_variable": 1
}


def generate_events():

    original = pd.read_csv(
        DATA_DIR / "ml_dataset.csv"
    )

    used_ips = set(original["source_ip"])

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

    rng.shuffle(available_ips)

    rows = []
    profiles = {}
    window_id = 0

    for source in ["json", "txt"]:

        for profile, label in PROFILES.items():

            for _ in range(10):

                window_id += 1
                ip = available_ips.pop()

                profiles[ip] = profile

                start = pd.Timestamp(
                    "2026-11-29T08:00:00Z"
                ) + pd.Timedelta(
                    minutes=5 * window_id
                )

                if profile == "normal_low":

                    attempts = rng.randint(1, 3)
                    statuses = ["success"] * attempts
                    scenario = "normal"

                elif profile == "isolated_failure":

                    attempts = 1
                    statuses = ["failure"]
                    scenario = "isolated_failure"

                elif profile == "normal_high_activity":

                    attempts = rng.randint(5, 12)
                    statuses = ["success"] * attempts
                    scenario = "normal"

                elif profile == "normal_retry_success":

                    failures = rng.randint(2, 6)

                    statuses = (
                        ["failure"] * failures
                        + ["success"]
                    )

                    attempts = len(statuses)
                    scenario = "normal"

                elif profile == "brute_force_variable":

                    attempts = rng.randint(3, 12)
                    statuses = ["failure"] * attempts
                    scenario = "brute_force"

                else:

                    attempts = rng.randint(3, 12)
                    statuses = ["failure"] * attempts
                    scenario = "password_spraying"

                seconds = sorted(
                    rng.sample(range(0, 300), attempts)
                )

                for i, status in enumerate(statuses):

                    if scenario == "password_spraying":
                        username = f"user_{i + 1}"

                    elif profile == "normal_high_activity":
                        username = f"user_{rng.randint(1, 5)}"

                    else:
                        username = "user_1"

                    rows.append({
                        "event_id": f"CH-{window_id}-{i}",
                        "timestamp": start + pd.Timedelta(
                            seconds=seconds[i]
                        ),
                        "source": source,
                        "source_ip": ip,
                        "username": username,
                        "service": "ssh",
                        "status": status,
                        "scenario": scenario,
                        "label": label
                    })

    events = pd.DataFrame(rows)

    assert not set(events["source_ip"]) & used_ips

    return events, profiles


def main():

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    events, profiles = generate_events()

    dataset = build_features(events)

    dataset["profile"] = dataset["source_ip"].map(
        profiles
    )

    assert len(dataset) == 120
    assert dataset["label"].sum() == 40

    assert dataset.isna().sum().sum() == 0

    assert (
        dataset["total_attempts"].sum()
        == len(events)
    )

    events.to_csv(
        DATA_DIR / "challenge_events.csv",
        index=False
    )

    dataset.to_csv(
        DATA_DIR / "challenge_dataset.csv",
        index=False
    )

    artifact = joblib.load(
        MODEL_DIR / "isolation_forest.joblib"
    )

    assert artifact["features"] == FEATURES

    model = artifact["model"]
    threshold = artifact["threshold"]

    X = dataset[FEATURES]
    y = dataset["label"].to_numpy()

    scores = anomaly_scores(model, X)

    assert np.isfinite(scores).all()

    ml_predictions = (
        scores >= threshold
    ).astype(int)

    baseline_predictions = (
        dataset["total_attempts"] >= 5
    ).astype(int)

    dataset["ml_score"] = scores
    dataset["ml_prediction"] = ml_predictions
    dataset["baseline_prediction"] = baseline_predictions

    results = []

    for name, predictions in [
        ("isolation_forest", ml_predictions),
        ("baseline", baseline_predictions)
    ]:

        metrics = compute_metrics(y, predictions)
        metrics["model"] = name

        results.append(metrics)

    comparison = pd.DataFrame(results)

    comparison.to_csv(
        REPORT_DIR / "challenge_comparison.csv",
        index=False
    )

    dataset.to_csv(
        REPORT_DIR / "challenge_predictions.csv",
        index=False
    )

    print("\n===== DATASET COMPLEMENTAIRE =====")

    print("Evenements :", len(events))
    print("Observations :", len(dataset))
    print("Normales :", sum(y == 0))
    print("Attaques :", sum(y == 1))
    print("Seuil conserve :", threshold)

    print("\n===== DISTRIBUTION DES PROFILS =====")

    print(pd.crosstab(
        dataset["profile"],
        dataset["label"]
    ))

    print("\n===== COMPARAISON =====")

    columns = [
        "model", "accuracy", "precision",
        "recall", "f1_score",
        "TN", "FP", "FN", "TP"
    ]

    print(
        comparison[columns]
        .round(4)
        .to_string(index=False)
    )

    print("\n===== PREDICTIONS ML PAR PROFIL =====")

    print(pd.crosstab(
        dataset["profile"],
        dataset["ml_prediction"]
    ))

    print("\n===== PREDICTIONS BASELINE PAR PROFIL =====")

    print(pd.crosstab(
        dataset["profile"],
        dataset["baseline_prediction"]
    ))

    print("\n===== FAUSSES ALERTES ML =====")

    print(dataset.loc[
        (dataset["label"] == 0)
        & (dataset["ml_prediction"] == 1),
        ["profile", "total_attempts",
         "failed_attempts", "ml_score"]
    ].to_string(index=False))

    print("\n===== ATTAQUES MANQUEES ML =====")

    print(dataset.loc[
        (dataset["label"] == 1)
        & (dataset["ml_prediction"] == 0),
        ["profile", "total_attempts",
         "failed_attempts", "ml_score"]
    ].to_string(index=False))

    print("\nEvaluation complementaire terminee")


if __name__ == "__main__":
    main()
