"""Unit tests for models/digital_vision_semcom.py — CP5 gate check.

Gate requirements (from checkpoints JSON):
  1. Forward pass on dummy batch [4, 3, 224, 224] produces no exception.
  2. q_indices shape [B, K].
  3. bits length = K * b  (source_bits = K * ceil(log2 M)).
  4. channel_symbols = ceil(coded_bits / m).
  5. logits shape [B, num_classes].
  6. All metrics in valid range: 0 <= ber/ier <= 1, vq_loss >= 0.

Uses simple_cnn backbone (no torchvision required) + AWGNChannel.
TDL-C test is also included for end-to-end channel integration.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
import torch

from channels.digital_channels import AWGNChannel, TR38901Rel19TDLChannel
from models.digital_vision_semcom import DigitalVisionSemCom, build_digital_model
from digital.bit_utils import bits_per_code


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

NUM_CLASSES = 8
BATCH = 4
IMG = (BATCH, 3, 224, 224)
SNR_DB = 10.0


def _awgn_model(
    top_k: int = 24,
    num_codes: int = 256,
    modulation: str = "qpsk",
    repetition: int = 1,
    use_gate: bool = True,
    use_csi: bool = False,
    grid_size: int = 7,
    train_receiver: str = "soft",
) -> DigitalVisionSemCom:
    return DigitalVisionSemCom(
        num_classes=NUM_CLASSES,
        channel=AWGNChannel(),
        backbone="simple_cnn",
        token_dim=64,           # smaller for test speed
        channel_dim=16,
        grid_size=grid_size,
        num_codes=num_codes,
        modulation=modulation,
        repetition=repetition,
        use_gate=use_gate,
        use_csi=use_csi,
        top_k=top_k,
        decoder_hidden_dim=64,
        train_receiver=train_receiver,
    )


# ─────────────────────────────────────────────────────────────────────────────
# CP5 Gate requirement 1: forward pass does not raise
# ─────────────────────────────────────────────────────────────────────────────

def test_forward_no_exception():
    torch.manual_seed(0)
    model = _awgn_model()
    image = torch.randn(*IMG)
    out = model(image, snr_db=SNR_DB)
    assert isinstance(out, dict)


def test_forward_no_gate():
    torch.manual_seed(1)
    model = _awgn_model(use_gate=False)
    image = torch.randn(*IMG)
    out = model(image, snr_db=SNR_DB)
    assert isinstance(out, dict)


# ─────────────────────────────────────────────────────────────────────────────
# CP5 Gate requirement 2: q_indices shape [B, K]
# ─────────────────────────────────────────────────────────────────────────────

def test_q_indices_shape_with_gate():
    torch.manual_seed(2)
    top_k = 24
    model = _awgn_model(top_k=top_k)
    out = model(torch.randn(*IMG), snr_db=SNR_DB)
    assert out["q_indices"].shape == (BATCH, top_k), f"q_indices: {out['q_indices'].shape}"
    assert out["q_hat_indices"].shape == (BATCH, top_k)


def test_q_indices_shape_without_gate():
    torch.manual_seed(3)
    # Without gate: K = K_total = grid_size^2
    grid_size = 7
    model = _awgn_model(use_gate=False, grid_size=grid_size)
    K_total = grid_size * grid_size   # 49
    out = model(torch.randn(*IMG), snr_db=SNR_DB)
    assert out["q_indices"].shape == (BATCH, K_total), f"q_indices: {out['q_indices'].shape}"


def test_q_indices_dtype_long():
    out = _awgn_model()(torch.randn(*IMG), snr_db=SNR_DB)
    assert out["q_indices"].dtype == torch.long
    assert out["q_hat_indices"].dtype == torch.long


def test_q_indices_in_valid_range():
    num_codes = 256
    out = _awgn_model(num_codes=num_codes)(torch.randn(*IMG), snr_db=SNR_DB)
    assert out["q_indices"].min().item() >= 0
    assert out["q_indices"].max().item() < num_codes
    assert out["q_hat_indices"].min().item() >= 0
    assert out["q_hat_indices"].max().item() < num_codes


# ─────────────────────────────────────────────────────────────────────────────
# CP5 Gate requirement 3: bits length = K * b
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("num_codes,top_k", [(256, 24), (64, 16), (128, 12)])
def test_source_bits_formula(num_codes, top_k):
    b = bits_per_code(num_codes)
    out = _awgn_model(num_codes=num_codes, top_k=top_k)(torch.randn(*IMG), snr_db=SNR_DB)
    assert out["source_bits"] == top_k * b, (
        f"source_bits={out['source_bits']}, expected={top_k * b}"
    )


@pytest.mark.parametrize("rho", [1, 2, 4])
def test_coded_bits_formula(rho):
    top_k, num_codes = 24, 256
    b = bits_per_code(num_codes)
    out = _awgn_model(top_k=top_k, num_codes=num_codes, repetition=rho)(
        torch.randn(*IMG), snr_db=SNR_DB
    )
    expected_coded = rho * top_k * b
    assert out["coded_bits"] == expected_coded, (
        f"coded_bits={out['coded_bits']}, expected={expected_coded}"
    )


# ─────────────────────────────────────────────────────────────────────────────
# CP5 Gate requirement 4: channel_symbols = ceil(coded_bits / m)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("scheme,m", [("bpsk", 1), ("qpsk", 2), ("16qam", 4)])
def test_channel_symbols_formula(scheme, m):
    top_k, num_codes, rho = 24, 256, 1
    b = bits_per_code(num_codes)
    coded_bits = rho * top_k * b
    expected_n_sym = math.ceil(coded_bits / m)
    out = _awgn_model(modulation=scheme)(torch.randn(*IMG), snr_db=SNR_DB)
    assert out["channel_symbols"] == expected_n_sym, (
        f"{scheme}: channel_symbols={out['channel_symbols']}, expected={expected_n_sym}"
    )


# ─────────────────────────────────────────────────────────────────────────────
# CP5 Gate requirement 5: logits shape [B, num_classes]
# ─────────────────────────────────────────────────────────────────────────────

def test_logits_shape():
    out = _awgn_model()(torch.randn(*IMG), snr_db=SNR_DB)
    assert out["logits"].shape == (BATCH, NUM_CLASSES), f"logits: {out['logits'].shape}"


def test_logits_no_nan():
    out = _awgn_model()(torch.randn(*IMG), snr_db=SNR_DB)
    assert not torch.isnan(out["logits"]).any(), "NaN in logits"
    assert not torch.isinf(out["logits"]).any(), "Inf in logits"


# ─────────────────────────────────────────────────────────────────────────────
# CP5 Gate requirement 6: metrics in valid range
# ─────────────────────────────────────────────────────────────────────────────

def test_ber_in_range():
    out = _awgn_model()(torch.randn(*IMG), snr_db=SNR_DB)
    ber = out["ber"].item()
    assert 0.0 <= ber <= 1.0, f"BER out of range: {ber}"


def test_ier_in_range():
    out = _awgn_model()(torch.randn(*IMG), snr_db=SNR_DB)
    ier = out["ier"].item()
    assert 0.0 <= ier <= 1.0, f"IER out of range: {ier}"


def test_vq_loss_nonneg():
    out = _awgn_model()(torch.randn(*IMG), snr_db=SNR_DB)
    assert out["vq_loss"].item() >= 0.0, f"vq_loss={out['vq_loss'].item()} < 0"


def test_gate_alpha_shape_and_range():
    top_k, grid_size = 24, 7
    K_total = grid_size ** 2
    out = _awgn_model(top_k=top_k, grid_size=grid_size)(torch.randn(*IMG), snr_db=SNR_DB)
    assert out["gate_alpha"].shape == (BATCH, K_total), f"gate_alpha: {out['gate_alpha'].shape}"
    alpha = out["gate_alpha"]
    assert alpha.min().item() >= 0.0
    assert alpha.max().item() <= 1.0


# ─────────────────────────────────────────────────────────────────────────────
# All expected dict keys are present
# ─────────────────────────────────────────────────────────────────────────────

EXPECTED_KEYS = {
    "logits", "q_indices", "q_hat_indices", "ber", "ier",
    "channel_symbols", "source_bits", "coded_bits",
    "gate_alpha", "vq_loss", "csi",
}

def test_output_dict_keys():
    out = _awgn_model()(torch.randn(*IMG), snr_db=SNR_DB)
    assert EXPECTED_KEYS.issubset(out.keys()), (
        f"Missing keys: {EXPECTED_KEYS - set(out.keys())}"
    )


def test_csi_vec_in_output():
    out = _awgn_model()(torch.randn(*IMG), snr_db=SNR_DB)
    assert "csi_vec" in out["csi"], "csi_vec not in channel output"
    assert out["csi"]["csi_vec"].shape == (BATCH, 4)


# ─────────────────────────────────────────────────────────────────────────────
# Shape log: print all intermediate shapes (CP5 deliverable)
# ─────────────────────────────────────────────────────────────────────────────

def test_shape_log(capsys):
    """Print shape of every intermediate tensor for CP5 documentation."""
    torch.manual_seed(42)
    top_k, num_codes, rho, m_str = 24, 256, 1, "qpsk"
    b = bits_per_code(num_codes)
    K_total = 7 * 7

    model = _awgn_model(top_k=top_k, num_codes=num_codes, repetition=rho, modulation=m_str)
    image = torch.randn(*IMG)
    out = model(image, snr_db=10.0)

    print("\n=== CP5 Shape Log ===")
    print(f"image:            {list(image.shape)}")
    print(f"K_total (grid):   {K_total}")
    print(f"K (top_k):        {top_k}")
    print(f"b (bits/code):    {b}  (ceil(log2({num_codes})))")
    print(f"gate_alpha:       {list(out['gate_alpha'].shape)}")
    print(f"q_indices:        {list(out['q_indices'].shape)}")
    print(f"source_bits:      {out['source_bits']}  (K*b = {top_k}*{b})")
    print(f"coded_bits:       {out['coded_bits']}  (rho*source_bits = {rho}*{top_k*b})")
    print(f"channel_symbols:  {out['channel_symbols']}  (ceil({out['coded_bits']}/2))")
    print(f"q_hat_indices:    {list(out['q_hat_indices'].shape)}")
    print(f"logits:           {list(out['logits'].shape)}")
    print(f"BER:              {out['ber'].item():.4f}")
    print(f"IER:              {out['ier'].item():.4f}")
    print(f"vq_loss:          {out['vq_loss'].item():.6f}")

    captured = capsys.readouterr()
    assert "CP5 Shape Log" in captured.out


# ─────────────────────────────────────────────────────────────────────────────
# Modulation variants
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("scheme", ["bpsk", "qpsk", "16qam"])
def test_modulation_forward(scheme):
    out = _awgn_model(modulation=scheme)(torch.randn(*IMG), snr_db=10.0)
    assert out["logits"].shape == (BATCH, NUM_CLASSES)
    assert not torch.isnan(out["logits"]).any()


# ─────────────────────────────────────────────────────────────────────────────
# Repetition variants
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("rho", [1, 2, 4])
def test_repetition_forward(rho):
    out = _awgn_model(repetition=rho)(torch.randn(*IMG), snr_db=5.0)
    assert out["logits"].shape == (BATCH, NUM_CLASSES)
    top_k, b = 24, bits_per_code(256)
    assert out["source_bits"] == top_k * b
    assert out["coded_bits"] == rho * top_k * b


# ─────────────────────────────────────────────────────────────────────────────
# Train receiver modes
# ─────────────────────────────────────────────────────────────────────────────

def test_soft_train_mode():
    model = _awgn_model(train_receiver="soft")
    model.train()
    out = model(torch.randn(*IMG), snr_db=5.0)
    # Logits should have gradient (soft path: VQ straight-through)
    assert out["logits"].requires_grad or out["vq_loss"].requires_grad


def test_hard_mode_eval():
    model = _awgn_model(train_receiver="hard")
    model.eval()
    with torch.no_grad():
        out = model(torch.randn(*IMG), snr_db=5.0)
    assert out["logits"].shape == (BATCH, NUM_CLASSES)


# ─────────────────────────────────────────────────────────────────────────────
# TDL channel integration
# ─────────────────────────────────────────────────────────────────────────────

def test_tdl_channel_forward():
    torch.manual_seed(7)
    model = DigitalVisionSemCom(
        num_classes=NUM_CLASSES,
        channel=TR38901Rel19TDLChannel(profile="TDL-C", delay_spread_ns=100.0),
        backbone="simple_cnn",
        token_dim=64,
        channel_dim=16,
        top_k=24,
        num_codes=256,
        modulation="qpsk",
        decoder_hidden_dim=64,
    )
    out = model(torch.randn(*IMG), snr_db=10.0)
    assert out["logits"].shape == (BATCH, NUM_CLASSES)
    assert out["q_indices"].shape == (BATCH, 24)
    # TDL CSI vector has 4 dims
    assert out["csi"]["csi_vec"].shape == (BATCH, 4)
    # TDL rms_delay_norm should be non-zero
    assert out["csi"]["csi_vec"][:, 0].mean().item() > 0.0


# ─────────────────────────────────────────────────────────────────────────────
# Factory function
# ─────────────────────────────────────────────────────────────────────────────

def test_build_digital_model_factory():
    cfg = {
        "model": {
            "backbone": "simple_cnn",
            "token_dim": 64,
            "channel_dim": 16,
            "grid_size": 7,
            "num_codes": 256,
            "modulation": "qpsk",
            "repetition": 1,
            "top_k": 24,
            "decoder_hidden_dim": 64,
            "gate": {"enabled": True, "use_csi": False},
        },
        "channel": {"csi_dim": 4},
    }
    model = build_digital_model(cfg, num_classes=NUM_CLASSES, channel=AWGNChannel())
    assert isinstance(model, DigitalVisionSemCom)
    out = model(torch.randn(*IMG), snr_db=10.0)
    assert out["logits"].shape == (BATCH, NUM_CLASSES)


# ─────────────────────────────────────────────────────────────────────────────
# High-SNR sanity: noiseless AWGN => all indices recovered correctly
# ─────────────────────────────────────────────────────────────────────────────

def test_high_snr_low_ier():
    """At SNR=40 dB AWGN, IER should be essentially 0 for simple_cnn."""
    torch.manual_seed(99)
    model = _awgn_model(use_gate=False)
    model.eval()
    with torch.no_grad():
        out = model(torch.randn(BATCH, 3, 224, 224), snr_db=40.0)
    ier = out["ier"].item()
    assert ier == 0.0, f"At SNR=40 dB AWGN, IER should be 0, got {ier:.4f}"
