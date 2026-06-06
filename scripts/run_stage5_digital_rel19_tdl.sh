#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-python}"
CONFIG="configs/tomato_digital_rel19_tdl.yaml"
SEEDS=(2026 2027 2028)

for SEED in "${SEEDS[@]}"; do
  echo "=== D2 digital Rel-19 TDL | seed=${SEED} ==="
  ${PYTHON} main_tomato.py \
    --config "${CONFIG}" \
    --seed "${SEED}" \
    --run-dir "runs/digital_rel19_multiseed/D2_tdl_rel19/seed_${SEED}"
done
