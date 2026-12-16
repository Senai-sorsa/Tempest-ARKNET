"""GX22 self-check: cross-band pairs and the cross variogram score (tempest/generator/s25_losses.py)."""
import numpy as np
import torch

from tempest.generator.s25_losses import CROSS_BANDS, CROSS_DST, cross_pairs, cross_variogram_score
from tempest.profiles.to_heights import HEIGHTS, PROFILE


def test_pairs_stay_inside_one_variable_and_their_bands():
    H, n_h = np.asarray(HEIGHTS, float), len(HEIGHTS)
    ci, cj = cross_pairs()
    assert len(ci) > 0 and len(ci) == len(cj)
    for i, j in zip(ci, cj):
        k = PROFILE[i // n_h]
        assert j // n_h == i // n_h and k in CROSS_BANDS
        lo, hi = CROSS_BANDS[k]
        assert lo <= H[i % n_h] < hi and CROSS_DST[0] <= H[j % n_h] <= CROSS_DST[1]


def test_score_prefers_the_ensemble_with_the_truths_coupling():
    g = torch.Generator().manual_seed(0)
    n_h, B, m = len(HEIGHTS), 4000, 8
    D = len(PROFILE) * n_h
    ci, cj = (torch.as_tensor(a) for a in cross_pairs())

    def draw(shape, rho):   # every source column and its dst partner share a common factor with corr rho
        z = torch.randn(*shape, D, generator=g)
        c = torch.randn(*shape, 1, generator=g)
        z[..., ci] = rho ** 0.5 * c + (1 - rho) ** 0.5 * z[..., ci]
        z[..., cj] = rho ** 0.5 * c + (1 - rho) ** 0.5 * z[..., cj]
        return z

    y = draw((B,), 0.8)
    good = cross_variogram_score(draw((B, m), 0.8), y, ci, cj, fair=True)
    bad = cross_variogram_score(draw((B, m), 0.0), y, ci, cj, fair=True)
    assert good < bad
    assert float(cross_variogram_score(y[:, None].repeat(1, m, 1), y, ci, cj)) < 1e-6   # members = truth -> 0


def test_cross_corr_loss_is_small_for_matching_coupling_and_has_gradient():
    from tempest.generator.s25_losses import cross_corr_loss
    g = torch.Generator().manual_seed(1)
    n_h, B, m = len(HEIGHTS), 3000, 6
    D = len(PROFILE) * n_h
    ci, cj = (torch.as_tensor(a) for a in cross_pairs())

    def coupled(shape, rho):
        z = torch.randn(*shape, D, generator=g); c = torch.randn(*shape, 1, generator=g)
        z[..., ci] = rho ** 0.5 * c + (1 - rho) ** 0.5 * z[..., ci]
        z[..., cj] = rho ** 0.5 * c + (1 - rho) ** 0.5 * z[..., cj]
        return z

    y = coupled((B,), 0.7)                                 # truth = case mean 0 + coupled residual
    good = cross_corr_loss(coupled((B, m), 0.7), y, ci, cj)
    bad = cross_corr_loss(coupled((B, m), 0.0).requires_grad_(), y, ci, cj)
    assert float(good) < 0.01 < float(bad)
    bad.backward()


def test_ydata_uses_pre_splice_target_only_when_set_and_shaped():
    from tempest.generator.s25_losses import _ydata
    y, yd = torch.zeros(4, 3), torch.ones(4, 3)
    assert _ydata(None, y) is y and _ydata({}, y) is y and _ydata({"y": None}, y) is y
    assert _ydata({"y": yd}, y) is yd
    assert _ydata({"y": torch.ones(5, 3)}, y) is y        # stale batch of another size -> own target


def test_cross_pairs_vars_subset():
    a, b = cross_pairs(), cross_pairs(vars=["u", "v"])
    n_h = len(HEIGHTS)
    assert set(map(tuple, b.T)) < set(map(tuple, a.T))
    assert {PROFILE[i // n_h] for i in b[0]} == {"u", "v"}


def test_ssr_loss_zero_when_calibrated_and_pushes_wide_spread_down():
    import torch
    from tempest.generator.s25_losses import ssr_loss
    g = torch.Generator().manual_seed(0)
    B, m, C = 20000, 4, 3
    truth = torch.randn(B, C, generator=g)
    s = torch.randn(B, m, C, generator=g)   # members and truth iid around 0: calibrated
    assert ssr_loss(s, truth).item() < 0.01
    w = (3.0 * s).requires_grad_(True)   # 3x too wide
    loss = ssr_loss(w, truth)
    assert loss.item() > 0.5
    loss.backward()
    # gradient shrinks the spread: moving members toward their mean lowers the loss
    dev = (w - w.mean(1, keepdim=True)).detach()
    assert (w.grad * dev).sum().item() > 0


def test_cross_pairs_low_bands_and_default_unchanged():
    from tempest.generator.s25_losses import CROSS_LOW_BANDS, CROSS_LOW_DST
    H, n = np.asarray(HEIGHTS, float), len(HEIGHTS)
    assert np.array_equal(cross_pairs(), cross_pairs(None, None, CROSS_BANDS, CROSS_DST))
    i, j = cross_pairs(None, None, CROSS_LOW_BANDS, CROSS_LOW_DST)
    assert len(i) and set(i // n) == set(j // n) == {PROFILE.index("u"), PROFILE.index("v")}
    assert (H[i % n] < 1000).all() and ((H[j % n] >= 1000) & (H[j % n] <= 5000)).all()
