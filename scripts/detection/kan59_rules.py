"""Règles de détection KAN-59, sans écriture Elasticsearch."""

from collections import defaultdict, deque
from datetime import datetime, timezone

BRUTE_FORCE_THRESHOLD = 5
BRUTE_FORCE_WINDOW_SECONDS = 120


def prepare_failure_events(events):
    """Normaliser les échecs SSH et supprimer les doublons."""
    prepared = []
    seen_ids = set()

    for event in events:
        if not isinstance(event, dict):
            continue

        if str(event.get("service", "")).lower() != "ssh":
            continue

        if str(event.get("status", "")).lower() not in ("failure", "failed"):
            continue

        required = ("event_id", "source_ip", "username")

        if any(
            not isinstance(event.get(k), str) or not event[k].strip()
            for k in required
        ):
            continue

        raw_time = event.get("@timestamp")

        try:
            timestamp = (
                datetime.fromisoformat(
                    raw_time.replace("Z", "+00:00")
                )
                if isinstance(raw_time, str)
                else raw_time
            )
        except ValueError:
            continue

        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            continue

        event_id = event["event_id"].strip()

        if event_id in seen_ids:
            continue

        seen_ids.add(event_id)

        prepared.append({
            "event_id": event_id,
            "source_ip": event["source_ip"].strip(),
            "username": event["username"].strip(),
            "timestamp": timestamp.astimezone(timezone.utc),
        })

    return prepared


def detect_brute_force(events):
    """R01 : cinq échecs, même IP et compte, en 120 secondes."""
    groups = defaultdict(list)

    for event in prepare_failure_events(events):
        key = (event["source_ip"], event["username"])
        groups[key].append(event)

    detected = set()

    for group in groups.values():
        group.sort(key=lambda e: e["timestamp"])
        window = deque()

        for event in group:
            window.append(event)

            while (
                event["timestamp"] - window[0]["timestamp"]
            ).total_seconds() > BRUTE_FORCE_WINDOW_SECONDS:
                window.popleft()

            if len(window) >= BRUTE_FORCE_THRESHOLD:
                detected.update(
                    item["event_id"] for item in window
                )

    return detected


SPRAYING_THRESHOLD = 5
SPRAYING_WINDOW_SECONDS = 300


def detect_password_spraying(events):
    """R02 : cinq comptes distincts ciblés en 300 secondes."""
    groups = defaultdict(list)

    for event in prepare_failure_events(events):
        groups[event["source_ip"]].append(event)

    detected = set()

    for group in groups.values():
        group.sort(key=lambda e: e["timestamp"])

        window = deque()
        username_counts = defaultdict(int)

        for event in group:
            window.append(event)
            username_counts[event["username"]] += 1

            while (
                event["timestamp"] - window[0]["timestamp"]
            ).total_seconds() > SPRAYING_WINDOW_SECONDS:

                oldest = window.popleft()
                user = oldest["username"]

                username_counts[user] -= 1

                if username_counts[user] == 0:
                    del username_counts[user]

            if len(username_counts) >= SPRAYING_THRESHOLD:
                detected.update(
                    item["event_id"] for item in window
                )

    return detected
