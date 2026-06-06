#!/usr/bin/env bash
set -euo pipefail
python scripts/make_split.py --image-root data/tomato/images --out-dir data/tomato --source plantvillage --seed 2026
python scripts/sanity_check.py --config configs/tomato_classifier.yaml
