"""GX5 v3: opt-in vario_phys in s25_losses.make_terms. Default path unchanged; per-variable constant sd = no change; general sd = hand-scaled variogram."""
import numpy as np
import torch

from tempest.generator import s25_losses as L
from tempest.profiles.to_heights import HEIGHTS, PROFILE

NH, NV = len(HEIGHTS), len(PROFILE)
P, D = NH * NV, NH * NV + 3
NORM = dict(tm=torch.zeros(D), ts=torch.ones(D))
TREF = np.random.default_rng(0).normal(size=(50, D))
BASE = dict(vario_weight=1.0, vario_fair=True)


def _sy():
    g = torch.Generator().manual_seed(0)
    return torch.randn(4, 8, D, generator=g), torch.randn(4, D, generator=g)


def test_default_ignores_ps():
    s, y = _sy()
    assert torch.equal(L.make_terms(BASE, TREF, NORM, "cpu")(None, None, s, y),
                       L.make_terms(BASE, TREF, NORM, "cpu", ps=torch.rand(D) + .5)(None, None, s, y))


def test_constant_sd_per_variable_is_identity():
    s, y = _sy()
    ps = torch.cat([torch.full((NH,), float(k + 2)) for k in range(NV)] + [torch.ones(3)])
    assert torch.allclose(L.make_terms(BASE, TREF, NORM, "cpu")(None, None, s, y),
                          L.make_terms(dict(BASE, vario_phys=True), TREF, NORM, "cpu", ps=ps)(None, None, s, y))


def test_general_sd_matches_hand_scaled():
    s, y = _sy()
    ps = torch.rand(D, generator=torch.Generator().manual_seed(1)) + .5
    g = ps[:P].reshape(NV, NH); sc = (g / g.mean(-1, keepdim=True)).reshape(-1)
    ref = L.variogram_score(s[..., :P] * sc, y[..., :P] * sc, NV, NH, 0.5, True, np.asarray(HEIGHTS) / 1000, 0.0)
    assert torch.allclose(L.make_terms(dict(BASE, vario_phys=True), TREF, NORM, "cpu", ps=ps)(None, None, s, y), ref)


def test_ssr_weight_wired_into_make_terms():
    s, y = _sy()
    base = L.make_terms(BASE, TREF, NORM, "cpu")(None, None, s, y)
    both = L.make_terms(dict(BASE, ssr_weight=0.1), TREF, NORM, "cpu")(None, None, s, y)
    assert torch.allclose(both - base, 0.1 * L.ssr_loss(s, y))


def test_cross_low_weight_wired_into_make_terms():
    s, y = _sy()
    base = L.make_terms(BASE, TREF, NORM, "cpu")(None, None, s, y)
    both = L.make_terms(dict(BASE, cross_low_weight=0.2), TREF, NORM, "cpu")(None, None, s, y)
    li, lj = (torch.as_tensor(a) for a in L.cross_pairs(NH, None, L.CROSS_LOW_BANDS, L.CROSS_LOW_DST))
    assert torch.allclose(both - base, 0.2 * L.cross_corr_loss(s, y, li, lj))
