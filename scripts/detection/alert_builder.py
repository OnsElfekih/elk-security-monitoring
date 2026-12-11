import hashlib
import json

import pandas as pd

from live_features import KEYS
from ml_inference import FEATURES


def generate_alert_id(source, source_ip, window_start):

    timestamp = pd.Timestamp(window_start).tz_convert("UTC")

    key = json.dumps(
        [source, source_ip, timestamp.isoformat()],
        separators=(",", ":")
    )

    return hashlib.sha256(
        key.encode("utf-8")
    ).hexdigest()


def build_alerts(events, detections, engine):

    if detections.empty:
        return []

    events = events.copy()

    events["window_start"] = (
        events["timestamp"].dt.floor("5min")
    )

    groups = {
        key: group
        for key, group in events.groupby(KEYS)
    }

    alerts = []

    detected = detections[
        detections["hybrid_prediction"] == 1
    ]

    for row in detected.to_dict("records"):

        source = row["source"]
        source_ip = row["source_ip"]
        window_start = row["window_start"]

        key = (source, source_ip, window_start)

        group = groups[key]

        usernames = sorted(
            group["username"].unique().tolist()
        )

        event_ids = sorted(
            group["event_id"].unique().tolist()
        )

        alert_id = generate_alert_id(
            source,
            source_ip,
            window_start
        )

        features = {
            feature: (
                float(row[feature])
                if feature == "failure_ratio"
                else int(row[feature])
            )
            for feature in FEATURES
        }

        alert = {
            "id": alert_id,
            "source": source,
            "source_ip": source_ip,

            "timestamp": window_start.to_pydatetime(),

            "window_end": (
                window_start + pd.Timedelta(minutes=5)
            ).to_pydatetime(),

            "username": ", ".join(usernames),
            "usernames": usernames,

            "rule": " + ".join(row["detected_rules"]),

            "detected_rules": list(
                row["detected_rules"]
            ),

            "detection_origin": row["detection_origin"],

            "status": "open",

            "score": float(row["ml_score"]),
            "threshold": float(engine.threshold),

            "algorithm": engine.algorithm,
            "model_version": engine.version,

            "r01": bool(row["r01"]),
            "r02": bool(row["r02"]),
            "ml_detected": bool(row["ml_prediction"]),

            "features": features,
            "event_ids": event_ids,

            "event_count": len(group)
        }

        alerts.append(alert)

    ids = [alert["id"] for alert in alerts]

    if len(ids) != len(set(ids)):
        raise ValueError("Identifiants dupliques")

    return alerts
