#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate 5 report figures from multi-seed summary CSVs.

Figures:
  fig_r1_gate_ablation.png  — D3 gate ablation accuracy ± std vs SNR
  fig_r2_paired_gain.png    — D3_E − D3_D paired gain (acc + F1) vs SNR
  fig_r3_baseline.png       — D1 AWGN / D2 TDL-C / D3_E accuracy comparison
  fig_r4_codebook.png       — D5 codebook: F1 vs M at SNR={5,10,15}
  fig_r5_pareto.png         — D4 Pareto: N_sym vs accuracy at SNR={5,10}

Usage (from project root):
    python scripts/gen_figures_report.py
Output: log/figures/fig_r*.png
"""

import os
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# ── paths ────────────────────────────────────────────────────────────────────
ROOT    = Path(__file__).parent.parent
SUMDIR  = ROOT / "runs" / "digital_rel19_multiseed" / "_summary"
OUTDIR  = ROOT / "log" / "figures"
OUTDIR.mkdir(parents=True, exist_ok=True)

# ── style ─────────────────────────────────────────────────────────────────────
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "legend.frameon": True,
    "legend.framealpha": 0.85,
    "legend.fontsize": 8,
    "figure.dpi": 150,
})

SNR_GRID = [-5, 0, 5, 10, 15, 20]

# ── helper ───────────────────────────────────────────────────────────────────
def load_mean_std(variant_name):
    """Return dict snr -> (acc_mean, acc_std, f1_mean, f1_std)."""
    path = SUMDIR / f"{variant_name}_mean_std.csv"
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            snr = float(row["snr_db"])
            out[snr] = {
                "acc_mean": float(row["accuracy_mean"]),
                "acc_std":  float(row["accuracy_std"]),
                "f1_mean":  float(row["macro_f1_mean"]),
                "f1_std":   float(row["macro_f1_std"]),
            }
    return out


def load_paired(a, b):
    """Return dict (metric, snr) -> (gain_mean, gain_std, all_positive)."""
    path = SUMDIR / f"paired_{a}_minus_{b}.csv"
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            metric = row["metric"]
            snr    = float(row["snr_db"])
            out[(metric, snr)] = {
                "gain_mean":   float(row["gain_mean"]),
                "gain_std":    float(row["gain_std"]),
                "all_positive": row["all_positive"].strip().lower() == "true",
            }
    return out


def snr_arrays(data, snrs=SNR_GRID):
    acc_m  = [data[s]["acc_mean"] for s in snrs]
    acc_s  = [data[s]["acc_std"]  for s in snrs]
    f1_m   = [data[s]["f1_mean"]  for s in snrs]
    f1_s   = [data[s]["f1_std"]   for s in snrs]
    return np.array(acc_m), np.array(acc_s), np.array(f1_m), np.array(f1_s)


# ── Figure 1: D3 Gate Ablation ───────────────────────────────────────────────
def fig1_gate_ablation():
    variants = {
        "D3_C_tdl_no_gate":    ("No gate, no CSI", "#E07B54", "--"),
        "D3_D_tdl_gate_no_csi":("Gate, no CSI",    "#5B85C8", "-.", ),
        "D3_E_tdl_gate_csi":   ("Gate + CSI (ours)","#3A9E5F", "-",  ),
    }
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    snrs = np.array(SNR_GRID)
    for vname, (label, color, ls) in variants.items():
        d = load_mean_std(vname)
        am, as_, _, _ = snr_arrays(d)
        ax.plot(snrs, am, ls=ls, color=color, lw=1.8, marker="o", ms=4.5, label=label)
        ax.fill_between(snrs, am - as_, am + as_, color=color, alpha=0.15)

    ax.set_xlabel("SNR (dB)")
    ax.set_ylabel("Accuracy (mean ± std, 3 seeds)")
    ax.set_title("Fig. R1 — D3 Gate Ablation: Accuracy vs SNR\n"
                 "TDL-C channel, QPSK ρ=1, seed={2026,2027,2028}")
    ax.set_xlim(-6, 21)
    ax.set_xticks(SNR_GRID)
    ax.set_ylim(0.25, 0.85)
    ax.legend(loc="lower right")
    ax.grid(axis="y", lw=0.4, ls=":", color="#AAAAAA")
    fig.tight_layout()
    out = OUTDIR / "fig_r1_gate_ablation.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── Figure 2: D3_E - D3_D Paired Gain ────────────────────────────────────────
def fig2_paired_gain():
    data = load_paired("D3_E_tdl_gate_csi", "D3_D_tdl_gate_no_csi")
    snrs = np.array(SNR_GRID)

    acc_gm = np.array([data[("accuracy", s)]["gain_mean"] for s in SNR_GRID])
    acc_gs = np.array([data[("accuracy", s)]["gain_std"]  for s in SNR_GRID])
    f1_gm  = np.array([data[("macro_f1", s)]["gain_mean"] for s in SNR_GRID])
    f1_gs  = np.array([data[("macro_f1", s)]["gain_std"]  for s in SNR_GRID])

    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.0), sharey=False)

    for ax, gm, gs, metric, color in [
        (axes[0], acc_gm, acc_gs, "Accuracy", "#3A9E5F"),
        (axes[1], f1_gm,  f1_gs,  "Macro-F1", "#5B85C8"),
    ]:
        bars = ax.bar(snrs, gm, width=3.0, color=[
            color if v >= 0 else "#E07B54" for v in gm
        ], alpha=0.8, zorder=2)
        ax.errorbar(snrs, gm, yerr=gs, fmt="none", color="#333333",
                    capsize=4, lw=1.2, zorder=3)
        ax.axhline(0, color="#333333", lw=0.8, ls="-")
        ax.set_xlabel("SNR (dB)")
        ax.set_ylabel(f"Gain Δ {metric}  (D3_E − D3_D)")
        ax.set_title(f"D3_E − D3_D  Δ{metric}")
        ax.set_xticks(SNR_GRID)
        ax.grid(axis="y", lw=0.4, ls=":", color="#AAAAAA")
        # annotate positive/negative
        for snr, v in zip(snrs, gm):
            if abs(v) > 0.003:
                ax.text(snr, v + (0.004 if v >= 0 else -0.006),
                        f"{v:+.3f}", ha="center", fontsize=7)

    fig.suptitle("Fig. R2 — Paired Gain: CSI-Gating vs No-CSI Gate (D3_E − D3_D)\n"
                 "Positive = CSI gate helps; sign varies by SNR → MODERATE claim",
                 fontsize=9.5, y=1.01)
    fig.tight_layout()
    out = OUTDIR / "fig_r2_paired_gain.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── Figure 3: Baseline Comparison D1/D2/D3_E ─────────────────────────────────
def fig3_baseline():
    variants = {
        "D1_awgn":            ("D1 AWGN (no channel)",      "#9B59B6", ":",  "^"),
        "D2_tdl_relC":        ("D2 TDL-C (no CSI gate)",    "#E07B54", "--", "s"),
        "D3_E_tdl_gate_csi":  ("D3_E TDL-C + Gate + CSI",  "#3A9E5F", "-",  "o"),
    }
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    snrs = np.array(SNR_GRID)

    for ax, metric, ylabel in [
        (axes[0], "acc", "Accuracy"),
        (axes[1], "f1",  "Macro-F1"),
    ]:
        for vname, (label, color, ls, mk) in variants.items():
            d = load_mean_std(vname)
            am, as_, f1m, f1s = snr_arrays(d)
            vals = am if metric == "acc" else f1m
            stds = as_ if metric == "acc" else f1s
            ax.plot(snrs, vals, ls=ls, color=color, lw=1.8,
                    marker=mk, ms=4.5, label=label)
            ax.fill_between(snrs, vals - stds, vals + stds, color=color, alpha=0.12)
        ax.set_xlabel("SNR (dB)")
        ax.set_ylabel(f"{ylabel} (mean ± std)")
        ax.set_title(f"{ylabel} vs SNR")
        ax.set_xticks(SNR_GRID)
        ax.set_xlim(-6, 21)
        ax.set_ylim(0.18, 0.85)
        ax.legend(loc="lower right", fontsize=7.5)
        ax.grid(axis="y", lw=0.4, ls=":", color="#AAAAAA")

    fig.suptitle("Fig. R3 — Baseline Comparison: D1 AWGN / D2 TDL-C / D3_E TDL-C+CSI\n"
                 "seed={2026,2027,2028}", fontsize=9.5)
    fig.tight_layout()
    out = OUTDIR / "fig_r3_baseline.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── Figure 4: D5 Codebook Ablation ───────────────────────────────────────────
def fig4_codebook():
    # M=256 uses D1_awgn as reference (same config, AWGN, no CSI)
    codebook = {
        64:  "D5_M64",
        128: "D5_M128",
        256: "D1_awgn",   # reference; same arch/channel as D5_M256
        512: "D5_M512",
    }
    # B_src = K * log2(M) with K=24
    b_src = {64: 144, 128: 168, 256: 192, 512: 216}
    snr_targets = [5, 10, 15]
    colors_snr = {5: "#5B85C8", 10: "#3A9E5F", 15: "#E07B54"}

    Ms = [64, 128, 256, 512]
    x  = np.arange(len(Ms))
    width = 0.22

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))

    for ax, metric, ylabel in [
        (axes[0], "acc", "Accuracy"),
        (axes[1], "f1",  "Macro-F1"),
    ]:
        for i, snr_t in enumerate(snr_targets):
            vals = []
            stds = []
            for M in Ms:
                d = load_mean_std(codebook[M])
                v = d[float(snr_t)]
                vals.append(v["acc_mean"] if metric == "acc" else v["f1_mean"])
                stds.append(v["acc_std"]  if metric == "acc" else v["f1_std"])
            offset = (i - 1) * width
            bars = ax.bar(x + offset, vals, width, label=f"SNR={snr_t} dB",
                          color=colors_snr[snr_t], alpha=0.85, zorder=2)
            ax.errorbar(x + offset, vals, yerr=stds, fmt="none",
                        color="#333333", capsize=3, lw=1.0, zorder=3)

        ax.set_xticks(x)
        ax.set_xticklabels([f"M={M}\n(B={b_src[M]}b)" for M in Ms])
        ax.set_xlabel("Codebook size M  (B_src = K·log₂M bits, K=24)")
        ax.set_ylabel(ylabel)
        ax.set_title(f"D5 Codebook Ablation — {ylabel}")
        ax.set_ylim(0.55, 0.88)
        ax.legend(loc="lower right", fontsize=8)
        ax.grid(axis="y", lw=0.4, ls=":", color="#AAAAAA")
        # mark M=256 (reference)
        ax.axvline(x=2, color="#999999", lw=0.8, ls="--", zorder=0)
        ax.text(2, 0.56, "D3_E ref\n(M=256)", ha="center", fontsize=6.5,
                color="#777777")

    fig.suptitle("Fig. R4 — D5 Codebook Ablation: M∈{64,128,256,512} × SNR\n"
                 "AWGN channel, seed={2026,2027,2028}", fontsize=9.5)
    fig.tight_layout()
    out = OUTDIR / "fig_r4_codebook.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── Figure 5: D4 Pareto (N_sym vs Accuracy) ──────────────────────────────────
def fig5_pareto():
    # (variant_name, N_sym, label, modulation, rho)
    pareto_variants = [
        ("D4_16qam_rho1",    48,  "16QAM ρ=1",  "#FF6B6B",  "^"),
        ("D4_16qam_rho2",    96,  "16QAM ρ=2",  "#FF6B6B",  "s"),
        ("D3_E_tdl_gate_csi",96,  "QPSK ρ=1\n(ref D3_E)", "#3A9E5F", "o"),
        ("D4_16qam_rho4",   192,  "16QAM ρ=4",  "#FF6B6B",  "D"),
        ("D4_bpsk_rho1",    192,  "BPSK ρ=1",   "#5B85C8",  "^"),
        ("D4_qpsk_rho2",    192,  "QPSK ρ=2",   "#E07B54",  "s"),
        ("D4_bpsk_rho2",    384,  "BPSK ρ=2",   "#5B85C8",  "s"),
        ("D4_qpsk_rho4",    384,  "QPSK ρ=4",   "#E07B54",  "D"),
        ("D4_bpsk_rho4",    768,  "BPSK ρ=4",   "#5B85C8",  "D"),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    for ax, snr_t, title_snr in [
        (axes[0], 5,  "SNR = 5 dB"),
        (axes[1], 10, "SNR = 10 dB"),
    ]:
        seen_colors = {}
        for vname, nsym, label, color, mk in pareto_variants:
            d  = load_mean_std(vname)
            am = d[float(snr_t)]["acc_mean"]
            as_ = d[float(snr_t)]["acc_std"]
            is_ref = "D3_E" in vname
            ms = 10 if is_ref else 7
            zord = 5 if is_ref else 3
            ax.errorbar(nsym, am, yerr=as_, fmt=mk, color=color,
                        markersize=ms, capsize=4, lw=1.2, zorder=zord,
                        label=label if label not in seen_colors else "")
            seen_colors[label] = True
            # label reference
            if is_ref:
                ax.annotate(label.split("\n")[0],
                            xy=(nsym, am), xytext=(nsym + 15, am + 0.01),
                            fontsize=7, color=color,
                            arrowprops=dict(arrowstyle="-", lw=0.6, color="#888888"))

        ax.set_xlabel("Channel symbols N_sym  (overhead)")
        ax.set_ylabel("Accuracy  (mean ± std, 3 seeds)")
        ax.set_title(f"D4 Pareto — {title_snr}")
        ax.set_xlim(20, 830)
        ax.set_xscale("log")
        ax.set_xticks([48, 96, 192, 384, 768])
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_ylim(0.60, 0.85)
        ax.grid(lw=0.4, ls=":", color="#AAAAAA")

        # all legend items (deduplicated)
        handles, labels_leg = ax.get_legend_handles_labels()
        ax.legend(handles, labels_leg, loc="lower right", fontsize=7, ncol=1)

    fig.suptitle("Fig. R5 — D4 Pareto: N_sym (overhead) vs Accuracy\n"
                 "BPSK/QPSK/16QAM × ρ∈{1,2,4}, TDL-C, seed={2026,2027,2028}",
                 fontsize=9.5)
    fig.tight_layout()
    out = OUTDIR / "fig_r5_pareto.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  [OK] {out.name}")


# ── main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # change to project root so relative paths work
    os.chdir(ROOT)
    print("Generating report figures ...")
    fig1_gate_ablation()
    fig2_paired_gain()
    fig3_baseline()
    fig4_codebook()
    fig5_pareto()
    print(f"\nAll figures saved to: {OUTDIR}")
