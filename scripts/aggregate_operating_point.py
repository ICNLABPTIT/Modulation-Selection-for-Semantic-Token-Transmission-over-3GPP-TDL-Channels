#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aggregate operating-point results for Paper 2.

Reads runs/<root>/<variant>/seed_<n>/snr_sweep.csv and produces:
  _summary/<root>/
    all_variants_op_summary.csv     — mean ± std per variant × SNR × metric
    pareto_operating_points.csv     — one row per variant (aggregated at reference SNR)
    summary_operating_point.md      — human-readable text summary

Usage examples:
  # Single-seed diagnostic (CP1-CP3):
  python scripts/aggregate_operating_point.py \\
      --root runs/paper2 \\
      --variants D6_tdlA_ds30 D6_tdlA_ds100 D6_tdlA_ds300 \\
                 D6_tdlC_ds30 D6_tdlC_ds100 D6_tdlC_ds300

  # Multi-seed CP4 evidence:
  python scripts/aggregate_operating_point.py \\
      --root runs/paper2 \\
      --variants QPSK_tdlC_ds100 QPSK_tdlA_ds100 BPSK_tdlC_ds100 \\
      --seeds 2026 2027 2028

  # Compare with reference:
  python scripts/aggregate_operating_point.py \\
      --root runs/paper2 \\
      --variants D7_bpsk_tdlC_ds100 D7_16qam_tdlC_ds100 \\
      --reference D6_tdlC_ds100

  # Custom output directory:
  python scripts/aggregate_operating_point.py \\
      --root runs/paper2 \\
      --variants D6_tdlC_ds100 D6_tdlC_ds300 \\
      --output _summary/paper2/pareto_channel.csv
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import statistics
from pathlib import Path
from typing import Dict, List, Optional


# ── helpers ───────────────────────────────────────────────────────────────────

def find_seeds(variant_dir: Path, seeds: Optional[List[str]]) -> List[Path]:
    """Return list of seed directories under variant_dir."""
    if seeds:
        return [variant_dir / f"seed_{s}" for s in seeds
                if (variant_dir / f"seed_{s}").exists()]
    return sorted(p for p in variant_dir.iterdir()
                  if p.is_dir() and p.name.startswith("seed_"))


def read_snr_sweep(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def safe_float(v: str) -> Optional[float]:
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


NUMERIC_METRICS = [
    "accuracy", "macro_f1", "ber", "ier", "loss_total",
    "source_bits", "coded_bits", "channel_symbols",
    "bits_per_sym", "repetition",
    "acc_per_100_sym", "f1_per_100_sym",
]


def aggregate_seeds(seed_rows_list: List[List[Dict]]) -> List[Dict]:
    """Merge multiple per-seed SNR sweeps into mean±std rows."""
    if not seed_rows_list:
        return []
    # Index by snr_db
    snr_map: Dict[float, List[Dict]] = {}
    for rows in seed_rows_list:
        for row in rows:
            snr = safe_float(row.get("snr_db", ""))
            if snr is None:
                continue
            snr_map.setdefault(snr, []).append(row)

    out = []
    for snr in sorted(snr_map):
        group = snr_map[snr]
        merged: Dict[str, object] = {"snr_db": snr, "n_seeds": len(group)}
        for metric in NUMERIC_METRICS:
            vals = [safe_float(r.get(metric, "")) for r in group]
            vals = [v for v in vals if v is not None]
            if not vals:
                continue
            merged[f"{metric}_mean"] = round(sum(vals) / len(vals), 6)
            if len(vals) > 1:
                merged[f"{metric}_std"] = round(statistics.stdev(vals), 6)
            else:
                merged[f"{metric}_std"] = 0.0
            merged[f"{metric}_min"] = round(min(vals), 6)
            merged[f"{metric}_max"] = round(max(vals), 6)
        # Carry over string fields from first row
        for k in ("modulation", "csi_mode"):
            if k in group[0]:
                merged[k] = group[0][k]
        out.append(merged)
    return out


def make_pareto_row(variant: str, agg_rows: List[Dict],
                    snr_ref: float = 10.0) -> Optional[Dict]:
    """Extract one Pareto row for a variant at the reference SNR."""
    for row in agg_rows:
        if abs(float(row["snr_db"]) - snr_ref) < 0.1:
            pareto = {"variant": variant}
            for k, v in row.items():
                pareto[k] = v
            return pareto
    return None


def write_markdown_summary(variants: List[str],
                           pareto_rows: List[Dict],
                           out_path: Path,
                           ref_variant: Optional[str]) -> None:
    lines = [
        "# Operating-Point Pareto Summary",
        f"Generated: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "## Variants",
    ]
    for v in variants:
        lines.append(f"  - {v}")
    lines += ["", "## Pareto table (SNR=10 dB reference point)", ""]
    if pareto_rows:
        # Header
        keys = [k for k in pareto_rows[0].keys()
                if k not in ("variant",) and not k.endswith("_min") and not k.endswith("_max")]
        lines.append("| variant | " + " | ".join(k for k in keys if k != "variant") + " |")
        lines.append("|" + "---|" * (len(keys) + 1))
        for r in pareto_rows:
            vals = [str(r.get(k, "")) for k in keys if k != "variant"]
            marker = " **(ref)**" if r.get("variant") == ref_variant else ""
            lines.append(f"| {r['variant']}{marker} | " + " | ".join(vals) + " |")
    lines += ["", "## Ranking by acc_per_100_sym (higher = more efficient)", ""]
    ranked = sorted(pareto_rows,
                    key=lambda r: float(r.get("acc_per_100_sym_mean", r.get("acc_per_100_sym", 0)) or 0),
                    reverse=True)
    for i, r in enumerate(ranked, 1):
        eff = r.get("acc_per_100_sym_mean", r.get("acc_per_100_sym", "?"))
        acc = r.get("accuracy_mean", r.get("accuracy", "?"))
        sym = r.get("channel_symbols_mean", r.get("channel_symbols", "?"))
        lines.append(f"  {i}. {r['variant']}: acc={acc}, sym={sym}, eff={eff}")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Aggregate Paper 2 operating-point results")
    parser.add_argument("--root",      required=True, help="Root run directory, e.g. runs/paper2")
    parser.add_argument("--variants",  nargs="+",     help="Variant names to aggregate")
    parser.add_argument("--seeds",     nargs="*",     default=None,
                        help="Seed numbers. Omit for single-seed (auto-detect)")
    parser.add_argument("--reference", default=None,  help="Reference variant name for comparison")
    parser.add_argument("--snr_ref",   type=float,    default=10.0,
                        help="SNR (dB) used as reference point for Pareto table (default: 10)")
    parser.add_argument("--output",    default=None,
                        help="Override output CSV path (default: auto under _summary/)")
    args = parser.parse_args()

    root = Path(args.root)
    if not root.exists():
        raise SystemExit(f"ERROR: --root '{root}' does not exist")

    # Auto-detect variants if not given
    variants = args.variants or [
        p.name for p in sorted(root.iterdir()) if p.is_dir() and not p.name.startswith("_")
    ]
    if not variants:
        raise SystemExit("No variants found. Use --variants or check --root.")

    # Output directory
    summary_dir = root / "_summary"
    summary_dir.mkdir(parents=True, exist_ok=True)

    all_agg: Dict[str, List[Dict]] = {}
    pareto_rows: List[Dict] = []
    missing: List[str] = []

    print(f"\nAggregating {len(variants)} variant(s) from '{root}' ...")

    for variant in variants:
        vdir = root / variant
        if not vdir.exists():
            print(f"  [SKIP] {variant} — directory not found")
            missing.append(variant)
            continue

        seed_dirs = find_seeds(vdir, args.seeds)
        if not seed_dirs:
            print(f"  [SKIP] {variant} — no seed directories found")
            missing.append(variant)
            continue

        seed_rows_list = []
        for sdir in seed_dirs:
            csv_path = sdir / "snr_sweep.csv"
            rows = read_snr_sweep(csv_path)
            if rows:
                seed_rows_list.append(rows)
            else:
                print(f"  [WARN] {variant}/{sdir.name}/snr_sweep.csv missing or empty")

        if not seed_rows_list:
            missing.append(variant)
            continue

        agg = aggregate_seeds(seed_rows_list)
        all_agg[variant] = agg

        # Per-variant CSV
        var_csv = summary_dir / f"{variant}_op_summary.csv"
        if agg:
            fieldnames = list(agg[0].keys())
            with open(var_csv, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fieldnames)
                w.writeheader()
                w.writerows(agg)

        # Pareto row
        pr = make_pareto_row(variant, agg, snr_ref=args.snr_ref)
        if pr:
            pareto_rows.append(pr)

        n_seeds = len(seed_rows_list)
        n_snr   = len(agg)
        acc_at_ref = next((r.get("accuracy_mean", r.get("accuracy", "?"))
                           for r in agg if abs(float(r["snr_db"]) - args.snr_ref) < 0.1), "?")
        print(f"  [OK] {variant}: {n_seeds} seed(s), {n_snr} SNR pts, acc@{args.snr_ref:.0f}dB={acc_at_ref}")

    # All-variants combined CSV
    all_rows = []
    for variant, agg in all_agg.items():
        for row in agg:
            all_rows.append({"variant": variant, **row})

    if all_rows:
        all_csv = summary_dir / "all_variants_op_summary.csv"
        fieldnames = list(all_rows[0].keys())
        with open(all_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(all_rows)
        print(f"\n  [ALL] {all_csv}  ({len(all_rows)} rows)")

    # Pareto CSV (custom or default)
    pareto_path = Path(args.output) if args.output else summary_dir / "pareto_operating_points.csv"
    pareto_path.parent.mkdir(parents=True, exist_ok=True)
    if pareto_rows:
        fieldnames = list(pareto_rows[0].keys())
        with open(pareto_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(pareto_rows)
        print(f"  [PARETO] {pareto_path}  ({len(pareto_rows)} variants @ SNR={args.snr_ref:.0f}dB)")

    # Markdown summary
    md_path = summary_dir / "summary_operating_point.md"
    write_markdown_summary(variants, pareto_rows, md_path, args.reference)
    print(f"  [MD] {md_path}")

    # Final report
    print(f"\n{'='*60}")
    print(f"DONE: {len(all_agg)} variants aggregated, {len(missing)} skipped")
    if missing:
        print(f"  Skipped: {missing}")

    # Pareto ranking (by acc_per_100_sym efficiency)
    ranked = sorted(pareto_rows,
                    key=lambda r: float(r.get("acc_per_100_sym_mean",
                                              r.get("acc_per_100_sym", 0)) or 0),
                    reverse=True)
    if ranked:
        print(f"\nPareto ranking (acc/100sym @ SNR={args.snr_ref:.0f}dB):")
        for i, r in enumerate(ranked, 1):
            acc = r.get("accuracy_mean", r.get("accuracy", "?"))
            sym = r.get("channel_symbols_mean", r.get("channel_symbols", "?"))
            eff = r.get("acc_per_100_sym_mean", r.get("acc_per_100_sym", "?"))
            ref_mark = " <- ref" if r["variant"] == args.reference else ""
            print(f"  {i}. {r['variant']}: acc={acc}, sym={sym}, eff={eff}{ref_mark}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
