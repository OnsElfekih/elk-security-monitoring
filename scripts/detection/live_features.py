from collections import Counter

import pandas as pd

from ml_inference import FEATURES


EVENT_COLUMNS = [
    "event_id",
    "timestamp",
    "source",
    "source_ip",
    "username",
    "service",
    "status"
]

KEYS = [
    "source",
    "source_ip",
    "window_start"
]


def normalize_events(records, source):

    if source not in ("json", "txt"):
        raise ValueError("Source invalide")

    rows = []
    rejected = Counter()
    seen_ids = set()

    for event in records:

        if not isinstance(event, dict):
            rejected["format_invalide"] += 1
            continue

        if str(event.get("service", "")).lower() != "ssh":
            rejected["service_invalide"] += 1
            continue

        required = [
            "event_id",
            "source_ip",
            "username"
        ]

        if any(
            not isinstance(event.get(field), str)
            or not event[field].strip()
            for field in required
        ):
            rejected["champ_manquant"] += 1
            continue

        status = str(
            event.get("status", "")
        ).lower()

        if status == "failed":
            status = "failure"

        if status not in ("success", "failure"):
            rejected["status_invalide"] += 1
            continue

        try:
            raw_time = event.get("@timestamp")

            if not isinstance(raw_time, str):
                raise ValueError("Timestamp invalide")

            timestamp = pd.Timestamp(raw_time)

            if pd.isna(timestamp) or timestamp.tzinfo is None:
                raise ValueError("Timestamp invalide")

        except (ValueError, TypeError):
            rejected["timestamp_invalide"] += 1
            continue

        event_id = event["event_id"].strip()

        if event_id in seen_ids:
            rejected["doublon"] += 1
            continue

        seen_ids.add(event_id)

        rows.append({
            "event_id": event_id,
            "timestamp": timestamp,
            "source": source,
            "source_ip": event["source_ip"].strip(),
            "username": event["username"].strip(),
            "service": "ssh",
            "status": status
        })

    df = pd.DataFrame(
        rows,
        columns=EVENT_COLUMNS
    )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True
    )

    return df, dict(rejected)


def build_live_features(events):

    if events.empty:
        return pd.DataFrame(
            columns=KEYS + FEATURES
        )

    events = events.copy()

    events["window_start"] = (
        events["timestamp"].dt.floor("5min")
    )

    rows = []

    for (source, ip, window), group in events.groupby(KEYS):

        failures = group[
            group["status"] == "failure"
        ]

        successes = group[
            group["status"] == "success"
        ]

        counts = failures["username"].value_counts()

        rows.append({
            "source": source,
            "source_ip": ip,
            "window_start": window,
            "total_attempts": len(group),
            "failed_attempts": len(failures),
            "successful_attempts": len(successes),
            "failure_ratio": len(failures) / len(group),
            "unique_users": group["username"].nunique(),
            "failed_users": failures["username"].nunique(),
            "max_failures_per_user": (
                int(counts.max())
                if not counts.empty
                else 0
            )
        })

    return pd.DataFrame(
        rows,
        columns=KEYS + FEATURES
    ).sort_values(
        "window_start"
    ).reset_index(drop=True)
