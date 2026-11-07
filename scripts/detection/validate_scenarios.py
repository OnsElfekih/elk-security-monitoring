
import json
import re
from collections import defaultdict, Counter
from datetime import datetime, timedelta
from pathlib import Path

JSON_PATH = Path("data/simulated/json/auth_events.jsonl")
TXT_PATH = Path("data/simulated/txt/security_events.txt")
REPORT_PATH = Path("reports/scenarios/validation_results.json")

BRUTE_FORCE_THRESHOLD = 5
BRUTE_FORCE_WINDOW = timedelta(minutes=2)

SPRAYING_THRESHOLD = 5
SPRAYING_WINDOW = timedelta(minutes=5)


def load_json_events():
    events = []

    with JSON_PATH.open(encoding="utf-8") as file:
        for line in file:
            event = json.loads(line)

            events.append({
                "event_id": event["event_id"],
                "timestamp": datetime.fromisoformat(
                    event["@timestamp"]
                ),
                "source_ip": event["source_ip"],
                "username": event["username"],
                "status": event["status"],
                "scenario": event["scenario"],
            })

    return events


def load_txt_events():
    events = []

    pattern = re.compile(
        r"^(?P<timestamp>\S+) "
        r"\S+ sshd\[\d+\]: "
        r"(?P<message>Accepted|Failed) password "
        r"for (?P<username>\S+) "
        r"from (?P<source_ip>\S+) "
        r"port \d+ ssh2 "
        r"event_id=(?P<event_id>\S+) "
        r"source_dataset=\S+ "
        r"scenario=(?P<scenario>\S+)$"
    )

    with TXT_PATH.open(encoding="utf-8") as file:
        for line in file:
            match = pattern.match(line.strip())

            if not match:
                raise ValueError(
                    f"Ligne TXT invalide : {line}"
                )

            data = match.groupdict()

            events.append({
                "event_id": data["event_id"],
                "timestamp": datetime.fromisoformat(
                    data["timestamp"]
                ),
                "source_ip": data["source_ip"],
                "username": data["username"],
                "status": (
                    "success"
                    if data["message"] == "Accepted"
                    else "failure"
                ),
                "scenario": data["scenario"],
            })

    return events


def detect_brute_force(events):
    groups = defaultdict(list)

    for event in events:
        if event["status"] == "failure":
            key = (
                event["source_ip"],
                event["username"]
            )
            groups[key].append(event)

    detected = set()

    for group in groups.values():
        group.sort(key=lambda e: e["timestamp"])

        for index, event in enumerate(group):
            window_start = (
                event["timestamp"] - BRUTE_FORCE_WINDOW
            )

            recent = [
                e for e in group[:index + 1]
                if e["timestamp"] >= window_start
            ]

            if len(recent) >= BRUTE_FORCE_THRESHOLD:
                detected.update(
                    e["event_id"] for e in recent
                )

    return detected


def detect_password_spraying(events):
    groups = defaultdict(list)

    for event in events:
        if event["status"] == "failure":
            groups[event["source_ip"]].append(event)

    detected = set()

    for group in groups.values():
        group.sort(key=lambda e: e["timestamp"])

        for index, event in enumerate(group):
            window_start = (
                event["timestamp"] - SPRAYING_WINDOW
            )

            recent = [
                e for e in group[:index + 1]
                if e["timestamp"] >= window_start
            ]

            usernames = {
                e["username"] for e in recent
            }

            if len(usernames) >= SPRAYING_THRESHOLD:
                detected.update(
                    e["event_id"] for e in recent
                )

    return detected


def evaluate_source(name, events):
    brute_force_ids = detect_brute_force(events)
    spraying_ids = detect_password_spraying(events)

    scenario_counts = Counter(
        e["scenario"] for e in events
    )

    true_brute_force = {
        e["event_id"] for e in events
        if e["scenario"] == "brute_force"
    }

    true_spraying = {
        e["event_id"] for e in events
        if e["scenario"] == "password_spraying"
    }

    def metrics(detected, expected):
        tp = len(detected & expected)
        fp = len(detected - expected)
        fn = len(expected - detected)

        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        return {
            "TP": tp,
            "FP": fp,
            "FN": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
        }

    results = {
        "source": name,
        "total_events": len(events),
        "scenarios": dict(scenario_counts),
        "brute_force": metrics(
            brute_force_ids,
            true_brute_force
        ),
        "password_spraying": metrics(
            spraying_ids,
            true_spraying
        ),
    }

    return results


def main():
    json_events = load_json_events()
    txt_events = load_txt_events()

    results = {
        "json": evaluate_source(
            "simulated_auth_json",
            json_events
        ),
        "txt": evaluate_source(
            "simulated_auth_txt",
            txt_events
        ),
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=4)

    print("=== VALIDATION DES SCENARIOS ===")

    for source, result in results.items():
        print(f"\nSOURCE : {source.upper()}")
        print("Evenements :", result["total_events"])

        for attack in ("brute_force", "password_spraying"):
            metrics = result[attack]

            print(f"\n{attack}")
            print("TP :", metrics["TP"])
            print("FP :", metrics["FP"])
            print("FN :", metrics["FN"])
            print("Precision :", metrics["precision"])
            print("Recall :", metrics["recall"])
            print("F1-score :", metrics["f1_score"])

    print("\nRapport :", REPORT_PATH)


if __name__ == "__main__":
    main()
