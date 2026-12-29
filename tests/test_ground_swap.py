"""V3 mr.44 ground_swap_array: rows that may not teach some heights; off = the old run bit for bit"""
import json

import numpy as np
import pytest
import torch

from tempest.generator.train import DEFAULTS, ground_swap_apply, ground_swap_mixed, train
from tempest.profiles.to_heights import HEIGHTS, PROFILE

NH, NT = len(HEIGHTS), 4 * len(HEIGHTS) + 3
Z = np.asarray(HEIGHTS)


def swapped(kind):
    """(4, NH) bool: the levels a row of this kind takes from its target"""
    m = np.zeros((4, NH), bool)
    if kind == 1:
        m[[PROFILE.index("u"), PROFILE.index("v")], 0] = True
    if kind == 2:
        m[:] = Z >= 100
    return m


def parts():
    g = torch.Generator().manual_seed(0)
    tm, ts = torch.randn(NT, generator=g, dtype=torch.float64), torch.rand(NT, generator=g, dtype=torch.float64) + .5
    lev = torch.randn(3, 5, 4, NH, generator=g, dtype=torch.float64).requires_grad_()       # the members' LEVELS
    sfc = torch.randn(3, 5, 3, generator=g, dtype=torch.float64).requires_grad_()
    steps = torch.cat([lev[..., :1], torch.diff(lev, dim=-1)], -1).flatten(-2)
    s = (torch.cat([steps, sfc], -1) - tm) / ts
    return tm, ts, lev, sfc, s, torch.randn(3, NT, generator=g, dtype=torch.float64)


def test_levels_and_gradients():
    tm, ts, lev, sfc, s, t = parts()
    out = ground_swap_apply(s, t, torch.tensor([0, 1, 2]), tm, ts)
    got = (out * ts + tm)[..., :4 * NH].reshape(3, 5, 4, NH).cumsum(-1)
    want = (t * ts + tm)[:, :4 * NH].reshape(3, 1, 4, NH).cumsum(-1).expand(3, 5, 4, NH)
    hit = torch.as_tensor(np.stack([swapped(k) for k in range(3)]))[:, None].expand(3, 5, 4, NH)
    assert torch.allclose(got[hit], want[hit]) and torch.allclose(got[~hit], lev[~hit])
    assert torch.equal(out[0], s[0]) and torch.equal(out[1, :, 2 * NH:], s[1, :, 2 * NH:]) and torch.equal(out[..., 4 * NH:], s[..., 4 * NH:])
    # any loss of the result: no gradient at the swapped levels, some at every other one
    w = torch.randn(out.shape, generator=torch.Generator().manual_seed(1), dtype=torch.float64)
    ((out * w).sum() + (out ** 3 * w).sum()).backward()
    assert lev.grad[hit].abs().max() < 1e-10 and lev.grad[~hit].abs().min() > 1e-9 and (sfc.grad != 0).all()


def data(n=4000):
    rng = np.random.default_rng(1)
    year, doy = np.repeat(np.arange(2000, 2010), n // 10), rng.uniform(0, 365, n)
    cond = np.stack([rng.uniform(-60, 60, n), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
    return cond, rng.normal(size=(n, NT)).astype(np.float32), year, dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(NT)])


CFG = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, layer_weight=.3)


def go(cfg, **kw):
    cond, target, year, meta = data()
    torch.manual_seed(0)
    return train(cond, target, year, cfg, device="cpu", log=lambda *_: None, meta=meta, **kw)


def test_off_is_the_old_run_and_a_swap_changes_it():
    assert DEFAULTS["ground_swap_array"] is None
    ref, zero = go(CFG), go(CFG, ground_swap=np.zeros(4000, np.int8))
    assert json.dumps(np.asarray(ref["history"], float).tolist()) == json.dumps(np.asarray(zero["history"], float).tolist())
    assert all(torch.equal(ref["state"][k], zero["state"][k]) for k in ref["state"])
    both = go(CFG, ground_swap=(np.arange(4000) % 3).astype(np.int8))
    h = np.asarray(both["history"], float)
    assert np.isfinite(h).all() and not np.array_equal(h, np.asarray(ref["history"], float))


def test_refuses_bad_values_and_combinations():
    for bad in (np.full(4000, 6), np.zeros(3999, np.int8)):
        with pytest.raises(ValueError, match="one value 0, 1, 2, 3, 4 or 5 per row"):
            go(CFG, ground_swap=bad)
    for extra in ({"ft_anchor_zmin": 11000.0}, {"distill_teacher": "x.pt"}, {"pair_weight": .1}):
        with pytest.raises(ValueError, match="plain profile loss only"):
            go({**CFG, **extra}, ground_swap=np.zeros(4000, np.int8))


def test_mixed_layers_are_the_ones_with_one_swapped_end():
    m = ground_swap_mixed(torch.tensor([0, 1, 2])).numpy()
    assert not m[0].any() and np.flatnonzero(m[1]).tolist() == [0] and np.flatnonzero(m[2]).tolist() == [int(np.flatnonzero(Z >= 100)[0]) - 1]


def test_shear_tail_of_a_mixed_layer_rewards_a_narrow_ensemble_and_its_mask_does_not():
    """0xa1: the wind steps up from a 10 m wind that differs from day to day; members with the row's true 10 m wind and their own 50 m wind"""
    from tempest.generator.train import afcrps
    g = torch.Generator().manual_seed(0)
    lo = torch.randn(4000, 9, 2, generator=g) * 3
    up = lo * 1.3 + torch.randn(4000, 9, 2, generator=g)                       # row 0 is the truth, 1-8 the members: one climate
    sh = lambda a, b: torch.relu(torch.hypot(*(a - b).unbind(-1)) - 1.5)[..., None]
    own = [float(afcrps(sh(up[:, 1:] * c, lo[:, 1:] * c), sh(up[:, 0], lo[:, 0]), 1.0)) for c in (.6, 1.0)]
    mix = [float(afcrps(sh(up[:, 1:] * c, lo[:, :1]), sh(up[:, 0], lo[:, 0]), 1.0)) for c in (.6, 1.0)]
    assert own[1] < own[0] and mix[0] < mix[1]


def test_refuses_nonlinear_terms_without_a_mask():
    with pytest.raises(ValueError, match="reward a narrow ensemble"):
        go({**CFG, "ri_weight": .1}, ground_swap=np.zeros(4000, np.int8))


def test_airport_low_boost_acts_on_airport_rows_only():
    assert DEFAULTS["airport_low_boost"] == 0.0
    kind = (np.arange(4000) % 3).astype(np.int8)
    no_airport = np.where(kind == 2, 0, kind).astype(np.int8)
    run = lambda boost, k: go({**CFG, "airport_low_boost": boost}, ground_swap=k)["state"]
    same = lambda a, b: all(torch.equal(a[x], b[x]) for x in a)
    assert same(run(9.0, no_airport), run(0.0, no_airport))
    assert not same(run(9.0, kind), run(0.0, kind))
    with pytest.raises(ValueError, match="airport_low_boost needs ground_swap_array"):
        go({**CFG, "airport_low_boost": 9.0})
