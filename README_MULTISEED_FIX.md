# Multi-seed reproducibility fix for Digital Vision SemCom

This patch fixes the previous multi-seed issue where shell scripts created `seed_2026`, `seed_2027`, and `seed_2028` directories but did not actually override `runtime.seed` inside `main_tomato.py`.

## Changed files

- `main_tomato.py`
  - Adds `--seed` command-line override.
  - Writes `resolved_config.yaml` after all command-line overrides.
  - The resolved config is the audit file for seed correctness.

- `dataset_tomato.py`
  - Adds deterministic DataLoader worker seeding.
  - Uses a `torch.Generator` seeded from `runtime.seed`.
  - Keeps dataset split fixed while allowing independent initialization/training randomness across seeds.

- `scripts/run_stage4_digital_awgn.sh`
  - Runs D1 AWGN with seeds 2026, 2027, 2028.

- `scripts/run_stage5_digital_rel19_tdl.sh`
  - Runs D2 Rel-19 TDL with seeds 2026, 2027, 2028.

- `scripts/run_multiseed_ablation.sh`
  - Runs D3, D4, and D5 ablations with seeds 2026, 2027, 2028.
  - D3_C/D/E are mandatory for CSI-gate claims.
  - D4 and D5 should be run only if those claims are kept in the manuscript.

- `scripts/aggregate_multiseed.py`
  - Reads `variant/seed_*/snr_sweep.csv`.
  - Writes per-variant mean/std CSV files.
  - Writes paired gain CSV files such as `D3_E_tdl_gate_csi - D3_D_tdl_gate_no_csi`.

## Required checkpoint before full training

Run a two-epoch smoke test with seeds 2026 and 2027. Then open:

```bash
runs/.../seed_2026/resolved_config.yaml
runs/.../seed_2027/resolved_config.yaml
```

The files must contain `seed: 2026` and `seed: 2027`, respectively. If they do not, do not use the runs as multi-seed evidence.

## Main commands

```bash
bash scripts/run_stage4_digital_awgn.sh
bash scripts/run_stage5_digital_rel19_tdl.sh
bash scripts/run_multiseed_ablation.sh
```

After the runs:

```bash
python scripts/aggregate_multiseed.py \
  --root runs/digital_rel19_multiseed \
  --pair D3_E_tdl_gate_csi:D3_D_tdl_gate_no_csi \
  --pair D3_E_tdl_gate_csi:D3_C_tdl_no_gate
```

## Claim rule

Use mean±std in the manuscript. With only three seeds, do not claim statistical significance. Claim “consistent across three seeds” only when the paired gain is positive for all three seeds at the relevant SNR points.
