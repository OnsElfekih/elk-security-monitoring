
import csv
import math
from pathlib import Path
from collections import Counter

INPUT_FILE = Path(
    "data/processed/network/ssh_bruteforce_unique_79.csv"
)

OUTPUT_FILE = Path(
    "data/processed/network/ssh_bruteforce_final.csv"
)

COLUMN_MAPPING = {
    "Dst Port": "destination_port",
    "Protocol": "network_protocol",
    "Flow Duration": "flow_duration",
    "Tot Fwd Pkts": "total_forward_packets",
    "Tot Bwd Pkts": "total_backward_packets",
    "TotLen Fwd Pkts": "total_forward_bytes",
    "TotLen Bwd Pkts": "total_backward_bytes",
    "Flow Byts/s": "flow_bytes_per_second",
    "Flow Pkts/s": "flow_packets_per_second",
    "SYN Flag Cnt": "syn_flag_count",
    "RST Flag Cnt": "rst_flag_count",
    "Label": "attack_label",
}

INTEGER_FIELDS = [
    "destination_port",
    "network_protocol",
    "flow_duration",
    "total_forward_packets",
    "total_backward_packets",
    "total_forward_bytes",
    "total_backward_bytes",
    "syn_flag_count",
    "rst_flag_count",
]

FLOAT_FIELDS = [
    "flow_bytes_per_second",
    "flow_packets_per_second",
]

TRACE_FIELDS = [
    "event_id",
    "event_type",
    "event_category",
    "source_dataset",
    "is_duplicate",
]


def clean_integer(value):
    number = float(value)

    if not math.isfinite(number):
        raise ValueError("Valeur non finie")

    if not number.is_integer() or number < 0:
        raise ValueError("Entier invalide")

    return int(number)


def clean_float(value):
    number = float(value)

    if not math.isfinite(number) or number < 0:
        return ""

    return number


def main():
    OUTPUT_FILE.parent.mkdir(
        parents=True, exist_ok=True
    )

    corrections = Counter()
    classes = Counter()
    total = 0

    with INPUT_FILE.open(
        encoding="utf-8-sig", newline=""
    ) as source:

        reader = csv.DictReader(source)

        missing = set(COLUMN_MAPPING) - set(
            reader.fieldnames or []
        )

        if missing:
            raise ValueError(
                f"Colonnes manquantes : {sorted(missing)}"
            )

        output_fields = (
            TRACE_FIELDS + list(COLUMN_MAPPING.values())
        )

        with OUTPUT_FILE.open(
            "w", encoding="utf-8", newline=""
        ) as target:

            writer = csv.DictWriter(
                target, fieldnames=output_fields
            )
            writer.writeheader()

            for row in reader:
                total += 1

                cleaned = {
                    new: row[old]
                    for old, new in COLUMN_MAPPING.items()
                }

                for field in INTEGER_FIELDS:
                    original = cleaned[field].strip()
                    value = clean_integer(original)

                    if field == "destination_port":
                        if value > 65535:
                            raise ValueError("Port invalide")

                    if field == "network_protocol":
                        if value > 255:
                            raise ValueError("Protocole invalide")

                    if str(value) != original:
                        corrections["integer_conversion"] += 1

                    cleaned[field] = value

                for field in FLOAT_FIELDS:
                    original = cleaned[field]
                    value = clean_float(original)

                    if value == "":
                        corrections[field + "_missing"] += 1

                    cleaned[field] = value

                cleaned["event_id"] = (
                    f"cicids2018-ssh-{total:06d}"
                )
                cleaned["event_type"] = "network"
                cleaned["event_category"] = "network_traffic"
                cleaned["source_dataset"] = (
                    "cicids2018_ssh_bruteforce"
                )
                cleaned["is_duplicate"] = False

                classes[cleaned["attack_label"]] += 1
                writer.writerow(cleaned)

    print("=== DATASET FINAL ===")
    print("Lignes :", total)
    print("Colonnes :", len(output_fields))
    print("Fichier :", OUTPUT_FILE)

    print("\nCorrections :")
    for key, value in corrections.items():
        print(f"{key}: {value}")

    print("\nClasses :")
    for label, count in classes.items():
        print(f"{label}: {count}")


if __name__ == "__main__":
    main()
