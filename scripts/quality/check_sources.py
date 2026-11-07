
import csv
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

CSV_PATH = Path("data/processed/network/ssh_bruteforce_final.csv")
JSON_PATH = Path("data/simulated/json/auth_events.jsonl")
TXT_PATH = Path("data/simulated/txt/security_events.txt")
REPORT_PATH = Path("reports/quality/source_quality_report.json")

EXPECTED = {"csv": 500804, "json": 1000, "txt": 1000}

REQUIRED_CSV = {
    "event_id", "event_type", "event_category",
    "source_dataset", "is_duplicate", "attack_label"
}
REQUIRED_JSON = {
    "event_id", "@timestamp", "event_type",
    "event_category", "source_dataset", "source_ip",
    "username", "action", "status", "scenario",
    "service", "is_duplicate"
}

TXT_PATTERN = re.compile(
    r"^(?P<timestamp>\S+)\s+"
    r"(?P<host>\S+)\s+sshd\[\d+\]:\s+"
    r"(?P<message>.*?)\s+"
    r"event_id=(?P<event_id>\S+)\s+"
    r"source_dataset=(?P<source_dataset>\S+)\s+"
    r"scenario=(?P<scenario>\S+)$"
)


def is_missing(value):
    return value is None or str(value).strip() == ""


def parse_timestamp(value):
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except (ValueError, AttributeError):
        return False


def summarize(name, count, expected, ids, missing,
              invalid, scenarios, extra=None):
    duplicates = count - len(set(ids))
    result = {
        "source": name,
        "total_records": count,
        "expected_records": expected,
        "count_valid": count == expected,
        "duplicate_event_ids": duplicates,
        "missing_values": dict(missing),
        "invalid_values": dict(invalid),
        "scenario_distribution": dict(scenarios),
        "checks_passed": (
            count == expected
            and duplicates == 0
            and sum(missing.values()) == 0
            and sum(invalid.values()) == 0
        )
    }
    if extra:
        result.update(extra)
    return result


def check_csv():
    ids = []
    missing = Counter()
    invalid = Counter()
    labels = Counter()
    count = 0

    with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        absent = REQUIRED_CSV - set(columns)

        if absent:
            raise ValueError(f"Colonnes CSV absentes : {absent}")

        for row in reader:
            count += 1
            ids.append(row["event_id"])
            labels[row["attack_label"]] += 1

            for field in REQUIRED_CSV:
                if is_missing(row.get(field)):
                    missing[field] += 1

            if row["is_duplicate"] not in ("0", "1", "False", "True"):
                invalid["is_duplicate"] += 1

    return summarize(
        "csv_network", count, EXPECTED["csv"],
        ids, missing, invalid, labels,
        {"columns": columns, "column_count": len(columns)}
    )


def check_json():
    ids = []
    missing = Counter()
    invalid = Counter()
    scenarios = Counter()
    count = 0

    with JSON_PATH.open(encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            if not line.strip():
                invalid["empty_lines"] += 1
                continue

            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                invalid["json_syntax"] += 1
                continue

            if not isinstance(row, dict):
                invalid["json_structure"] += 1
                continue

            count += 1
            ids.append(row.get("event_id"))
            scenarios[row.get("scenario", "missing")] += 1

            for field in REQUIRED_JSON:
                if is_missing(row.get(field)):
                    missing[field] += 1

            if not parse_timestamp(row.get("@timestamp")):
                invalid["timestamp"] += 1

            if row.get("status") not in ("success", "failure"):
                invalid["status"] += 1

    return summarize(
        "json_auth", count, EXPECTED["json"],
        ids, missing, invalid, scenarios
    )


def check_txt():
    ids = []
    missing = Counter()
    invalid = Counter()
    scenarios = Counter()
    count = 0

    with TXT_PATH.open(encoding="utf-8") as f:
        for line in f:
            count += 1
            match = TXT_PATTERN.match(line.strip())

            if not match:
                invalid["txt_format"] += 1
                continue

            row = match.groupdict()
            ids.append(row["event_id"])
            scenarios[row["scenario"]] += 1

            for field in ("timestamp", "event_id",
                          "source_dataset", "scenario"):
                if is_missing(row[field]):
                    missing[field] += 1

            if not parse_timestamp(row["timestamp"]):
                invalid["timestamp"] += 1

    return summarize(
        "txt_auth", count, EXPECTED["txt"],
        ids, missing, invalid, scenarios
    )


def main():
    results = {
        "csv": check_csv(),
        "json": check_json(),
        "txt": check_txt()
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n=== RAPPORT QUALITE DES SOURCES ===")

    for source, result in results.items():
        print(f"\nSOURCE : {source.upper()}")
        print(f"Enregistrements : {result['total_records']}")
        print(f"Volume conforme : {result['count_valid']}")
        print(f"IDs dupliques : {result['duplicate_event_ids']}")
        print(f"Valeurs manquantes : {sum(result['missing_values'].values())}")
        print(f"Valeurs invalides : {sum(result['invalid_values'].values())}")
        print(f"Controles reussis : {result['checks_passed']}")

    print(f"\nRapport : {REPORT_PATH}")


if __name__ == "__main__":
    main()
