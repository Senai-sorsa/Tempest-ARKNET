"""V3 E3b self-check: per-variable weights in the vertical variogram score (tempest/generator/s25_losses.py)."""
import pytest
import torch

from tempest.generator.s25_losses import variogram_score


def _data(seed=0, B=16, m=4, n_v=4, n_h=6):
    g = torch.Generator().manual_seed(seed)
    return torch.randn(B, m, n_v * n_h, generator=g), torch.randn(B, n_v * n_h, generator=g), n_v, n_h


def test_none_and_equal_weights_match_plain_mean():
    s, y, n_v, n_h = _data()
    base = variogram_score(s, y, n_v, n_h, 0.5, True)
    assert torch.equal(base, variogram_score(s, y, n_v, n_h, 0.5, True, var_w=None))
    assert torch.allclose(base, variogram_score(s, y, n_v, n_h, 0.5, True, var_w=[2.0] * n_v))


def test_zero_weight_drops_a_variable():
    s, y, n_v, n_h = _data(1)
    w = [1.0, 1.0, 0.0, 0.0]
    got = variogram_score(s, y, n_v, n_h, 0.5, True, var_w=w)
    k = 2 * n_h   # only u, v columns
    want = variogram_score(s[..., :k], y[..., :k], 2, n_h, 0.5, True)
    assert torch.allclose(got, want, atol=1e-6)


def test_make_terms_rejects_unknown_variable():
    from tempest.generator.s25_losses import make_terms
    import numpy as np
    from tempest.profiles.to_heights import HEIGHTS, PROFILE
    D = len(HEIGHTS) * len(PROFILE)
    norm = {"tm": torch.zeros(D), "ts": torch.ones(D)}
    tref = np.zeros((4, D))
    assert make_terms({"vario_weight": 1.0, "vario_var_weight": {"u": 1.0, "T": 0.0}}, tref, norm, "cpu") is not None
    with pytest.raises(ValueError):
        make_terms({"vario_weight": 1.0, "vario_var_weight": {"w": 1.0}}, tref, norm, "cpu")
