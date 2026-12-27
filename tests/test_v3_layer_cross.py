"""mr.33 layer_cross_weight (train.py, opt-in): off = the same weights; the score has its minimum at the true v-T tie, whatever its sign."""
import numpy as np
import pytest
import torch

from tempest.generator import train as T
from tempest.generator.model import afcrps
from tempest.profiles.to_heights import HEIGHTS
from test_v3_ss_link import fit, same, state


def test_off_is_bit_for_bit_and_on_changes():
    ref = fit()
    assert same(ref, fit(layer_cross_weight=0.0))
    on = fit(layer_cross_weight=0.6)
    assert not same(ref, on)
    assert all(torch.isfinite(x).all() for x in state(on).values() if x.is_floating_point())


def test_refuses_the_pair_anchor():
    with pytest.raises(ValueError):
        fit(layer_cross_weight=0.6, ft_anchor_pair=1.0)


def test_matrix_rows_by_hand():
    n = len(HEIGHTS)
    z = np.random.default_rng(0).standard_normal((500, 4 * n))
    A, h = T.layer_cross_matrix(z), np.asarray(HEIGHTS)
    assert A.shape == (6, 4 * n)
    lay = lambda v, lo, hi: (lambda x: x / x.std())(z[:, [T.PROFILE.index(v) * n + i for i in np.where((h >= lo) & (h <= hi))[0]]].mean(1))
    u, t = lay("u", 5000, 12000), lay("T", 1000, 5000)
    np.testing.assert_allclose(z @ A[4], u + t, atol=1e-9)
    np.testing.assert_allclose(z @ A[5], u - t, atol=1e-9)


def test_turn_pairs_are_opt_in_and_added_after_the_first_six_rows():
    n = len(HEIGHTS)
    z = np.random.default_rng(0).standard_normal((500, 4 * n))
    A, h = T.layer_cross_matrix(z, pairs=T.LAYER_CROSS + T.LAYER_CROSS_TURN), np.asarray(HEIGHTS)
    assert A.shape == (10, 4 * n) and np.array_equal(A[:6], T.layer_cross_matrix(z))
    lay = lambda v, lo, hi: (lambda x: x / x.std())(z[:, [T.PROFILE.index(v) * n + i for i in np.where((h >= lo) & (h <= hi))[0]]].mean(1))
    for r, a, b in ((6, "u", "v"), (8, "v", "u")):
        np.testing.assert_allclose(z @ A[r], lay(a, 0, 300) + lay(b, 500, 1500), atol=1e-9)
        np.testing.assert_allclose(z @ A[r + 1], lay(a, 0, 300) - lay(b, 500, 1500), atol=1e-9)
    ref = fit(layer_cross_weight=0.6)
    assert same(ref, fit(layer_cross_weight=0.6, layer_cross_turn=False)) and not same(ref, fit(layer_cross_weight=0.6, layer_cross_turn=True))
    with pytest.raises(ValueError):
        fit(layer_cross_turn=True)


def test_layer_cross_prefers_the_true_tie():
    n = len(HEIGHTS)

    def draw(shape, rho):
        a, x = torch.randn(*shape, 1), torch.zeros(*shape, 4 * n)
        x[..., n:2 * n] = a
        x[..., 2 * n:3 * n] = rho * a + (1 - rho ** 2) ** .5 * torch.randn(*shape, 1)
        return x
    A = torch.tensor(T.layer_cross_matrix(np.random.default_rng(0).standard_normal((500, 1)) * np.ones(4 * n)), dtype=torch.float32)[:4]   # the two v-T pairs
    for rho in (.5, -.5):
        torch.manual_seed(0)
        y = draw((20000,), rho) @ A.T
        L = {r: float(afcrps(draw((20000, 4), r) @ A.T, y, 1.0)) for r in (-.5, 0.0, .5)}
        assert min(L, key=L.get) == rho and L[0.0] > L[rho] + .005
