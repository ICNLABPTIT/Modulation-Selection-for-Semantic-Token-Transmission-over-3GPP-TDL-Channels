#!/usr/bin/env python3
"""Aggregate multi-seed Digital SemCom experiments.

Expected directory layout:
    runs/digital_rel19_multiseed/<variant>/seed_<seed>/snr_sweep.csv

Outputs:
    <root>/_summary/all_variants_mean_std.csv
    <root>/_summary/<variant>_mean_std.csv
    <root>/_summary/paired_<variant_a>_minus_<variant_b>.csv  (optional)
    <root>/_summary/summary_multiseed.md

The script uses paired gains when both variants contain the same seed and SNR.
This is required for the CSI-gate claim because it removes seed-to-seed variance
from the variant comparison.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import numpy as np

METRICS_DEFAULT = [
    "accuracy",
    "macro_f1",
    "ber",
    "ier",
    "source_bits",
    "coded_bits",
    "channel_symbols",
    "loss_total",
]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Aggregate multi-seed snr_sweep.csv files")
    p.add_argument("--root", type=str, default="runs/digital_rel19_multiseed", help="Root directory containing variant/seed_* runs")
    p.add_argument("--metrics", type=str, default=",".join(METRICS_DEFAULT), help="Comma-separated metric names to aggregate")
    p.add_argument("--pair", action="append", default=[], help="Paired gain in the form A:B, reported as A minus B. Can be repeated.")
    return p.parse_args()


def read_csv(path: Path) -> List[Dict[str, float]]:
    rows = []
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            out = {}
            for k, v in row.items():
                if v is None or v == "":
                    continue
                try:
                    out[k] = float(v)
                except ValueError:
                    pass
            rows.append(out)
    return rows


def write_csv(path: Path, rows: List[Dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def discover(root: Path) -> Dict[str, Dict[str, Path]]:
    variants: Dict[str, Dict[str, Path]] = {}
    for variant_dir in sorted(root.iterdir() if root.exists() else []):
        if not variant_dir.is_dir() or variant_dir.name.startswith("_"):
            continue
        for seed_dir in sorted(variant_dir.glob("seed_*")):
            csv_path = seed_dir / "snr_sweep.csv"
            if not csv_path.exists():
                continue
            seed = seed_dir.name.replace("seed_", "")
            variants.setdefault(variant_dir.name, {})[seed] = csv_path
    return variants


def load_variant(seed_paths: Dict[str, Path]) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for seed, path in sorted(seed_paths.items()):
        for row in read_csv(path):
            if "snr_db" not in row:
                continue
            row["seed"] = seed
            rows.append(row)
    return rows


def mean_std_rows(variant: str, rows: List[Dict[str, object]], metrics: Iterable[str]) -> List[Dict[str, object]]:
    snrs = sorted({float(r["snr_db"]) for r in rows})
    out: List[Dict[str, object]] = []
    for snr in snrs:
        subset = [r for r in rows if float(r["snr_db"]) == snr]
        base: Dict[str, object] = {
            "variant": variant,
            "snr_db": snr,
            "n_seeds": len({str(r["seed"]) for r in subset}),
        }
        for m in metrics:
            vals = np.asarray([float(r[m]) for r in subset if m in r], dtype=float)
            if vals.size == 0:
                continue
            base[f"{m}_mean"] = float(np.mean(vals))
            base[f"{m}_std"] = float(np.std(vals, ddof=1)) if vals.size > 1 else 0.0
            base[f"{m}_min"] = float(np.min(vals))
            base[f"{m}_max"] = float(np.max(vals))
        out.append(base)
    return out


def map_by_seed_snr(rows: List[Dict[str, object]], metric: str) -> Dict[Tuple[str, float], float]:
    out = {}
    for r in rows:
        if metric in r and "seed" in r and "snr_db" in r:
            out[(str(r["seed"]), float(r["snr_db"]))] = float(r[metric])
    return out


def paired_gain(name_a: str, rows_a: List[Dict[str, object]], name_b: str, rows_b: List[Dict[str, object]], metrics: Iterable[str]) -> List[Dict[str, object]]:
    out = []
    for metric in metrics:
        ma = map_by_seed_snr(rows_a, metric)
        mb = map_by_seed_snr(rows_b, metric)
        common = sorted(set(ma.keys()) & set(mb.keys()), key=lambda x: (x[1], x[0]))
        by_snr: Dict[float, List[float]] = {}
        for key in common:
            seed, snr = key
            by_snr.setdefault(snr, []).append(ma[key] - mb[key])
        for snr, vals_list in sorted(by_snr.items()):
            vals = np.asarray(vals_list, dtype=float)
            out.append({
                "variant_a": name_a,
                "variant_b": name_b,
                "metric": metric,
                "snr_db": snr,
                "n_pairs": int(vals.size),
                "gain_mean": float(np.mean(vals)),
                "gain_std": float(np.std(vals, ddof=1)) if vals.size > 1 else 0.0,
                "gain_min": float(np.min(vals)),
                "gain_max": float(np.max(vals)),
                "all_positive": bool(np.all(vals > 0)),
            })
    return out


def main() -> None:
    args = parse_args()
    root = Path(args.root)
    out_dir = root / "_summary"
    out_dir.mkdir(parents=True, exist_ok=True)
    metrics = [m.strip() for m in args.metrics.split(",") if m.strip()]

    variants = discover(root)
    if not variants:
        raise SystemExit(f"No variant/seed_*/snr_sweep.csv files found under {root}")

    loaded: Dict[str, List[Dict[str, object]]] = {}
    all_summary: List[Dict[str, object]] = []
    manifest = {}
    for variant, seed_paths in sorted(variants.items()):
        rows = load_variant(seed_paths)
        loaded[variant] = rows
        summary_rows = mean_std_rows(variant, rows, metrics)
        all_summary.extend(summary_rows)
        write_csv(out_dir / f"{variant}_mean_std.csv", summary_rows)
        manifest[variant] = {"seeds": sorted(seed_paths.keys()), "n_rows": len(rows)}

    write_csv(out_dir / "all_variants_mean_std.csv", all_summary)
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    paired_files = []
    for pair in args.pair:
        if ":" not in pair:
            raise SystemExit(f"Invalid --pair '{pair}', expected A:B")
        a, b = pair.split(":", 1)
        a, b = a.strip(), b.strip()
        if a not in loaded or b not in loaded:
            raise SystemExit(f"Pair not found: {a}:{b}. Available variants: {sorted(loaded)}")
        rows = paired_gain(a, loaded[a], b, loaded[b], metrics)
        safe = f"paired_{a}_minus_{b}.csv".replace("/", "_")
        write_csv(out_dir / safe, rows)
        paired_files.append(safe)

    md = []
    md.append("# Multi-seed aggregation summary\n")
    md.append(f"Root: `{root}`\n")
    md.append("\n## Variants detected\n")
    for variant, info in manifest.items():
        md.append(f"- `{variant}`: seeds={', '.join(info['seeds'])}; rows={info['n_rows']}\n")
    md.append("\n## Output files\n")
    md.append("- `all_variants_mean_std.csv`\n")
    for variant in sorted(loaded):
        md.append(f"- `{variant}_mean_std.csv`\n")
    for f in paired_files:
        md.append(f"- `{f}`\n")
    md.append("\n## Claim rule\n")
    md.append("Use mean±std for reported results. For CSI-gate claims, use paired gain files and check `all_positive`; do not claim statistical significance with only three seeds.\n")
    (out_dir / "summary_multiseed.md").write_text("".join(md), encoding="utf-8")
    print(f"[OK] Wrote multi-seed summary to {out_dir}")


if __name__ == "__main__":
    main()
