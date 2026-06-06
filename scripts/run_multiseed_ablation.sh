#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-python}"
SEEDS=(2026 2027 2028)
ROOT="runs/digital_rel19_multiseed"

run_cfg () {
  local CONFIG="$1"
  local NAME="$2"
  if [[ ! -f "${CONFIG}" ]]; then
    echo "[SKIP] Missing config: ${CONFIG}" >&2
    return 0
  fi
  for SEED in "${SEEDS[@]}"; do
    echo "=== ${NAME} | seed=${SEED} ==="
    ${PYTHON} main_tomato.py \
      --config "${CONFIG}" \
      --seed "${SEED}" \
      --run-dir "${ROOT}/${NAME}/seed_${SEED}"
  done
}

# D3 is mandatory for the CSI-gating contribution.
run_cfg configs/ablation/D3_C.yaml D3_C_tdl_no_gate
run_cfg configs/ablation/D3_D.yaml D3_D_tdl_gate_no_csi
run_cfg configs/ablation/D3_E.yaml D3_E_tdl_gate_csi

# Optional AWGN controls for gate behavior.
run_cfg configs/ablation/D3_A.yaml D3_A_awgn_no_gate
run_cfg configs/ablation/D3_B.yaml D3_B_awgn_gate_no_csi

# D5 is required only if the manuscript claims a codebook-size effect.
run_cfg configs/ablation/D5_M64.yaml  D5_M64
run_cfg configs/ablation/D5_M128.yaml D5_M128
run_cfg configs/ablation/D5_M256.yaml D5_M256
run_cfg configs/ablation/D5_M512.yaml D5_M512

# D4 is expensive. Keep these if modulation/repetition Pareto behavior is claimed.
run_cfg configs/ablation/D4_bpsk_rho1.yaml  D4_bpsk_rho1
run_cfg configs/ablation/D4_bpsk_rho2.yaml  D4_bpsk_rho2
run_cfg configs/ablation/D4_bpsk_rho4.yaml  D4_bpsk_rho4
run_cfg configs/ablation/D4_qpsk_rho1.yaml  D4_qpsk_rho1
run_cfg configs/ablation/D4_qpsk_rho2.yaml  D4_qpsk_rho2
run_cfg configs/ablation/D4_qpsk_rho4.yaml  D4_qpsk_rho4
run_cfg configs/ablation/D4_16qam_rho1.yaml D4_16qam_rho1
run_cfg configs/ablation/D4_16qam_rho2.yaml D4_16qam_rho2
run_cfg configs/ablation/D4_16qam_rho4.yaml D4_16qam_rho4
