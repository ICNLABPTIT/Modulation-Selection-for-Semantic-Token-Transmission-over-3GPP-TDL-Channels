#!/usr/bin/env python3
"""Create fixed train/val/test CSV files from class-subfolder image data."""

from __future__ import annotations

import argparse
import random
from pathlib import Path
from typing import List

import pandas as pd

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--image-root", required=True, help="Directory with class subfolders")
    p.add_argument("--out-dir", default="data/tomato")
    p.add_argument("--source", default="unknown")
    p.add_argument("--train-ratio", type=float, default=0.70)
    p.add_argument("--val-ratio", type=float, default=0.15)
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--relative-to", default=".", help="Store image paths relative to this directory")
    return p.parse_args()


def list_images(image_root: Path, relative_to: Path, source: str) -> pd.DataFrame:
    rows: List[dict] = []
    for class_dir in sorted([p for p in image_root.iterdir() if p.is_dir()]):
        label = class_dir.name
        for img in sorted(class_dir.rglob("*")):
            if img.suffix.lower() in IMAGE_EXTS:
                try:
                    image_path = img.resolve().relative_to(relative_to.resolve())
                except ValueError:
                    image_path = img.resolve()
                rows.append({"image_path": str(image_path), "label": label, "source": source})
    if not rows:
        raise RuntimeError(f"No images found under {image_root}")
    return pd.DataFrame(rows)


def stratified_split(df: pd.DataFrame, train_ratio: float, val_ratio: float, seed: int) -> pd.DataFrame:
    rng = random.Random(seed)
    out = []
    for label, group in df.groupby("label"):
        idx = group.index.tolist()
        rng.shuffle(idx)
        n = len(idx)
        n_train = int(round(n * train_ratio))
        n_val = int(round(n * val_ratio))
        train_idx = idx[:n_train]
        val_idx = idx[n_train:n_train + n_val]
        test_idx = idx[n_train + n_val:]
        for i in train_idx:
            out.append({**df.loc[i].to_dict(), "split": "train"})
        for i in val_idx:
            out.append({**df.loc[i].to_dict(), "split": "val"})
        for i in test_idx:
            out.append({**df.loc[i].to_dict(), "split": "test"})
    return pd.DataFrame(out).sample(frac=1.0, random_state=seed).reset_index(drop=True)


def main():
    args = parse_args()
    image_root = Path(args.image_root)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    df = list_images(image_root, Path(args.relative_to), args.source)
    df = stratified_split(df, args.train_ratio, args.val_ratio, args.seed)
    df.to_csv(out_dir / "metadata.csv", index=False)
    for split in ["train", "val", "test"]:
        part = df[df["split"] == split]
        part.to_csv(out_dir / f"{split}.csv", index=False)
    print(df.groupby(["split", "label"]).size())
    print(f"Saved CSV files to {out_dir}")


if __name__ == "__main__":
    main()
