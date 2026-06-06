#!/usr/bin/env python3
"""One-batch sanity check for dataset, model, channel, and loss."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import torch
import yaml

from channels import build_channel
from dataset_tomato import build_dataloaders
from losses import compute_losses
from models.vision_semcom import build_model


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    args = p.parse_args()
    with open(args.config, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg.setdefault("data", {})["num_workers"] = 0
    train_loader, val_loader, test_loader, label_to_idx = build_dataloaders(cfg)
    channel = build_channel(cfg)
    model = build_model(cfg, num_classes=len(label_to_idx), channel=channel)
    batch = next(iter(train_loader))
    outputs = model(batch["image"])
    loss, loss_dict = compute_losses(outputs, batch, cfg)
    print("labels:", label_to_idx)
    print("image:", tuple(batch["image"].shape))
    print("logits:", tuple(outputs["logits"].shape))
    if "tx_signal" in outputs:
        print("tx_signal:", tuple(outputs["tx_signal"].shape))
        print("rx_signal:", tuple(outputs["rx_signal"].shape))
        print("rate mean:", outputs["rate"].float().mean().item())
    print("loss:", float(loss.detach()))
    print("loss_dict:", loss_dict)


if __name__ == "__main__":
    main()
