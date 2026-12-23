"""V3 s1.197: few members that stand in for many (tempest.output.few_members, api monte_carlo few=)."""
import time

import numpy as np
import pandas as pd
import pytest

from tempest.output import few_members as fm


def _pool(m=100, nh=44, seed=0):
    r = np.random.default_rng(seed)
    H = np.linspace(10, 18000, nh)
    base = np.cumsum(r.normal(0, 1, (m, 3, nh)), 2)
    base[:, 2] += 280 - 6.5e-3 * H
    return base, H


def test_pick_size_sorted_unique():
    z, H = _pool()
    S = fm.pick(z[:, 0], z[:, 1], z[:, 2], H, 20, np.random.default_rng(1))
    assert len(S) == 20 and len(set(S)) == 20 and np.all(np.diff(S) > 0)


def test_pick_all_when_n_large():
    z, H = _pool(m=10)
    assert list(fm.pick(z[:, 0], z[:, 1], z[:, 2], H, 10, np.random.default_rng(1))) == list(range(10))


def test_choose_beats_random():
    z, H = _pool()
    D = fm.distance(fm.feats(z, H))
    obj = lambda S: 2 * D[S].mean() - D[np.ix_(S, S)].mean()
    S = fm.choose(D, 20, np.random.default_rng(2))
    r = np.random.default_rng(3)
    assert all(obj(S) < obj(r.choice(100, 20, False)) for _ in range(20))


def test_same_rng_same_pick():
    z, H = _pool()
    a = fm.pick(z[:, 0], z[:, 1], z[:, 2], H, 20, np.random.default_rng(5))
    b = fm.pick(z[:, 0], z[:, 1], z[:, 2], H, 20, np.random.default_rng(5))
    assert np.array_equal(a, b)


def test_top_limits_heights():
    z, H = _pool()
    z2 = z.copy()
    z2[:, :, H > 12000] = np.random.default_rng(9).normal(0, 50, z2[:, :, H > 12000].shape)
    a = fm.pick(z[:, 0], z[:, 1], z[:, 2], H, 20, np.random.default_rng(5), top=12000)
    b = fm.pick(z2[:, 0], z2[:, 1], z2[:, 2], H, 20, np.random.default_rng(5), top=12000)
    assert np.array_equal(a, b)


def test_speed_whole_profile():
    z, _ = _pool(nh=161)
    H = np.arange(0, 80001, 500.0)
    t0 = time.perf_counter()
    fm.pick(z[:, 0], z[:, 1], z[:, 2], H, 20, np.random.default_rng(1), None)
    assert time.perf_counter() - t0 < 1.0


def test_api_off_bit_for_bit_and_copies():
    api = pytest.importorskip("tempest_arknet.api")
    try:
        api.check_install()
    except Exception as e:  # pragma: no cover
        pytest.skip(f"model not installed: {e}")
    s = api.LaunchSite("chk", 30.0, -100.0, 0.0)
    t = pd.Timestamp("2022-06-01 12:00")
    kw = dict(tz="UTC", n=30, seed=3, top_m=30000, step_m=1000)
    a = api.monte_carlo(s, t, **kw)
    b = api.monte_carlo(s, t, **kw, few=None)
    assert a.runs.equals(b.runs)
    c = api.monte_carlo(s, t, **kw, few=8)
    assert c.n == 8 and any("few-members-s1197" in q for q in c.info["quality"])
    ua, uc = a.values("u"), c.values("u")
    assert all(any(np.array_equal(r, q) for q in ua) for r in uc)
    with pytest.raises(ValueError):
        api.monte_carlo(s, t, **kw, few=0)
