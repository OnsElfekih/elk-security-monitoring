import json
import re
from pathlib import Path
from collections import Counter

import pandas as pd
from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan


ES_URL = "http://localhost:19200"

OUTPUT_DIR = Path("data/processed/ml")

INDICES = {
    "security-auth-json": "json",
    "security-auth-txt": "txt"
}

LABELS = {
    "normal": 0,
    "isolated_failure": 0,
    "brute_force": 1,
    "password_spraying": 1
}

FEATURES = [
    "total_attempts",
    "failed_attempts",
    "successful_attempts",
    "failure_ratio",
    "unique_users",
    "failed_users",
    "max_failures_per_user"
]


def extract_scenario(event):

    scenario = event.get("scenario")

    if scenario:
        return scenario

    original = event.get("event", {}).get(
        "original", ""
    )

    if not isinstance(original, str):
        return None

    try:
        raw = json.loads(original)

        if isinstance(raw, dict):
            return raw.get("scenario")

    except ValueError:
        match = re.search(
            r"\bscenario=(\S+)", original
        )

        if match:
            return match.group(1)

    return None


def extract_events():

    es = Elasticsearch(ES_URL)

    if not es.ping():
        raise ConnectionError(
            "Elasticsearch indisponible"
        )

    rows = []
    rejected = Counter()

    for index, source in INDICES.items():

        print("Extraction :", index)

        for hit in scan(
            es,
            index=index,
            query={"query": {"match_all": {}}},
            size=1000
        ):

            event = hit["_source"]
            scenario = extract_scenario(event)

            if scenario not in LABELS:
                rejected["scenario_non_confirme"] += 1
                continue

            if str(event.get("service", "")).lower() != "ssh":
                rejected["service_invalide"] += 1
                continue

            required = [
                "event_id",
                "@timestamp",
                "source_ip",
                "username",
                "status"
            ]

            if any(not event.get(f) for f in required):
                rejected["champ_manquant"] += 1
                continue

            status = str(event["status"]).lower()

            if status == "failed":
                status = "failure"

            if status not in ("success", "failure"):
                rejected["status_invalide"] += 1
                continue

            rows.append({
                "event_id": event["event_id"],
                "timestamp": event["@timestamp"],
                "source": source,
                "source_ip": event["source_ip"],
                "username": event["username"],
                "status": status,
                "scenario": scenario,
                "label": LABELS[scenario]
            })

    df = pd.DataFrame(rows)

    if df.empty:
        raise ValueError("Aucun evenement exploitable")

    before = len(df)

    df = df.drop_duplicates(
        subset=["source", "event_id"]
    ).copy()

    print("Doublons supprimes :", before - len(df))

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True,
        errors="coerce",
        format="mixed"
    )

    invalid_dates = df["timestamp"].isna().sum()

    df = df.dropna(subset=["timestamp"]).copy()

    print("Dates invalides :", invalid_dates)
    print("Rejets :", dict(rejected))

    return df.sort_values("timestamp")


def build_features(events):

    events = events.copy()

    events["window_start"] = (
        events["timestamp"].dt.floor("5min")
    )

    rows = []

    groups = events.groupby([
        "source",
        "source_ip",
        "window_start"
    ])

    for (source, ip, window), group in groups:

        failures = group[
            group["status"] == "failure"
        ]

        successes = group[
            group["status"] == "success"
        ]

        total = len(group)
        failed = len(failures)

        failures_per_user = (
            failures["username"].value_counts()
        )

        max_failures = (
            int(failures_per_user.max())
            if not failures_per_user.empty
            else 0
        )

        rows.append({
            "source": source,
            "source_ip": ip,
            "window_start": window,
            "total_attempts": total,
            "failed_attempts": failed,
            "successful_attempts": len(successes),
            "failure_ratio": failed / total,
            "unique_users": group["username"].nunique(),
            "failed_users": failures["username"].nunique(),
            "max_failures_per_user": max_failures,
            "scenarios": "|".join(
                sorted(group["scenario"].unique())
            ),
            "label": int(group["label"].max())
        })

    return pd.DataFrame(rows).sort_values(
        "window_start"
    )


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    events = extract_events()

    dataset = build_features(events)

    events.to_csv(
        OUTPUT_DIR / "auth_events_clean.csv",
        index=False
    )

    dataset.to_csv(
        OUTPUT_DIR / "ml_dataset.csv",
        index=False
    )

    print("\n===== EVENEMENTS NETTOYES =====")
    print("Total :", len(events))

    print("\nDistribution des scenarios :")
    print(events["scenario"].value_counts())

    print("\n===== DATASET ML =====")
    print("Dimensions :", dataset.shape)
    print("Features :", len(FEATURES))

    print("\nDistribution des classes :")
    print(dataset["label"].value_counts())

    print("\nDistribution source / classe :")
    print(pd.crosstab(
        dataset["source"],
        dataset["label"]
    ))

    print("\nIP distinctes par classe :")
    print(
        dataset.groupby(["source", "label"])[
            "source_ip"
        ].nunique()
    )

    print("\nPeriodes par classe :")
    print(
        dataset.groupby("label")["window_start"]
        .agg(["min", "max"])
    )

    print("\nValeurs manquantes :")
    print(dataset.isna().sum())

    print("\nApercu des features :")
    print(dataset[FEATURES + ["label"]].head())

    print("\nFichiers generes :")
    print(OUTPUT_DIR / "auth_events_clean.csv")
    print(OUTPUT_DIR / "ml_dataset.csv")


if __name__ == "__main__":
    main()
