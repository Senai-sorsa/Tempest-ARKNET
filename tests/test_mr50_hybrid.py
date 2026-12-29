"""Unit tests for mr.50_hybrid dual-regime launch-day update (CPU-only)."""
import numpy as np
import pytest

from tempest.output.mr50_hybrid import (
    hybrid_linear_weight,
    student_t_residual_scale,
    blend_mr50_hybrid,
)


def test_hybrid_weight_schedule():
    assert hybrid_linear_weight(0.0) == pytest.approx(1.0)
    assert hybrid_linear_weight(6.0) == pytest.approx(1.0)
    assert hybrid_linear_weight(12.0) == pytest.approx(1.0)
    assert 0.45 < hybrid_linear_weight(18.0) < 0.55
    assert hybrid_linear_weight(24.0) == pytest.approx(0.0)
    assert hybrid_linear_weight(36.0) == pytest.approx(0.0)


def test_blend_mr50_hybrid_preserves_regime_limits_and_finite():
    rng = np.random.default_rng(101)
    lin = rng.normal(10.0, 1.0, size=(5, 64, 21))
    fc = rng.normal(20.0, 2.0, size=(5, 64, 21))

    out_6h = blend_mr50_hybrid(lin, fc, lead_h=6.0, nu=5.0, seed=101)
    out_18h = blend_mr50_hybrid(lin, fc, lead_h=18.0, nu=5.0, seed=101)
    out_24h = blend_mr50_hybrid(lin, fc, lead_h=24.0, nu=5.0, seed=101)

    assert out_6h.shape == lin.shape
    assert np.isfinite(out_6h).all() and np.isfinite(out_18h).all() and np.isfinite(out_24h).all()
    # At 6h, mean stays close to linear (10.0); at 24h, exact forecast-conditioned (20.0); at 18h, midpoint (~15.0)
    assert abs(out_6h.mean() - 10.0) < 0.5
    assert np.allclose(out_24h, fc)
    assert 13.5 < out_18h.mean() < 16.5
