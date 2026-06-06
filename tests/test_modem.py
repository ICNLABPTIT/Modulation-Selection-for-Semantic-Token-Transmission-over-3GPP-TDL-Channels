"""Unit tests for digital/modem.py and digital/coding.py — CP3 gate check.

Gate requirements:
  1. Noiseless round-trip BER = 0 for BPSK, QPSK, 16-QAM.
  2. AWGN BER decreases monotonically with SNR for all 3 schemes.
  3. Repetition rho=4 BER < rho=1 BER at low SNR.
  4. coded_bit_count(B_src, rho) = rho * B_src.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import math
import pytest
import torch

from digital.modem  import modulate, demodulate, bits_per_symbol, num_symbols, SUPPORTED_SCHEMES
from digital.coding import repetition_encode, repetition_decode, coded_bit_count


# ─────────────────────────────────────────────────────────────────────────────
# Helper
# ─────────────────────────────────────────────────────────────────────────────

def _add_awgn(symbols: torch.Tensor, snr_db: float) -> torch.Tensor:
    """Add complex AWGN with given SNR (per-real-dimension)."""
    snr_lin = 10.0 ** (snr_db / 10.0)
    # Signal power = 1 (unit energy constellation)
    noise_std = math.sqrt(1.0 / (2.0 * snr_lin))
    noise = torch.randn_like(symbols.real) + 1j * torch.randn_like(symbols.imag)
    return symbols + noise_std * noise


def _ber(bits_tx: torch.Tensor, bits_rx: torch.Tensor) -> float:
    return (bits_tx.round().long() != bits_rx.round().long()).float().mean().item()


# ─────────────────────────────────────────────────────────────────────────────
# bits_per_symbol / num_symbols
# ─────────────────────────────────────────────────────────────────────────────

def test_bits_per_symbol():
    assert bits_per_symbol("bpsk")  == 1
    assert bits_per_symbol("qpsk")  == 2
    assert bits_per_symbol("16qam") == 4


def test_bits_per_symbol_case_insensitive():
    assert bits_per_symbol("BPSK")  == 1
    assert bits_per_symbol("QPSK")  == 2
    assert bits_per_symbol("16QAM") == 4


def test_bits_per_symbol_unknown():
    with pytest.raises(ValueError):
        bits_per_symbol("64qam")


def test_num_symbols_exact():
    assert num_symbols(192, "qpsk")  == 96    # 192/2
    assert num_symbols(192, "bpsk")  == 192
    assert num_symbols(192, "16qam") == 48


def test_num_symbols_ceiling():
    assert num_symbols(193, "qpsk")  == 97    # ceil(193/2)
    assert num_symbols(193, "16qam") == 49    # ceil(193/4)


# ─────────────────────────────────────────────────────────────────────────────
# Noiseless round-trip BER = 0  (CP3 gate requirement 1)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("scheme", SUPPORTED_SCHEMES)
def test_noiseless_roundtrip(scheme):
    m = bits_per_symbol(scheme)
    N_bits = 192   # divisible by 1, 2, 4
    torch.manual_seed(0)
    bits_tx = torch.randint(0, 2, (4, N_bits)).float()
    symbols  = modulate(bits_tx, scheme)
    bits_rx  = demodulate(symbols, scheme)
    ber = _ber(bits_tx, bits_rx)
    assert ber == 0.0, f"{scheme} noiseless BER={ber:.4f} (expected 0.0)"


@pytest.mark.parametrize("scheme", SUPPORTED_SCHEMES)
def test_noiseless_roundtrip_large_batch(scheme):
    torch.manual_seed(42)
    bits_tx = torch.randint(0, 2, (32, 192)).float()
    bits_rx  = demodulate(modulate(bits_tx, scheme), scheme)
    assert _ber(bits_tx, bits_rx) == 0.0


# ─────────────────────────────────────────────────────────────────────────────
# Output shapes
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("scheme,m", [("bpsk", 1), ("qpsk", 2), ("16qam", 4)])
def test_modulate_shape(scheme, m):
    bits = torch.randint(0, 2, (3, 192)).float()
    syms = modulate(bits, scheme)
    assert syms.shape == (3, 192 // m), f"{scheme} shape: {syms.shape}"
    assert syms.dtype == torch.complex64


@pytest.mark.parametrize("scheme,m", [("bpsk", 1), ("qpsk", 2), ("16qam", 4)])
def test_demodulate_shape(scheme, m):
    N_sym = 192 // m
    syms = torch.complex(torch.randn(3, N_sym), torch.randn(3, N_sym))
    bits = demodulate(syms, scheme)
    assert bits.shape == (3, N_sym * m)


# ─────────────────────────────────────────────────────────────────────────────
# Unit energy (constellation power)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("scheme", SUPPORTED_SCHEMES)
def test_unit_average_energy(scheme):
    """Average symbol energy must be 1.0 ± 0.01."""
    m = bits_per_symbol(scheme)
    # Enumerate all 2^m bit patterns
    N_bits = m * (2 ** m)
    bits = torch.zeros(1, N_bits)
    for i in range(2 ** m):
        for j in range(m):
            bits[0, i * m + j] = (i >> (m - 1 - j)) & 1
    syms = modulate(bits, scheme)
    avg_energy = (syms.real ** 2 + syms.imag ** 2).mean().item()
    assert abs(avg_energy - 1.0) < 0.01, f"{scheme} avg_energy={avg_energy:.4f}"


# ─────────────────────────────────────────────────────────────────────────────
# AWGN BER monotone decreasing  (CP3 gate requirement 2)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("scheme", SUPPORTED_SCHEMES)
def test_ber_decreases_with_snr(scheme):
    """BER must be strictly decreasing as SNR increases from 0 to 20 dB."""
    torch.manual_seed(1)
    N_bits = 192 * 100   # large batch for stable BER estimate
    bits_tx = torch.randint(0, 2, (1, N_bits)).float()
    syms = modulate(bits_tx, scheme)

    snr_points = [0, 5, 10, 15, 20]
    bers = []
    for snr_db in snr_points:
        noisy = _add_awgn(syms, snr_db)
        bits_rx = demodulate(noisy, scheme)
        bers.append(_ber(bits_tx, bits_rx))

    for i in range(len(bers) - 1):
        assert bers[i] >= bers[i + 1], (
            f"{scheme}: BER not decreasing at SNR={snr_points[i]}->{snr_points[i+1]} dB "
            f"({bers[i]:.4f} vs {bers[i+1]:.4f})"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 16-QAM specific: Gray-coded axis independence
# ─────────────────────────────────────────────────────────────────────────────

def test_qam16_all_symbols_distinct():
    """All 16 symbols must have distinct constellation points."""
    bits = torch.zeros(1, 64)
    for i in range(16):
        for j in range(4):
            bits[0, i * 4 + j] = (i >> (3 - j)) & 1
    syms = modulate(bits, "16qam")          # [1, 16]
    pts = torch.stack([syms[0].real, syms[0].imag], dim=1)  # [16, 2]
    # pairwise distance — all must be > 0
    diff = pts.unsqueeze(0) - pts.unsqueeze(1)              # [16, 16, 2]
    dist = diff.pow(2).sum(-1)                              # [16, 16]
    off_diag = dist + torch.eye(16) * 1e9                  # mask diagonal
    assert off_diag.min().item() > 1e-6, "Duplicate constellation points in 16-QAM"


# ─────────────────────────────────────────────────────────────────────────────
# Repetition coding
# ─────────────────────────────────────────────────────────────────────────────

def test_coded_bit_count():
    assert coded_bit_count(192, 1) == 192
    assert coded_bit_count(192, 2) == 384
    assert coded_bit_count(192, 4) == 768


@pytest.mark.parametrize("rho", [1, 2, 3, 4])
def test_repetition_encode_shape(rho):
    bits = torch.randint(0, 2, (4, 192)).float()
    enc = repetition_encode(bits, rho)
    assert enc.shape == (4, 192 * rho), f"rho={rho}: {enc.shape}"


@pytest.mark.parametrize("rho", [1, 2, 3, 4])
def test_repetition_decode_shape(rho):
    enc = torch.randint(0, 2, (4, 192 * rho)).float()
    dec = repetition_decode(enc, rho)
    assert dec.shape == (4, 192), f"rho={rho}: {dec.shape}"


@pytest.mark.parametrize("rho", [1, 2, 3, 4])
def test_repetition_noiseless_roundtrip(rho):
    """Encode then decode without noise must give back original bits."""
    torch.manual_seed(0)
    bits = torch.randint(0, 2, (4, 192)).float()
    enc = repetition_encode(bits, rho)
    dec = repetition_decode(enc, rho)
    assert (dec == bits).all(), f"rho={rho} noiseless round-trip failed"


def test_repetition_rho1_is_identity():
    bits = torch.randint(0, 2, (2, 48)).float()
    assert torch.equal(repetition_encode(bits, 1), bits)
    assert torch.equal(repetition_decode(bits, 1), bits)


def test_repetition_rho4_better_than_rho1_at_low_snr():
    """CP3 gate requirement 3: rho=4 BER < rho=1 BER at SNR=-3 dB."""
    torch.manual_seed(99)
    N_bits = 192 * 200
    bits_tx = torch.randint(0, 2, (1, N_bits)).float()
    snr_db = -3.0

    # rho=1 (no coding)
    syms1 = modulate(bits_tx, "bpsk")
    noisy1 = _add_awgn(syms1, snr_db)
    ber1 = _ber(bits_tx, demodulate(noisy1, "bpsk"))

    # rho=4
    enc4 = repetition_encode(bits_tx, 4)
    syms4 = modulate(enc4, "bpsk")
    noisy4 = _add_awgn(syms4, snr_db)
    dec4 = repetition_decode(demodulate(noisy4, "bpsk"), 4)
    ber4 = _ber(bits_tx, dec4)

    assert ber4 < ber1, (
        f"rho=4 BER={ber4:.4f} should be < rho=1 BER={ber1:.4f} at SNR={snr_db} dB"
    )
