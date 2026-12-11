from pathlib import Path

import pandas as pd

from kan59_rules import (
    detect_brute_force,
    detect_password_spraying
)

from benchmark_models import compute_metrics


DATA_DIR = Path("data/processed/ml")
REPORT_DIR = Path("reports/ml")


def main():

    events = pd.read_csv(
        DATA_DIR / "challenge_events.csv"
    )

    dataset = pd.read_csv(
        REPORT_DIR / "challenge_predictions.csv"
    )

    events["timestamp"] = pd.to_datetime(
        events["timestamp"], utc=True,
        format="mixed"
    )

    dataset["window_start"] = pd.to_datetime(
        dataset["window_start"], utc=True,
        format="mixed"
    )

    events["window_start"] = (
        events["timestamp"].dt.floor("5min")
    )

    r01_ids = set()
    r02_ids = set()

    # Appliquer les regles par source
    for source, group in events.groupby("source"):

        records = []

        for row in group.to_dict("records"):

            timestamp = row["timestamp"].isoformat()

            records.append({
                "event_id": row["event_id"],
                "@timestamp": timestamp,
                "timestamp": timestamp,
                "source_ip": row["source_ip"],
                "username": row["username"],
                "service": "ssh",
                "status": row["status"]
            })

        brute_force = detect_brute_force(records)

        password_spraying = (
            detect_password_spraying(records)
        )

        r01_ids.update(
            (source, event_id)
            for event_id in brute_force
        )

        r02_ids.update(
            (source, event_id)
            for event_id in password_spraying
        )

        print("\nSource :", source)
        print("Evenements R01 :", len(brute_force))
        print("Evenements R02 :", len(password_spraying))

    events["r01"] = [
        int((source, event_id) in r01_ids)
        for source, event_id in zip(
            events["source"],
            events["event_id"]
        )
    ]

    events["r02"] = [
        int((source, event_id) in r02_ids)
        for source, event_id in zip(
            events["source"],
            events["event_id"]
        )
    ]

    keys = [
        "source",
        "source_ip",
        "window_start"
    ]

    rule_windows = (
        events.groupby(keys)[["r01", "r02"]]
        .max()
        .reset_index()
    )

    dataset = dataset.merge(
        rule_windows,
        on=keys,
        how="left",
        validate="one_to_one"
    )

    assert len(dataset) == 120

    assert not dataset[
        ["r01", "r02"]
    ].isna().any().any()

    # Regles metier seules
    dataset["rules_prediction"] = (
        (dataset["r01"] == 1)
        | (dataset["r02"] == 1)
    ).astype(int)

    # Approche hybride
    dataset["hybrid_prediction"] = (
        (dataset["rules_prediction"] == 1)
        | (dataset["ml_prediction"] == 1)
    ).astype(int)

    approaches = {
        "baseline": "baseline_prediction",
        "R01": "r01",
        "R02": "r02",
        "rules": "rules_prediction",
        "isolation_forest": "ml_prediction",
        "hybrid": "hybrid_prediction"
    }

    results = []

    for name, column in approaches.items():

        metrics = compute_metrics(
            dataset["label"],
            dataset[column]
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

    print("\n===== COMPARAISON DES APPROCHES =====")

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
                "r01",
                "r02",
                "rules_prediction",
                "ml_prediction",
                "hybrid_prediction"
            ]
        ].sum()
    )

    print("\n===== ATTAQUES DETECTEES PAR ML SEUL =====")

    ml_only = dataset[
        (dataset["label"] == 1)
        & (dataset["rules_prediction"] == 0)
        & (dataset["ml_prediction"] == 1)
    ]

    print("Total :", len(ml_only))

    print("\n===== ATTAQUES DETECTEES PAR REGLES SEULES =====")

    rules_only = dataset[
        (dataset["label"] == 1)
        & (dataset["rules_prediction"] == 1)
        & (dataset["ml_prediction"] == 0)
    ]

    print("Total :", len(rules_only))

    print("\n===== FAUSSES ALERTES HYBRIDES =====")

    print(dataset.loc[
        (dataset["label"] == 0)
        & (dataset["hybrid_prediction"] == 1),
        ["profile", "total_attempts",
         "failed_attempts", "r01", "r02", "ml_score"]
    ].to_string(index=False))

    comparison.to_csv(
        REPORT_DIR / "hybrid_comparison.csv",
        index=False
    )

    dataset.to_csv(
        REPORT_DIR / "hybrid_predictions.csv",
        index=False
    )

    print("\nEvaluation hybride terminee")


if __name__ == "__main__":
    main()
