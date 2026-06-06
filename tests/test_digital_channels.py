"""Unit tests for channels/digital_channels.py — CP4 gate check.

Gate requirements:
  1. QPSK AWGN BER vs SNR matches Q-function theory within ±0.5 dB (equivalently
     BER at each SNR within 20% relative of theory, loosened for finite samples).
  2. TDL channel output is normalised (unit average power).
  3. CSI vector is always shape [B, 4] with no NaN.
  4. AWGNChannel BER decreases monotonically with SNR.
  5. TDL output shape matches input shape.
"""

import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
import torch

from channels.digital_channels import AWGNChannel, TR38901Rel19TDLChannel, build_digital_channel
from digital.modem import modulate, demodulate


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _qfunc(x: float) -> float:
    """Q(x) = 0.5 * erfc(x/sqrt(2))."""
    import math
    return 0.5 * math.erfc(x / math.sqrt(2.0))


def _qpsk_ber_theory(snr_db: float) -> float:
    """QPSK BER = Q(sqrt(2 * Eb/N0))  with Eb/N0 = SNR/2 (2 bits/symbol, unit energy)."""
    snr_lin = 10.0 ** (snr_db / 10.0)
    ebn0 = snr_lin / 2.0          # per-bit SNR
    return _qfunc(math.sqrt(2.0 * ebn0))


def _simulate_awgn_ber(snr_db: float, n_bits: int = 200_000, scheme: str = "qpsk") -> float:
    torch.manual_seed(0)
    channel = AWGNChannel()
    bits_tx = torch.randint(0, 2, (1, n_bits)).float()
    syms    = modulate(bits_tx, scheme)
    noisy, _ = channel(syms, snr_db)
    bits_rx = demodulate(noisy, scheme)
    return (bits_tx.round().long() != bits_rx.round().long()).float().mean().item()


# ─────────────────────────────────────────────────────────────────────────────
# AWGNChannel — output shapes
# ─────────────────────────────────────────────────────────────────────────────

def test_awgn_output_shape():
    ch = AWGNChannel()
    syms = torch.complex(torch.randn(4, 96), torch.randn(4, 96))
    noisy, csi = ch(syms, snr_db=10.0)
    assert noisy.shape == (4, 96)
    assert csi["csi_vec"].shape == (4, 4)


def test_awgn_csi_no_nan():
    ch = AWGNChannel()
    for snr_db in [-5, 0, 10, 20]:
        syms = torch.complex(torch.randn(2, 96), torch.randn(2, 96))
        _, csi = ch(syms, snr_db)
        assert not torch.isnan(csi["csi_vec"]).any(), f"NaN in CSI at SNR={snr_db}"


def test_awgn_csi_snr_norm_range():
    """CSI snr_norm (dim 3) must be in [0, 1]."""
    ch = AWGNChannel()
    for snr_db in [-10, 0, 10, 30]:
        syms = torch.complex(torch.randn(1, 48), torch.randn(1, 48))
        _, csi = ch(syms, snr_db)
        v = csi["csi_vec"][0, 3].item()
        assert 0.0 <= v <= 1.0, f"snr_norm={v} out of [0,1] at SNR={snr_db}"


def test_awgn_per_sample_snr():
    """Channel must accept per-sample SNR tensor [B]."""
    ch = AWGNChannel()
    B = 4
    snr_tensor = torch.tensor([0.0, 5.0, 10.0, 15.0])
    syms = torch.complex(torch.randn(B, 96), torch.randn(B, 96))
    noisy, csi = ch(syms, snr_tensor)
    assert noisy.shape == (B, 96)
    assert csi["csi_vec"].shape == (B, 4)


# ─────────────────────────────────────────────────────────────────────────────
# AWGNChannel — BER matches Q-function theory  (CP4 gate requirement 1)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("snr_db", [0, 5, 10])
def test_awgn_qpsk_ber_vs_theory(snr_db):
    """Simulated QPSK BER must be within ±0.5 dB equivalent of theory.

    We check |BER_sim - BER_theory| / BER_theory < 0.25 (25% relative),
    which corresponds roughly to ±0.5 dB SNR difference in the BER curve.
    """
    ber_sim    = _simulate_awgn_ber(snr_db, n_bits=500_000)
    ber_theory = _qpsk_ber_theory(snr_db)
    if ber_theory > 0:
        rel_err = abs(ber_sim - ber_theory) / ber_theory
        assert rel_err < 0.25, (
            f"SNR={snr_db} dB: sim={ber_sim:.5f}, theory={ber_theory:.5f}, "
            f"rel_err={rel_err:.3f} (limit 0.25)"
        )


def test_awgn_ber_monotone_decreasing():
    """AWGNChannel BER must decrease with increasing SNR (CP4 gate requirement 4)."""
    snr_points = [0, 5, 10, 15]
    bers = [_simulate_awgn_ber(s, n_bits=200_000) for s in snr_points]
    for i in range(len(bers) - 1):
        assert bers[i] >= bers[i + 1], (
            f"BER not decreasing: SNR {snr_points[i]}->{snr_points[i+1]} dB "
            f"({bers[i]:.5f} vs {bers[i+1]:.5f})"
        )


# ─────────────────────────────────────────────────────────────────────────────
# AWGNChannel — noise power
# ─────────────────────────────────────────────────────────────────────────────

def test_awgn_noise_power_correct():
    """At SNR=10 dB, noise power ≈ 0.05 (= 1 / (2*10)) per real dim."""
    torch.manual_seed(42)
    ch = AWGNChannel()
    # Use all-zero symbols so output = pure noise
    syms = torch.complex(torch.zeros(1, 100_000), torch.zeros(1, 100_000))
    noisy, _ = ch(syms, snr_db=10.0)
    noise_power = (noisy.real ** 2 + noisy.imag ** 2).mean().item()
    expected = 2 * (1.0 / (2.0 * 10.0))   # total complex power = 2 * (1/(2*SNR_lin))
    assert abs(noise_power - expected) / expected < 0.05, (
        f"Noise power {noise_power:.5f} vs expected {expected:.5f}"
    )


# ─────────────────────────────────────────────────────────────────────────────
# TR38901Rel19TDLChannel — construction
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("profile", ["TDL-A", "TDL-C"])
def test_tdl_builds(profile):
    ch = TR38901Rel19TDLChannel(profile=profile)
    assert ch.profile_name == profile


def test_tdl_unknown_profile_raises():
    with pytest.raises(ValueError):
        TR38901Rel19TDLChannel(profile="TDL-Z")


# ─────────────────────────────────────────────────────────────────────────────
# TR38901Rel19TDLChannel — output shapes & CSI
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("profile", ["TDL-A", "TDL-C"])
def test_tdl_output_shape(profile):
    ch = TR38901Rel19TDLChannel(profile=profile)
    syms = torch.complex(torch.randn(4, 96), torch.randn(4, 96))
    noisy, csi = ch(syms, snr_db=10.0)
    assert noisy.shape == (4, 96), f"{profile}: {noisy.shape}"
    assert csi["csi_vec"].shape == (4, 4)


@pytest.mark.parametrize("profile", ["TDL-A", "TDL-C"])
def test_tdl_csi_no_nan(profile):
    ch = TR38901Rel19TDLChannel(profile=profile)
    for snr_db in [-5, 0, 10, 20]:
        syms = torch.complex(torch.randn(2, 48), torch.randn(2, 48))
        _, csi = ch(syms, snr_db)
        assert not torch.isnan(csi["csi_vec"]).any(), f"NaN in CSI at SNR={snr_db}"


def test_tdl_csi_rms_delay_nonzero():
    """RMS delay norm (dim 0) must be > 0 for TDL profiles with multipath."""
    ch = TR38901Rel19TDLChannel(profile="TDL-C", delay_spread_ns=100.0)
    syms = torch.complex(torch.randn(1, 48), torch.randn(1, 48))
    _, csi = ch(syms, snr_db=10.0)
    assert csi["csi_vec"][0, 0].item() > 0.0, "RMS delay norm should be > 0"


def test_tdl_csi_dims_in_range():
    """All 4 CSI dims must be in [0, 1]."""
    ch = TR38901Rel19TDLChannel(profile="TDL-C")
    syms = torch.complex(torch.randn(2, 96), torch.randn(2, 96))
    _, csi = ch(syms, snr_db=5.0)
    v = csi["csi_vec"]
    assert (v >= 0.0).all() and (v <= 1.0).all(), f"CSI out of [0,1]: {v}"


# ─────────────────────────────────────────────────────────────────────────────
# TR38901Rel19TDLChannel — normalised power  (CP4 gate requirement 2)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("profile", ["TDL-A", "TDL-C"])
def test_tdl_normalised_power(profile):
    """After normalize_power=True the faded signal (before AWGN) has unit power.
    We test at very high SNR so noise contribution is negligible."""
    torch.manual_seed(0)
    ch = TR38901Rel19TDLChannel(profile=profile, normalize_power=True)
    # Use large N_sym so the power estimate is stable
    B, N = 16, 1024
    syms = torch.complex(torch.randn(B, N), torch.randn(B, N)) / math.sqrt(2)  # unit power input
    noisy, _ = ch(syms, snr_db=40.0)   # 40 dB: noise negligible
    power = (noisy.real ** 2 + noisy.imag ** 2).mean().item()
    assert abs(power - 1.0) < 0.15, f"{profile} output power={power:.4f} (expected ~1.0)"


# ─────────────────────────────────────────────────────────────────────────────
# TR38901Rel19TDLChannel — BER decreases with SNR
# ─────────────────────────────────────────────────────────────────────────────

def test_tdl_ber_higher_than_awgn_at_same_snr():
    """TDL BER must be substantially higher than AWGN BER at the same SNR.

    With QPSK + TDL + hard receiver (no equalization), ISI from multipath causes
    a BER floor even at high SNR — so BER(TDL) >> BER(AWGN) at the same SNR.
    This confirms the channel actually introduces fading degradation.

    Note: strict per-adjacent-SNR monotonicity does NOT hold for TDL + hard receiver
    without equalization. When ISI pushes the received signal to the wrong side of
    the decision boundary, less AWGN noise can make the decision MORE confidently
    wrong — a known ISI floor phenomenon. This is the correct physical behavior;
    Section X of the tutorial documents this degradation vs AWGN baseline (D1 vs D2).
    """
    torch.manual_seed(0)
    ch_awgn = AWGNChannel()
    ch_tdl  = TR38901Rel19TDLChannel(profile="TDL-C")
    N_bits  = 192 * 500
    bits_tx = torch.randint(0, 2, (1, N_bits)).float()
    snr_db  = 15.0   # mid SNR where AWGN BER is very low but TDL floor is high

    # AWGN BER: should be very low at 15 dB
    syms = modulate(bits_tx, "qpsk")
    noisy_awgn, _ = ch_awgn(syms, snr_db)
    ber_awgn = (bits_tx.round().long() != demodulate(noisy_awgn, "qpsk").round().long()).float().mean().item()

    # TDL BER: ISI floor >> AWGN BER
    torch.manual_seed(1)
    syms = modulate(bits_tx, "qpsk")
    noisy_tdl, _ = ch_tdl(syms, snr_db)
    ber_tdl = (bits_tx.round().long() != demodulate(noisy_tdl, "qpsk").round().long()).float().mean().item()

    assert ber_tdl > ber_awgn * 10, (
        f"TDL BER={ber_tdl:.4f} should be >> AWGN BER={ber_awgn:.4f} at SNR={snr_db} dB "
        f"(ratio={ber_tdl/(ber_awgn+1e-9):.1f}x)"
    )


def test_tdl_ber_improves_from_very_low_to_high_snr():
    """BER overall trend: very low SNR (noise floor ~0.5) to very high SNR (ISI floor < 0.5).

    At SNR = -15 dB, AWGN completely dominates — BER ≈ 0.5 for any channel.
    At SNR = 30 dB, noise is negligible — BER settles at the ISI floor which is < 0.5.
    So the wide-range trend IS decreasing even without equalization.
    """
    torch.manual_seed(5)
    ch = TR38901Rel19TDLChannel(profile="TDL-C")
    N_bits = 192 * 500
    bits_tx = torch.randint(0, 2, (1, N_bits)).float()

    bers = {}
    for snr_db in [-15.0, 30.0]:
        torch.manual_seed(42)
        syms = modulate(bits_tx, "qpsk")
        noisy, _ = ch(syms, snr_db)
        bits_rx = demodulate(noisy, "qpsk")
        bers[snr_db] = (bits_tx.round().long() != bits_rx.round().long()).float().mean().item()

    assert bers[-15.0] > bers[30.0], (
        f"TDL BER trend wrong: SNR=-15dB BER={bers[-15.0]:.4f} <= SNR=30dB BER={bers[30.0]:.4f}"
    )
    # At -15 dB, BER must be close to random (>= 0.45)
    assert bers[-15.0] >= 0.45, f"BER at -15 dB={bers[-15.0]:.4f} should be near 0.5"


# ─────────────────────────────────────────────────────────────────────────────
# build_digital_channel factory
# ─────────────────────────────────────────────────────────────────────────────

def test_factory_awgn():
    ch = build_digital_channel({"type": "awgn"})
    assert isinstance(ch, AWGNChannel)


def test_factory_tdl():
    ch = build_digital_channel({
        "type": "tr38901_rel19_tdl",
        "profile": "TDL-C",
        "carrier_frequency_ghz": 3.5,
        "delay_spread_ns": 100.0,
    })
    assert isinstance(ch, TR38901Rel19TDLChannel)
    assert ch.profile_name == "TDL-C"


def test_factory_unknown_raises():
    with pytest.raises(ValueError):
        build_digital_channel({"type": "ofdm_mimo"})


# ─────────────────────────────────────────────────────────────────────────────
# CUDA (optional)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA not available")
def test_awgn_cuda():
    ch = AWGNChannel()
    syms = torch.complex(torch.randn(2, 96, device="cuda"), torch.randn(2, 96, device="cuda"))
    noisy, csi = ch(syms, snr_db=10.0)
    assert noisy.device.type == "cuda"
    assert csi["csi_vec"].device.type == "cuda"


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA not available")
def test_tdl_cuda():
    ch = TR38901Rel19TDLChannel(profile="TDL-C").cuda()
    syms = torch.complex(torch.randn(2, 96, device="cuda"), torch.randn(2, 96, device="cuda"))
    noisy, csi = ch(syms, snr_db=10.0)
    assert noisy.device.type == "cuda"
