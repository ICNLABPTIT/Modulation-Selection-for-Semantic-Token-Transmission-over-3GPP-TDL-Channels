"""Unit tests for digital/bit_utils.py — CP2 gate check.

Gate requirement: round-trip index->bits->index must be 100% correct
for M in {64, 128, 256, 512} across 1000 random samples.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import math
import pytest
import torch

from digital.bit_utils import bits_per_code, source_bit_count, index_to_bits, bits_to_index


# ── bits_per_code ────────────────────────────────────────────────────────────

def test_bits_per_code_exact_powers():
    assert bits_per_code(2)   == 1
    assert bits_per_code(4)   == 2
    assert bits_per_code(64)  == 6
    assert bits_per_code(128) == 7
    assert bits_per_code(256) == 8
    assert bits_per_code(512) == 9


def test_bits_per_code_non_power_ceiling():
    assert bits_per_code(100) == 7   # ceil(log2(100)) = 7
    assert bits_per_code(200) == 8
    assert bits_per_code(300) == 9


def test_bits_per_code_too_small():
    with pytest.raises(ValueError):
        bits_per_code(1)


# ── source_bit_count ─────────────────────────────────────────────────────────

def test_source_bit_count_default():
    # Tutorial Section VII: K=24, M=256, b=8 -> B_src=192
    assert source_bit_count(24, 256) == 192


def test_source_bit_count_various():
    assert source_bit_count(10, 64)  == 60   # 10 * 6
    assert source_bit_count(24, 128) == 168  # 24 * 7
    assert source_bit_count(24, 512) == 216  # 24 * 9


# ── round-trip test (CP2 gate) ───────────────────────────────────────────────

@pytest.mark.parametrize("M", [64, 128, 256, 512])
def test_roundtrip_cpu(M):
    """index_to_bits then bits_to_index must recover original indices exactly."""
    b = bits_per_code(M)
    B, K = 8, 24
    torch.manual_seed(42)
    indices = torch.randint(0, M, (B, K))
    bits = index_to_bits(indices, b)
    recovered = bits_to_index(bits, b)
    assert recovered.shape == (B, K), f"Shape mismatch: {recovered.shape}"
    assert (recovered == indices).all(), (
        f"Round-trip failed for M={M}: "
        f"max_diff={( recovered - indices).abs().max().item()}"
    )


@pytest.mark.parametrize("M", [64, 256])
def test_roundtrip_1000_samples(M):
    """1000 random trials, all must pass (tutorial CP2 gate requirement)."""
    b = bits_per_code(M)
    torch.manual_seed(0)
    for trial in range(1000):
        idx = torch.randint(0, M, (2, 24))
        bits = index_to_bits(idx, b)
        recovered = bits_to_index(bits, b)
        assert (recovered == idx).all(), f"Trial {trial} failed for M={M}"


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA not available")
@pytest.mark.parametrize("M", [64, 128, 256, 512])
def test_roundtrip_cuda(M):
    b = bits_per_code(M)
    torch.manual_seed(7)
    indices = torch.randint(0, M, (4, 24), device="cuda")
    bits = index_to_bits(indices, b)
    recovered = bits_to_index(bits, b)
    assert (recovered == indices).all()


# ── output shape and dtype ───────────────────────────────────────────────────

def test_index_to_bits_shape():
    b = bits_per_code(256)   # 8
    idx = torch.randint(0, 256, (3, 24))
    bits = index_to_bits(idx, b)
    assert bits.shape == (3, 24 * 8)
    assert bits.dtype == torch.float32


def test_index_to_bits_values_binary():
    b = bits_per_code(256)
    idx = torch.randint(0, 256, (4, 24))
    bits = index_to_bits(idx, b)
    unique = bits.unique()
    assert set(unique.tolist()) <= {0.0, 1.0}, f"Non-binary values: {unique}"


def test_bits_to_index_shape():
    b = bits_per_code(256)
    bits = torch.randint(0, 2, (3, 24 * 8)).float()
    idx = bits_to_index(bits, b)
    assert idx.shape == (3, 24)
    assert idx.dtype in (torch.int32, torch.int64)


# ── MSB-first ordering ───────────────────────────────────────────────────────

def test_msb_first_ordering():
    # index=1 with b=4 -> binary 0001 -> bits [0, 0, 0, 1]
    idx = torch.tensor([[1]], dtype=torch.long)
    bits = index_to_bits(idx, 4)
    expected = torch.tensor([[0.0, 0.0, 0.0, 1.0]])
    assert torch.equal(bits, expected), f"MSB-first failed: {bits}"


def test_msb_first_index_8():
    # index=8=0b1000 with b=4 -> bits [1, 0, 0, 0]
    idx = torch.tensor([[8]], dtype=torch.long)
    bits = index_to_bits(idx, 4)
    expected = torch.tensor([[1.0, 0.0, 0.0, 0.0]])
    assert torch.equal(bits, expected), f"MSB-first index=8 failed: {bits}"


def test_msb_first_index_255():
    # index=255=0b11111111 with b=8 -> all ones
    idx = torch.tensor([[255]], dtype=torch.long)
    bits = index_to_bits(idx, 8)
    assert (bits == 1.0).all()


def test_msb_first_index_0():
    # index=0 with any b -> all zeros
    idx = torch.tensor([[0]], dtype=torch.long)
    bits = index_to_bits(idx, 8)
    assert (bits == 0.0).all()
