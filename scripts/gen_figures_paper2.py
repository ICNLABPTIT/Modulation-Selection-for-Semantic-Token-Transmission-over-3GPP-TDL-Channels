#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate 5 report figures for Paper 2 (operating-point design).

Figures:
  fig_p2_1_channel_selectivity.png  — CP1: acc vs SNR by TDL profile/delay-spread
  fig_p2_2_modulation_pareto.png    — CP2: N_sym vs accuracy Pareto (BPSK/QPSK/16QAM)
  fig_p2_3_doppler_null.png         — CP3: Doppler null finding (dop0/30/120 Hz identical)
  fig_p2_4_csi_mismatch.png         — CP5: CSI mismatch bar chart (perfect/noisy/quant/outdated)
  fig_p2_5_multiseed_cp4.png        — CP4: multi-seed mean+-std for top 3 operating points

Usage (from project root):
    python scripts/gen_figures_paper2.py
Output: log/figures_paper2/fig_p2_*.png
"""

import os
import csv
import numpy as np
from pathlib import Path
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker

# ── paths ─────────────────────────────────────────────────────────────────────
ROOT   = Path(__file__).parent.parent
RUNDIR = ROOT / "runs" / "paper2"
OUTDIR = ROOT / "log" / "figures_paper2"
OUTDIR.mkdir(parents=True, exist_ok=True)

SNR_GRID = [-5.0, 0.0, 5.0, 10.0, 15.0, 20.0]

# ── style ─────────────────────────────────────────────────────────────────────
plt.rcParams.update({
    "font.family":        "DejaVu Sans",
    "font.size":          10,
    "axes.linewidth":     0.8,
    "axes.spines.top":    False,
    "axes.spines.right":  False,
    "xtick.direction":    "in",
    "ytick.direction":    "in",
    "legend.frameon":     True,
    "legend.framealpha":  0.85,
    "legend.fontsize":    8,
    "figure.dpi":         150,
})

# ── loaders ───────────────────────────────────────────────────────────────────
def load_snr_sweep(variant: str, seed: int) -> dict:
    """Return dict snr_db -> row (dict) from snr_sweep.csv."""
    path = RUNDIR / variant / f"seed_{seed}" / "snr_sweep.csv"
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[float(row["snr_db"])] = row
    return out


def load_multiseed(variant: str, seeds=(2026, 2027, 2028)) -> dict:
    """Return dict snr_db -> {acc_mean, acc_std, f1_mean, f1_std}."""
    per_seed = [load_snr_sweep(variant, s) for s in seeds]
    result = {}
    for snr in SNR_GRID:
        accs = [float(d[snr]["accuracy"])  for d in per_seed if snr in d]
        f1s  = [float(d[snr]["macro_f1"])  for d in per_seed if snr in d]
        result[snr] = {
            "acc_mean": float(np.mean(accs)),
            "acc_std":  float(np.std(accs, ddof=1)) if len(accs) > 1 else 0.0,
            "f1_mean":  float(np.mean(f1s)),
            "f1_std":   float(np.std(f1s,  ddof=1)) if len(f1s) > 1 else 0.0,
        }
    return result


def acc_array(data: dict, snrs=None) -> tuple:
    snrs = snrs or SNR_GRID
    m = np.array([data[s]["acc_mean"] for s in snrs])
    s = np.array([data[s]["acc_std"]  for s in snrs])
    return m, s


# ── Fig P2-1: Channel Selectivity ─────────────────────────────────────────────
def fig1_channel_selectivity():
    """CP1 — acc vs SNR for TDL-A/C × delay_spread=30/100/300ns."""
    cfg = [
        # (variant,             label,               color,    ls,   marker)
        ("D6_tdlA_ds30",  "TDL-A ds=30 ns",  "#6BAED6", "--", "^"),
        ("D6_tdlA_ds100", "TDL-A ds=100 ns", "#2171B5", "--", "o"),
        ("D6_tdlA_ds300", "TDL-A ds=300 ns", "#084594", "--", "s"),
        ("D6_tdlC_ds30",  "TDL-C ds=30 ns",  "#74C476", "-",  "^"),
        ("D6_tdlC_ds100", "TDL-C ds=100 ns\n(reference)", "#238B45", "-",  "o"),
        ("D6_tdlC_ds300", "TDL-C ds=300 ns", "#005A32", "-",  "s"),
    ]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    snrs = np.array(SNR_GRID)

    for variant, label, color, ls, mk in cfg:
        d = load_snr_sweep(variant, seed=2026)
        acc = np.array([float(d[s]["accuracy"]) for s in SNR_GRID])
        lw  = 2.2 if "ds100" in variant else 1.4
        ax.plot(snrs, acc, ls=ls, color=color, lw=lw, marker=mk,
                ms=4.5, label=label)

    ax.set_xlabel("SNR (dB)")
    ax.set_ylabel("Accuracy")
    ax.set_title("Fig. P2-1 — CP1: Channel Selectivity\n"
                 "QPSK ρ=1, seed=2026, TDL-A (dashed) vs TDL-C (solid)")
    ax.set_xlim(-6, 21)
    ax.set_xticks(SNR_GRID)
    ax.set_ylim(0.20, 0.85)
    ax.legend(loc="lower right", fontsize=7.5, ncol=2)
    ax.grid(axis="y", lw=0.4, ls=":", color="#AAAAAA")

    # annotate best and worst at SNR=10
    ax.annotate("Best: TDL-A ds=300\n(76.3%)",
                xy=(10, 0.7629), xytext=(12, 0.71),
                fontsize=7, color="#084594",
                arrowprops=dict(arrowstyle="-", lw=0.7, color="#084594"))

    fig.tight_layout()
    out = OUTDIR / "fig_p2_1_channel_selectivity.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── Fig P2-2: Modulation Pareto ───────────────────────────────────────────────
def fig2_modulation_pareto():
    """CP2 — Pareto: N_sym (overhead) vs accuracy for BPSK/QPSK/16QAM."""
    # (variant, N_sym, label, color, marker)
    pts = [
        ("D7_16qam_tdlC_ds100", 48,  "16QAM ds=100", "#E74C3C", "^"),
        ("D7_16qam_tdlC_ds300", 48,  "16QAM ds=300", "#E74C3C", "v"),
        ("D6_tdlC_ds100",       96,  "QPSK ds=100\n(ref)", "#27AE60", "o"),
        ("D6_tdlC_ds300",       96,  "QPSK ds=300", "#27AE60", "s"),
        ("D7_bpsk_tdlC_ds100",  192, "BPSK ds=100", "#2980B9", "^"),
        ("D7_bpsk_tdlC_ds300",  192, "BPSK ds=300", "#2980B9", "v"),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    for ax, snr_t, snr_label in [(axes[0], 5.0, "SNR = 5 dB"),
                                  (axes[1], 10.0, "SNR = 10 dB")]:
        seen = set()
        for variant, nsym, label, color, mk in pts:
            d   = load_snr_sweep(variant, seed=2026)
            acc = float(d[snr_t]["accuracy"])
            leg_label = label.split("\n")[0] if label.split("\n")[0] in seen else label
            ax.scatter(nsym, acc, color=color, marker=mk, s=70, zorder=4,
                       label=leg_label)
            seen.add(label.split("\n")[0])
            # annotate accuracy
            offset = (0, 0.013) if "QPSK" in label else (0, -0.022)
            ax.annotate(f"{acc*100:.1f}%",
                        xy=(nsym, acc),
                        xytext=(nsym + offset[0], acc + offset[1]),
                        ha="center", fontsize=7.5, color=color)

        ax.set_xlabel("Channel symbols N_sym (overhead)")
        ax.set_ylabel("Accuracy")
        ax.set_title(snr_label)
        ax.set_xscale("log")
        ax.set_xticks([48, 96, 192])
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_xlim(30, 280)
        ax.set_ylim(0.25 if snr_t == 5 else 0.50, 0.85)
        ax.legend(loc="lower right", fontsize=7.5)
        ax.grid(lw=0.4, ls=":", color="#AAAAAA")

        # annotate sweet-spot region
        ax.axvspan(80, 115, alpha=0.07, color="#27AE60", zorder=0)
        ax.text(96, ax.get_ylim()[0] + 0.02, "sweet\nspot",
                ha="center", fontsize=7, color="#1A7A40")

    fig.suptitle("Fig. P2-2 — CP2: Modulation Pareto (overhead vs accuracy)\n"
                 "TDL-C, seed=2026. QPSK N_sym=96 is the balanced operating point.",
                 fontsize=9.5)
    fig.tight_layout()
    out = OUTDIR / "fig_p2_2_modulation_pareto.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── Fig P2-3: Doppler Null Finding ────────────────────────────────────────────
def fig3_doppler_null():
    """CP3 — Doppler stress: accuracy vs SNR for dop=0/30/120 Hz (null result)."""
    cfg = [
        ("D6_tdlC_ds100",         "Doppler = 0 Hz (ref)", "#238B45", "-",  "o", 2.2),
        ("D6_tdlC_ds100_dop30",   "Doppler = 30 Hz",      "#74C476", "--", "s", 1.4),
        ("D6_tdlC_ds100_dop120",  "Doppler = 120 Hz",     "#ADDD8E", ":",  "^", 1.4),
    ]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    snrs = np.array(SNR_GRID)

    for variant, label, color, ls, mk, lw in cfg:
        d   = load_snr_sweep(variant, seed=2026)
        acc = np.array([float(d[s]["accuracy"]) for s in SNR_GRID])
        ax.plot(snrs, acc, ls=ls, color=color, lw=lw, marker=mk,
                ms=4.5, label=label)

    ax.set_xlabel("SNR (dB)")
    ax.set_ylabel("Accuracy")
    ax.set_title("Fig. P2-3 — CP3: Doppler Stress Test (Null Finding)\n"
                 "TDL-C ds=100 ns, QPSK ρ=1, seed=2026")
    ax.set_xlim(-6, 21)
    ax.set_xticks(SNR_GRID)
    ax.set_ylim(0.20, 0.85)
    ax.legend(loc="lower right", fontsize=8)
    ax.grid(axis="y", lw=0.4, ls=":", color="#AAAAAA")

    # null-finding annotation box
    ax.text(1, 0.33,
            "Null finding: three curves are identical.\n"
            "Block-fading model — Doppler shifts only\n"
            "CSI metadata (dim 2), not channel physics.\n"
            "Operating point is profile/delay-spread driven.",
            fontsize=7.5, color="#555555",
            bbox=dict(boxstyle="round,pad=0.4", fc="#FFFBE6",
                      ec="#CCAA00", lw=0.8))

    fig.tight_layout()
    out = OUTDIR / "fig_p2_3_doppler_null.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── Fig P2-4: CSI Mismatch ────────────────────────────────────────────────────
def fig4_csi_mismatch():
    """CP5 — CSI mismatch bar chart at SNR=5/10/15 dB."""
    csi_variants = {
        "Perfect CSI":    ("D6_tdlC_ds100",           "#2ECC71"),
        "Noisy (σ=0.1)":  ("D8_qpsk_tdlC_csi_noisy",  "#F39C12"),
        "Quantized 2-bit":("D8_qpsk_tdlC_csi_quantized","#E74C3C"),
        "Outdated (3-step)":("D8_qpsk_tdlC_csi_outdated","#9B59B6"),
    }
    snr_targets = [5.0, 10.0, 15.0]
    labels_snr  = ["SNR=5 dB", "SNR=10 dB", "SNR=15 dB"]

    n_snr    = len(snr_targets)
    n_csi    = len(csi_variants)
    x        = np.arange(n_snr)
    width    = 0.18
    offsets  = np.linspace(-(n_csi - 1) / 2, (n_csi - 1) / 2, n_csi) * width

    fig, ax = plt.subplots(figsize=(8, 4.5))

    for idx, (csi_label, (variant, color)) in enumerate(csi_variants.items()):
        d    = load_snr_sweep(variant, seed=2026)
        vals = [float(d[s]["accuracy"]) * 100 for s in snr_targets]
        bars = ax.bar(x + offsets[idx], vals, width,
                      label=csi_label, color=color, alpha=0.85, zorder=2)
        # value labels on bars
        for xi, v in zip(x + offsets[idx], vals):
            ax.text(xi, v + 0.3, f"{v:.1f}", ha="center",
                    fontsize=6.5, va="bottom")

    # reference horizontal line at each SNR = perfect CSI value
    ref_data = load_snr_sweep("D6_tdlC_ds100", seed=2026)

    ax.set_xticks(x)
    ax.set_xticklabels(labels_snr)
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("Fig. P2-4 — CP5: CSI Mismatch (seed=2026)\n"
                 "Reference: D6_tdlC_ds100 (perfect CSI), QPSK ρ=1, TDL-C ds=100 ns")
    ax.set_ylim(35, 88)
    ax.legend(loc="upper left", fontsize=8)
    ax.grid(axis="y", lw=0.4, ls=":", color="#AAAAAA")

    # insight annotation
    ax.text(2.42, 38,
            "Noisy CSI: +0.7 pp (regularization)\n"
            "Quantized/Outdated: identical to perfect\n"
            "(static CSI dims unaffected by distortion)",
            fontsize=7.5, color="#444444",
            bbox=dict(boxstyle="round,pad=0.4", fc="#EBF5FB",
                      ec="#2980B9", lw=0.8))

    fig.tight_layout()
    out = OUTDIR / "fig_p2_4_csi_mismatch.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── Fig P2-5: CP4 Multi-seed ──────────────────────────────────────────────────
def fig5_multiseed_cp4():
    """CP4 — grouped bars with mean±std (3 seeds) for top 3 QPSK variants."""
    variants = [
        ("D6_tdlA_ds300", "TDL-A ds=300",        "#2980B9"),
        ("D6_tdlC_ds100", "TDL-C ds=100\n(ref)", "#27AE60"),
        ("D6_tdlC_ds300", "TDL-C ds=300",         "#E74C3C"),
    ]
    seeds       = (2026, 2027, 2028)
    snr_targets = [5.0, 10.0, 15.0]
    labels_snr  = ["SNR = 5 dB", "SNR = 10 dB", "SNR = 15 dB"]

    n_snr  = len(snr_targets)
    n_var  = len(variants)
    x      = np.arange(n_snr)
    width  = 0.22
    offsets = np.linspace(-(n_var - 1) / 2, (n_var - 1) / 2, n_var) * width

    fig, ax = plt.subplots(figsize=(8.5, 4.8))

    for idx, (variant, label, color) in enumerate(variants):
        ms = load_multiseed(variant, seeds)
        means = np.array([ms[s]["acc_mean"] * 100 for s in snr_targets])
        stds  = np.array([ms[s]["acc_std"]  * 100 for s in snr_targets])

        ax.bar(x + offsets[idx], means, width, label=label,
               color=color, alpha=0.82, zorder=2)
        ax.errorbar(x + offsets[idx], means, yerr=stds,
                    fmt="none", color="#333333", capsize=4, lw=1.3, zorder=3)

        # mean value on top of bar
        for xi, m, sd in zip(x + offsets[idx], means, stds):
            ax.text(xi, m + sd + 0.5, f"{m:.1f}", ha="center",
                    fontsize=7, color=color, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(labels_snr)
    ax.set_ylabel("Accuracy (%, mean ± std, 3 seeds)")
    ax.set_title("Fig. P2-5 — CP4: Multi-seed Confidence (3 seeds: 2026/2027/2028)\n"
                 "QPSK ρ=1, N_sym=96. TDL-A ds=300 ≈ TDL-C ds=100; TDL-C ds=300 consistently lower.")
    ax.set_ylim(55, 90)
    ax.legend(loc="upper left", fontsize=8.5)
    ax.grid(axis="y", lw=0.4, ls=":", color="#AAAAAA")

    # GO/NO-GO annotation
    ax.text(0.98, 0.04,
            "GO/NO-GO (OFDM-lite):\n"
            "TDL-A ds=300 vs TDL-C ds=100 diff = 0.08%\n"
            "→ NO-GO: ranking unchanged across profiles",
            transform=ax.transAxes, ha="right", va="bottom",
            fontsize=7.5, color="#333333",
            bbox=dict(boxstyle="round,pad=0.4", fc="#FDEDEC",
                      ec="#E74C3C", lw=0.8))

    fig.tight_layout()
    out = OUTDIR / "fig_p2_5_multiseed_cp4.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    os.chdir(ROOT)
    print("Generating Paper 2 figures ...")
    fig1_channel_selectivity()
    fig2_modulation_pareto()
    fig3_doppler_null()
    fig4_csi_mismatch()
    fig5_multiseed_cp4()
    print(f"\nAll 5 figures saved to: {OUTDIR}")
