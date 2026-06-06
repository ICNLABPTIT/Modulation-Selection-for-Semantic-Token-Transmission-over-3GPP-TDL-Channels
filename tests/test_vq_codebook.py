"""Unit tests for models/vq_codebook.py — CP2 gate check.

Gate requirements:
  - q_indices shape [B, K]
  - q_hat is same shape as input u [B, K, d]
  - Straight-through: gradient flows to u (not blocked by quantization)
  - No NaN in gradients after 10 forward-backward passes
  - vq_loss >= 0
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
import torch

from models.vq_codebook import VQCodebook


# ── basic shapes ─────────────────────────────────────────────────────────────

def test_output_shapes():
    vq = VQCodebook(num_codes=256, dim=32)
    B, K, d = 4, 24, 32
    u = torch.randn(B, K, d)
    out = vq(u)
    assert out["q_indices"].shape == (B, K), f"q_indices shape: {out['q_indices'].shape}"
    assert out["q_hat"].shape == (B, K, d),  f"q_hat shape: {out['q_hat'].shape}"
    assert out["vq_loss"].ndim == 0,          "vq_loss must be scalar"


@pytest.mark.parametrize("M,d", [(64, 16), (128, 32), (256, 32), (512, 64)])
def test_shapes_various_configs(M, d):
    vq = VQCodebook(num_codes=M, dim=d)
    u = torch.randn(2, 24, d)
    out = vq(u)
    assert out["q_indices"].shape == (2, 24)
    assert out["q_hat"].shape == (2, 24, d)


# ── index range ──────────────────────────────────────────────────────────────

def test_indices_in_range():
    M = 256
    vq = VQCodebook(num_codes=M, dim=32)
    u = torch.randn(8, 24, 32)
    out = vq(u)
    assert (out["q_indices"] >= 0).all()
    assert (out["q_indices"] < M).all(), f"Index out of range: max={out['q_indices'].max()}"


# ── straight-through gradient ────────────────────────────────────────────────

def test_gradient_flows_to_encoder():
    """Gradient of a downstream loss must reach u (straight-through estimator)."""
    vq = VQCodebook(num_codes=256, dim=32)
    u = torch.randn(2, 24, 32, requires_grad=True)
    out = vq(u)
    loss = out["q_hat"].sum() + out["vq_loss"]
    loss.backward()
    assert u.grad is not None, "No gradient reached u — straight-through broken"
    assert not torch.isnan(u.grad).any(), "NaN in u.grad"


def test_no_nan_gradients_10_passes():
    """CP2 gate: run 10 forward-backward passes, no NaN in any gradient."""
    vq = VQCodebook(num_codes=256, dim=32)
    optimizer = torch.optim.Adam(vq.parameters(), lr=1e-3)
    for step in range(10):
        u = torch.randn(4, 24, 32, requires_grad=True)
        out = vq(u)
        loss = out["q_hat"].pow(2).mean() + out["vq_loss"]
        optimizer.zero_grad()
        loss.backward()
        for name, param in vq.named_parameters():
            if param.grad is not None:
                assert not torch.isnan(param.grad).any(), (
                    f"NaN in gradient of {name} at step {step}"
                )
        optimizer.step()


# ── loss properties ───────────────────────────────────────────────────────────

def test_vq_loss_non_negative():
    vq = VQCodebook(num_codes=256, dim=32)
    u = torch.randn(4, 24, 32)
    out = vq(u)
    assert out["vq_loss"].item() >= 0.0
    assert out["commitment_loss"].item() >= 0.0
    assert out["codebook_loss"].item() >= 0.0


def test_commitment_beta_scales_correctly():
    beta = 0.5
    vq = VQCodebook(num_codes=256, dim=32, commitment_loss_weight=beta)
    u = torch.randn(4, 24, 32)
    out = vq(u)
    expected = out["codebook_loss"] + beta * out["commitment_loss"]
    assert abs(out["vq_loss"].item() - expected.item()) < 1e-5


# ── lookup ───────────────────────────────────────────────────────────────────

def test_lookup_shape():
    d = 32
    vq = VQCodebook(num_codes=256, dim=d)
    idx = torch.randint(0, 256, (3, 24))
    emb = vq.lookup(idx)
    assert emb.shape == (3, 24, d)


def test_lookup_matches_forward():
    """Codebook lookup of q_indices must match q_hat values (pre-STE)."""
    vq = VQCodebook(num_codes=256, dim=32)
    vq.eval()
    u = torch.randn(2, 24, 32)
    with torch.no_grad():
        out = vq(u)
        e_q = vq.lookup(out["q_indices"])
    # q_hat in eval == e_q (STE collapses to hard when no grad needed)
    assert torch.allclose(out["q_hat"], e_q, atol=1e-5), (
        "lookup(q_indices) should match e_q in q_hat"
    )


# ── determinism ──────────────────────────────────────────────────────────────

def test_deterministic_same_input():
    """Same input must give same q_indices every time (argmin is deterministic)."""
    vq = VQCodebook(num_codes=128, dim=32)
    vq.eval()
    u = torch.randn(4, 24, 32)
    with torch.no_grad():
        out1 = vq(u)
        out2 = vq(u)
    assert (out1["q_indices"] == out2["q_indices"]).all()
