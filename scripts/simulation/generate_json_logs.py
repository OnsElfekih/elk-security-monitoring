
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUTPUT_FILE = Path("data/simulated/json/auth_events.jsonl")
SEED = 42

random.seed(SEED)

START_TIME = datetime(
    2026, 11, 7, 8, 0, tzinfo=timezone.utc
)

USERS = [f"user{i:03d}" for i in range(1, 51)]
NORMAL_IPS = [f"192.0.2.{i}" for i in range(1, 51)]
ATTACK_IPS = [f"198.51.100.{i}" for i in range(1, 11)]

events = []


def create_event(timestamp, ip, username, status, scenario):
    return {
        "event_id": f"json-auth-{len(events) + 1:06d}",
        "@timestamp": timestamp.isoformat(),
        "event_type": "authentication",
        "event_category": "login",
        "source_dataset": "simulated_auth_json",
        "source_ip": ip,
        "username": username,
        "action": "login",
        "status": status,
        "scenario": scenario,
        "service": "ssh",
        "is_duplicate": False
    }


def add_event(timestamp, ip, username, status, scenario):
    events.append(
        create_event(timestamp, ip, username, status, scenario)
    )


# 1. Connexions normales
for i in range(700):
    timestamp = START_TIME + timedelta(
        seconds=random.randint(0, 86400)
    )
    add_event(
        timestamp,
        random.choice(NORMAL_IPS),
        random.choice(USERS),
        "success",
        "normal"
    )


# 2. Échecs isolés
for i in range(100):
    timestamp = START_TIME + timedelta(
        seconds=random.randint(0, 86400)
    )
    add_event(
        timestamp,
        random.choice(NORMAL_IPS),
        random.choice(USERS),
        "failure",
        "isolated_failure"
    )


# 3. Brute force : 10 groupes de 10 échecs
for group in range(10):
    ip = ATTACK_IPS[group]
    username = USERS[group]

    base_time = START_TIME + timedelta(
        hours=group + 1
    )

    for attempt in range(10):
        add_event(
            base_time + timedelta(seconds=attempt * 10),
            ip,
            username,
            "failure",
            "brute_force"
        )


# 4. Password spraying : 10 groupes de 10 utilisateurs
for group in range(10):
    ip = f"203.0.113.{group + 1}"

    base_time = START_TIME + timedelta(
        hours=group + 1
    )

    for attempt in range(10):
        add_event(
            base_time + timedelta(seconds=attempt * 20),
            ip,
            USERS[attempt],
            "failure",
            "password_spraying"
        )


# Tri chronologique
events.sort(key=lambda event: event["@timestamp"])

# Réattribuer les identifiants après le tri
for index, event in enumerate(events, start=1):
    event["event_id"] = f"json-auth-{index:06d}"

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT_FILE.open("w", encoding="utf-8") as file:
    for event in events:
        file.write(json.dumps(event, ensure_ascii=False) + "\n")

print("=== GENERATION JSON TERMINEE ===")
print("Fichier :", OUTPUT_FILE)
print("Evenements :", len(events))
print("Scenarios :")
for scenario in sorted(set(e["scenario"] for e in events)):
    count = sum(e["scenario"] == scenario for e in events)
    print(f"  {scenario}: {count}")
