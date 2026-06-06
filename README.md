# Vision Tomato 3GPP Semantic Communication

This package implements a runnable research scaffold for a tomato-leaf vision semantic communication pipeline. It is intended to be copied into a DeepSC working tree without modifying the original text-semantic files.

## System context

The transmitter side receives a tomato-leaf image, extracts visual features, projects them into semantic tokens, applies an optional token gate, sends the resulting latent symbols through an AWGN or TDL-style channel, and the receiver side classifies the disease label directly. The receiver does not reconstruct the image.

## Expected data format

Create CSV files under `data/tomato/`:

```csv
image_path,label,source,split
data/tomato/images/img001.jpg,late_blight,plantvillage,train
data/tomato/images/img002.jpg,healthy,plantvillage,val
```

Required columns: `image_path`, `label`.
Optional columns: `source`, `split`.

`image_path` may be absolute or relative to the project root.

## Installation

```bash
pip install -r requirements.txt
```

## Sanity check

```bash
python scripts/sanity_check.py --config configs/tomato_awgn.yaml
```

## Stage 1: split generation

If images are stored in class subfolders:

```bash
python scripts/make_split.py \
  --image-root data/tomato/images \
  --out-dir data/tomato \
  --source plantvillage \
  --seed 2026
```

## Stage 2: pure vision classifier baseline

```bash
python main_tomato.py --config configs/tomato_classifier.yaml --mode train
python main_tomato.py --config configs/tomato_classifier.yaml --mode test --checkpoint runs/tomato_classifier/best.pt
```

## Stage 3: Vision SemCom with AWGN

```bash
python main_tomato.py --config configs/tomato_awgn.yaml --mode train
python main_tomato.py --config configs/tomato_awgn.yaml --mode test --checkpoint runs/tomato_awgn/best.pt
```

## Stage 4--6: TDL-style channel and CSI-aware gate

```bash
python main_tomato.py --config configs/tomato_tdl_fr1.yaml --mode train
python main_tomato.py --config configs/tomato_tdl_gate.yaml --mode train
```

## Output artifacts

Each run directory stores:

- `config.yaml`: exact training configuration snapshot.
- `label_map.json`: mapping between class names and class indices.
- `train_log.csv`: epoch-level losses and metrics.
- `best.pt`: best checkpoint selected by validation macro-F1.
- `test_metrics.json`: metrics generated in test mode.
- `snr_sweep.csv`: accuracy and macro-F1 over SNR points for SemCom models.

## Technical note on the 3GPP channel module

`channels/ch_3gpp.py` implements a differentiable TDL-style tapped-delay fading channel in PyTorch. It follows the engineering interface required by the deployment plan, but it is not a full TR 38.901-compliant OFDM/CDL simulator. For publication-grade physical-layer results, replace `TDLStyleChannel` with a Sionna or ns-3/QuaDRiGa backed wrapper while preserving the same `channel(tx, csi)` API.
