
import random
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUTPUT_FILE = Path("data/simulated/txt/security_events.txt")

rng = random.Random(2027)

START_TIME = datetime(
    2026, 11, 7, 8, 0, tzinfo=timezone.utc
)

USERS = [f"user{i:03d}" for i in range(1, 51)]
NORMAL_IPS = [f"192.0.2.{i}" for i in range(101, 151)]
ATTACK_IPS = [f"198.51.100.{i}" for i in range(101, 111)]

events = []


def add_event(timestamp, ip, username, status, scenario):
    events.append({
        "timestamp": timestamp,
        "source_ip": ip,
        "username": username,
        "status": status,
        "scenario": scenario
    })


# 1. Connexions normales
for _ in range(700):
    timestamp = START_TIME + timedelta(
        seconds=rng.randint(0, 86400)
    )

    add_event(
        timestamp,
        rng.choice(NORMAL_IPS),
        rng.choice(USERS),
        "success",
        "normal"
    )


# 2. Échecs isolés
for _ in range(100):
    timestamp = START_TIME + timedelta(
        seconds=rng.randint(0, 86400)
    )

    add_event(
        timestamp,
        rng.choice(NORMAL_IPS),
        rng.choice(USERS),
        "failure",
        "isolated_failure"
    )


# 3. Brute force SSH
# 10 groupes de 10 tentatives échouées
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


# 4. Password spraying
# 10 IP distinctes, 10 utilisateurs par IP
for group in range(10):
    ip = f"203.0.113.{group + 101}"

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


# Trier les événements par date
events.sort(key=lambda event: event["timestamp"])

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT_FILE.open("w", encoding="utf-8") as file:
    for index, event in enumerate(events, start=1):
        timestamp = event["timestamp"].isoformat()

        if event["status"] == "success":
            message = "Accepted password"
        else:
            message = "Failed password"

        line = (
            f"{timestamp} ubuntu sshd[1000]: "
            f"{message} for {event['username']} "
            f"from {event['source_ip']} port 22 ssh2 "
            f"event_id=txt-auth-{index:06d} "
            f"source_dataset=simulated_auth_txt "
            f"scenario={event['scenario']}\n"
        )

        file.write(line)


print("=== GENERATION TXT TERMINEE ===")
print("Fichier :", OUTPUT_FILE)
print("Evenements :", len(events))

counts = Counter(event["scenario"] for event in events)

for scenario, count in sorted(counts.items()):
    print(f"{scenario}: {count}")
