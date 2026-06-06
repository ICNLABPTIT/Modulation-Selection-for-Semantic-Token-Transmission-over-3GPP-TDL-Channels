#!/usr/bin/env bash
set -euo pipefail
python main_tomato.py --config configs/tomato_classifier.yaml --mode train
python main_tomato.py --config configs/tomato_awgn.yaml --mode train
