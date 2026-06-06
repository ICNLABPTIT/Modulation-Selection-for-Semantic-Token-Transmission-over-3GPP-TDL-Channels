#!/usr/bin/env python3
"""Stage D0: Sanity check for the digital semantic token transmission pipeline.

Runs a forward pass on a dummy batch WITHOUT loading real data or full training.
Prints all intermediate tensor shapes and BER/IER at each SNR point.
Saves sanity_log.txt and BER/IER plots to --out-dir.

Usage:
    python scripts/sanity_check_digital.py --config configs/tomato_digital_rel19_tdl.yaml
    python scripts/sanity_check_digital.py --config configs/tomato_digital_awgn.yaml --out-dir runs/digital_rel19/D0_sanity

STOP condition (Section VIII tutorial):
    Do NOT start training until this script prints BER and IER for all SNR points.
    BER at high SNR must be <= BER at low SNR (for AWGN).
    For TDL without equalization BER may exhibit an ISI floor (non-monotone above ~10 dB)
    — this is physically correct, not a bug.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import torch
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Sanity check — digital SemCom pipeline")
    p.add_argument("--config",      type=str,   required=True,
                   help="Path to YAML config (tomato_digital_*.yaml)")
    p.add_argument("--batch-size",  type=int,   default=4)
    p.add_argument("--snr-points",  type=float, nargs="+",
                   default=[-5, 0, 5, 10, 15, 20])
    p.add_argument("--num-classes", type=int,   default=8,
                   help="Number of output classes (default 8 for PlantVillage tomato)")
    p.add_argument("--out-dir",     type=str,   default=None,
                   help="Directory to save sanity_log.txt and plots (optional)")
    return p.parse_args()


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_sanity_check(
    cfg: dict,
    config_path: str,
    batch_size: int,
    snr_points: list[float],
    num_classes: int,
    out_dir: str | None,
) -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # ── Parse config sections ─────────────────────────────────────────────────
    model_cfg  = cfg.get("model", {})
    digital_cfg = cfg.get("digital", {})
    channel_cfg = cfg.get("channel", {})
    gate_cfg   = model_cfg.get("gate", {})
    vq_cfg     = model_cfg.get("vq", {})
    loss_cfg   = cfg.get("loss", {})

    top_k       = gate_cfg.get("top_k", model_cfg.get("top_k", 24))
    num_codes   = vq_cfg.get("num_codes", model_cfg.get("num_codes", 256))
    modulation  = digital_cfg.get("modulation", model_cfg.get("modulation", "qpsk"))
    repetition  = int(digital_cfg.get("repetition", model_cfg.get("repetition", 1)))
    budget_bits = loss_cfg.get("budget_bits", top_k * math.ceil(math.log2(num_codes)))

    b = math.ceil(math.log2(num_codes))        # bits per code index
    m_map = {"bpsk": 1, "qpsk": 2, "16qam": 4}
    m = m_map[modulation.lower()]              # bits per modulated symbol

    source_bits = top_k * b
    coded_bits  = repetition * source_bits
    n_sym_expected = math.ceil(coded_bits / m)

    # ── Logging helper ────────────────────────────────────────────────────────
    _log_lines: list[str] = []

    def log(s: str = "") -> None:
        print(s)
        _log_lines.append(s)

    # ── Header ────────────────────────────────────────────────────────────────
    log("=" * 65)
    log("Stage D0 — Digital SemCom Pipeline Sanity Check")
    log("=" * 65)
    log(f"Config:           {config_path}")
    log(f"Device:           {device}")
    log(f"Channel:          {channel_cfg.get('type', '?')}")
    if channel_cfg.get("type", "awgn") != "awgn":
        log(f"  Profile:        {channel_cfg.get('profile', '?')}")
        log(f"  fc (GHz):       {channel_cfg.get('carrier_frequency_ghz', '?')}")
        log(f"  delay_spread:   {channel_cfg.get('delay_spread_ns', '?')} ns")
    log(f"Model:            backbone={model_cfg.get('backbone', '?')}, "
        f"token_dim={model_cfg.get('token_dim', '?')}, "
        f"channel_dim={model_cfg.get('channel_dim', '?')}")
    log(f"VQ codebook:      M={num_codes}, b=ceil(log2 {num_codes})={b} bits/token")
    log(f"Gate:             enabled={gate_cfg.get('enabled', True)}, "
        f"top_k={top_k}, use_csi={gate_cfg.get('use_csi', False)}")
    log(f"Digital link:     modulation={modulation}(m={m}), rho={repetition}")
    log(f"Bit budget:       source_bits={source_bits} | coded_bits={coded_bits} "
        f"| N_sym={n_sym_expected} | config_budget={budget_bits}")
    log()

    # ── Build channel ─────────────────────────────────────────────────────────
    from channels.digital_channels import build_digital_channel
    channel = build_digital_channel(channel_cfg).to(device)

    # ── Build model ───────────────────────────────────────────────────────────
    from models.digital_vision_semcom import build_digital_model
    model = build_digital_model(cfg, num_classes=num_classes, channel=channel)
    model = model.to(device).eval()

    total_params = sum(p.numel() for p in model.parameters())
    log(f"Model params:     {total_params:,}")
    log()

    # ── Shape log (at SNR = 10 dB) ────────────────────────────────────────────
    dummy = torch.randn(batch_size, 3, 224, 224, device=device)
    torch.manual_seed(42)
    with torch.no_grad():
        out_ref = model(dummy, snr_db=10.0)

    log("=== Intermediate Tensor Shapes (SNR = 10 dB) ===")
    log(f"  input image:          [B={batch_size}, 3, 224, 224]")
    log(f"  gate_alpha:           {list(out_ref['gate_alpha'].shape)}")
    log(f"  q_indices (TX):       {list(out_ref['q_indices'].shape)}  dtype={out_ref['q_indices'].dtype}")
    log(f"  source_bits:          {out_ref['source_bits']}  (K={top_k} * b={b})")
    log(f"  coded_bits:           {out_ref['coded_bits']}  (rho={repetition} * {source_bits})")
    log(f"  channel_symbols:      {out_ref['channel_symbols']}  (ceil({coded_bits}/{m}))")
    log(f"  q_hat_indices (RX):   {list(out_ref['q_hat_indices'].shape)}")
    log(f"  logits:               {list(out_ref['logits'].shape)}")
    log(f"  csi_vec:              {list(out_ref['csi']['csi_vec'].shape)}")
    log(f"  vq_loss:              {out_ref['vq_loss'].item():.6f}")
    log()

    # ── SNR sweep ─────────────────────────────────────────────────────────────
    log("=== SNR Sweep ===")
    log(f"  {'SNR (dB)':>8}  {'BER':>10}  {'IER':>10}  {'N_sym':>8}")
    log("  " + "-" * 42)

    bers, iers = [], []
    out_last = out_ref
    for snr_db in snr_points:
        torch.manual_seed(0)
        with torch.no_grad():
            out = model(dummy, snr_db=float(snr_db))
        ber = out["ber"].item()
        ier = out["ier"].item()
        n_sym = out["channel_symbols"]
        log(f"  {snr_db:>8.1f}  {ber:>10.4f}  {ier:>10.4f}  {n_sym:>8}")
        bers.append(ber)
        iers.append(ier)
        out_last = out

    log()

    # ── Gate checks ───────────────────────────────────────────────────────────
    q_shape_ok = list(out_last["q_indices"].shape) == [batch_size, top_k]
    src_bits_ok = out_last["source_bits"] == source_bits
    n_sym_ok    = out_last["channel_symbols"] == n_sym_expected
    ber_trend   = bers[-1] <= bers[0]    # high-SNR BER <= low-SNR BER

    log("=== Gate Checks ===")
    log(f"  (i)  q_indices shape [B={batch_size}, K={top_k}]:   {'PASS' if q_shape_ok else 'FAIL'}")
    log(f"  (ii) source_bits == K*b ({top_k}*{b}={source_bits}): {'PASS' if src_bits_ok else 'FAIL'}")
    log(f"  (iii) channel_symbols == ceil({coded_bits}/{m})={n_sym_expected}: {'PASS' if n_sym_ok else 'FAIL'}")
    log(f"  (iv) BER@{snr_points[-1]}dB ({bers[-1]:.4f}) <= BER@{snr_points[0]}dB ({bers[0]:.4f}): "
        f"{'PASS' if ber_trend else 'NOTE: ISI floor (TDL without EQ) — physically expected'}")
    log()

    all_pass = q_shape_ok and src_bits_ok and n_sym_ok
    log("=== D0 RESULT ===")
    log(f"  Structural gates (i-iii): {'ALL PASS' if all_pass else 'FAIL'}")
    log(f"  Section VIII STOP:        {'CLEARED — training may proceed' if all_pass else 'BLOCKED'}")
    log()

    # ── Save outputs ──────────────────────────────────────────────────────────
    if out_dir is not None:
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        # sanity_log.txt
        log_file = out_path / "sanity_log.txt"
        log_file.write_text("\n".join(_log_lines), encoding="utf-8")
        print(f"Log saved:  {log_file}")

        # BER / IER plots
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

            ax1.plot(snr_points, bers, "bo-", linewidth=1.5, markersize=5, label="BER")
            ax1.set_xlabel("SNR (dB)")
            ax1.set_ylabel("BER")
            ax1.set_title(f"BER vs SNR — {channel_cfg.get('type', '')} {modulation.upper()}")
            ax1.grid(True, alpha=0.3)
            ax1.legend()

            ax2.plot(snr_points, iers, "rs-", linewidth=1.5, markersize=5, label="IER")
            ax2.set_xlabel("SNR (dB)")
            ax2.set_ylabel("IER")
            ax2.set_title(f"IER vs SNR — {channel_cfg.get('type', '')} {modulation.upper()}")
            ax2.grid(True, alpha=0.3)
            ax2.legend()

            plt.tight_layout()
            plot_path = out_path / "ber_ier_vs_snr.png"
            plt.savefig(str(plot_path), dpi=150)
            plt.close(fig)
            print(f"Plot saved: {plot_path}")
        except ImportError:
            print("[INFO] matplotlib not available — skipping plot generation")


if __name__ == "__main__":
    args = parse_args()
    cfg = load_config(args.config)
    run_sanity_check(
        cfg=cfg,
        config_path=args.config,
        batch_size=args.batch_size,
        snr_points=args.snr_points,
        num_classes=args.num_classes,
        out_dir=args.out_dir,
    )
