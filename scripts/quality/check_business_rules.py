
import csv
import ipaddress
import json
import re
from collections import Counter
from pathlib import Path

CSV_PATH = Path("data/processed/network/ssh_bruteforce_final.csv")
JSON_PATH = Path("data/simulated/json/auth_events.jsonl")
TXT_PATH = Path("data/simulated/txt/security_events.txt")
REPORT_PATH = Path("reports/quality/business_rules_report.json")

FIELDS = (
    "flow_packets_per_second",
    "flow_bytes_per_second"
)

ATTACK_SCENARIOS = {
    "isolated_failure",
    "brute_force",
    "password_spraying"
}

def check_network():
    missing = Counter()
    labels = Counter()
    zero_duration = Counter()
    overlap = Counter()
    total = 0

    with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            total += 1

            p = not row[FIELDS[0]].strip()
            b = not row[FIELDS[1]].strip()

            if p:
                missing[FIELDS[0]] += 1
            if b:
                missing[FIELDS[1]] += 1

            if p or b:
                labels[row["attack_label"]] += 1
                if row["flow_duration"].strip() == "0":
                    zero_duration["zero"] += 1
                else:
                    zero_duration["non_zero"] += 1

            if p and b:
                overlap["both_missing"] += 1
            elif p:
                overlap["packets_only"] += 1
            elif b:
                overlap["bytes_only"] += 1
            else:
                overlap["complete"] += 1

    return {
        "total": total,
        "missing_by_field": dict(missing),
        "missing_overlap": {
            key: overlap[key]
            for key in (
                "complete", "packets_only",
                "bytes_only", "both_missing"
            )
        },
        "labels_with_missing_values": dict(labels),
        "duration_of_affected_records": dict(zero_duration),
        "recommended_treatment": (
            "Preserve records and map empty rate fields "
            "to null during Elasticsearch ingestion."
        )
    }


def check_authentication():
    errors = Counter()
    json_ids = set()
    txt_ids = set()
    json_count = 0
    txt_count = 0

    with JSON_PATH.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            json_count += 1
            json_ids.add(row["event_id"])

            try:
                ipaddress.ip_address(row["source_ip"])
            except ValueError:
                errors["json_invalid_ip"] += 1

            scenario = row["scenario"]
            status = row["status"]

            if scenario == "normal" and status != "success":
                errors["json_normal_inconsistent"] += 1
            elif scenario in ATTACK_SCENARIOS and status != "failure":
                errors["json_failure_inconsistent"] += 1
            elif scenario not in ATTACK_SCENARIOS | {"normal"}:
                errors["json_unknown_scenario"] += 1

    pattern = re.compile(
        r"event_id=(\S+).*?"
        r"source_dataset=(\S+).*?"
        r"scenario=(\S+)"
    )

    with TXT_PATH.open(encoding="utf-8") as f:
        for line in f:
            txt_count += 1
            match = pattern.search(line)

            if not match:
                errors["txt_invalid_format"] += 1
                continue

            event_id, source, scenario = match.groups()
            txt_ids.add(event_id)

            accepted = "Accepted password" in line
            failed = "Failed password" in line

            if scenario == "normal" and not accepted:
                errors["txt_normal_inconsistent"] += 1
            elif scenario in ATTACK_SCENARIOS and not failed:
                errors["txt_failure_inconsistent"] += 1
            elif scenario not in ATTACK_SCENARIOS | {"normal"}:
                errors["txt_unknown_scenario"] += 1

            if source != "simulated_auth_txt":
                errors["txt_source_inconsistent"] += 1

    shared_ids = len(json_ids & txt_ids)

    return {
        "json_records": json_count,
        "txt_records": txt_count,
        "json_unique_ids": len(json_ids),
        "txt_unique_ids": len(txt_ids),
        "shared_event_ids": shared_ids,
        "errors": dict(errors),
        "checks_passed": (
            json_count == 1000
            and txt_count == 1000
            and len(json_ids) == json_count
            and len(txt_ids) == txt_count
            and shared_ids == 0
            and not errors
        )
    }


def main():
    report = {
        "network_csv": check_network(),
        "authentication_json_txt": check_authentication()
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    network = report["network_csv"]
    auth = report["authentication_json_txt"]

    print("=== CONTROLES METIER ===")
    print("\nCSV :")
    print("Enregistrements :", network["total"])
    print("Valeurs manquantes :", network["missing_by_field"])
    print("Chevauchement :", network["missing_overlap"])
    print("Classes concernees :", network["labels_with_missing_values"])
    print("Durees :", network["duration_of_affected_records"])

    print("\nJSON / TXT :")
    print("IDs communs :", auth["shared_event_ids"])
    print("Anomalies :", auth["errors"])
    print("Controles reussis :", auth["checks_passed"])

    print("\nRapport :", REPORT_PATH)


if __name__ == "__main__":
    main()
