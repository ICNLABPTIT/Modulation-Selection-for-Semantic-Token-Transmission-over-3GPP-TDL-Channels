#!/usr/bin/env bash
set -euo pipefail
python main_tomato.py --config configs/tomato_tdl_fr1.yaml --mode train
python main_tomato.py --config configs/tomato_tdl_gate.yaml --mode train
