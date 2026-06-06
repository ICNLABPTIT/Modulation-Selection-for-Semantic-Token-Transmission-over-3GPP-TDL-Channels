#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-python}"
CONFIG="configs/tomato_digital_awgn.yaml"
SEEDS=(2026 2027 2028)

for SEED in "${SEEDS[@]}"; do
  echo "=== D1 digital AWGN | seed=${SEED} ==="
  ${PYTHON} main_tomato.py \
    --config "${CONFIG}" \
    --seed "${SEED}" \
    --run-dir "runs/digital_rel19_multiseed/D1_awgn/seed_${SEED}"
done
