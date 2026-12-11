#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

mkdir -p "$ROOT/data/temp"

WORK=$(mktemp -d "$ROOT/data/temp/ml_rebuild_XXXXXX")

mkdir -p "$WORK/scripts/detection"
mkdir -p "$WORK/data/processed/ml"
mkdir -p "$WORK/reports/ml"
mkdir -p "$WORK/models/ml"

cp "$ROOT/scripts/detection/"*.py \
   "$WORK/scripts/detection/"

cp "$ROOT/reproducibility/ml/inputs/"*.csv \
   "$WORK/data/processed/ml/"

for file in \
    independent_predictions.csv \
    hybrid_predictions.csv \
    threshold_candidate.json
do
    cp "$ROOT/reports/ml/$file" "$WORK/reports/ml/"
done

cd "$WORK"

echo "===== ENTRAINEMENT V1 ====="

python scripts/detection/benchmark_models.py

echo "===== ENTRAINEMENT V2 ====="

python scripts/detection/benchmark_models_v2.py

echo "===== VALIDATION V2 ====="

python scripts/detection/validate_ml_v2.py

echo "===== COMPARAISON ====="

python - "$ROOT" <<'PY'
import sys
import json
import pandas as pd

from pathlib import Path

root = Path(sys.argv[1])
checks = {}

for filename in [
    "v2_comparison.csv",
    "v2_independent_comparison.csv",
    "v2_independent_predictions.csv"
]:

    reference = pd.read_csv(
        root / "reports/ml" / filename
    )

    reproduced = pd.read_csv(
        Path("reports/ml") / filename
    )

    pd.testing.assert_frame_equal(
        reference,
        reproduced,
        check_exact=False,
        rtol=1e-9,
        atol=1e-10
    )

    checks[filename] = True

for filename in [
    "v2_candidate.json",
    "v2_final_decision.json"
]:

    reference = json.loads(
        (root / "reports/ml" / filename).read_text()
    )

    reproduced = json.loads(
        (Path("reports/ml") / filename).read_text()
    )

    assert reference == reproduced

    checks[filename] = True

checks["Six modeles reconstruits"] = (
    len(list(Path("models/ml").glob("*.joblib"))) == 6
)

assert all(checks.values())

for name in checks:
    print(name, ": OK")

report = {
    "checks": checks,
    "passed": sum(checks.values()),
    "total": len(checks)
}

Path("rebuild_validation.json").write_text(
    json.dumps(report, indent=4)
)

print(f"RESULTAT : {sum(checks.values())}/{len(checks)}")
PY

printf '%s\n' "$WORK" \
    > "$ROOT/data/temp/ml_rebuild_path.txt"

echo "===== RECONSTRUCTION TERMINEE ====="

echo "Resultats : $WORK"

echo "Modele actif non modifie."
