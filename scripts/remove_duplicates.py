
import csv
from pathlib import Path

INPUT_FILE = Path(
    "data/raw/cicids2018/SSH-Bruteforce.csv"
)

OUTPUT_FILE = Path(
    "data/processed/network/ssh_bruteforce_unique_79.csv"
)

seen = set()
total = 0
duplicates = 0

with INPUT_FILE.open(
    encoding="utf-8-sig", newline=""
) as source:

    reader = csv.reader(source)
    header = next(reader)

    with OUTPUT_FILE.open(
        "w", encoding="utf-8", newline=""
    ) as target:

        writer = csv.writer(target)
        writer.writerow(header)

        for row in reader:
            total += 1
            key = tuple(row)

            if key in seen:
                duplicates += 1
                continue

            seen.add(key)
            writer.writerow(row)

print("=== SUPPRESSION DES DOUBLONS ===")
print("Lignes initiales :", total)
print("Doublons supprimés :", duplicates)
print("Lignes conservées :", total - duplicates)
print("Pourcentage supprimé :",
      round(duplicates / total * 100, 2), "%")
print("Fichier généré :", OUTPUT_FILE)
