"""s1.196: opt-in rc6 shrink of the re-order templates (global_reorder.reorder(shrink=...), api.GLOBAL_REORDER_SHRINK)."""
import numpy as np
import pandas as pd
import pytest

from tempest.output import global_reorder as GR

L, M = 44, 20


def _bank(rng, nb=300):
    t = {f"t_{v}": rng.normal(size=(nb, L)).cumsum(1) for v in GR.VARS}
    feat = np.concatenate([t[f"t_{v}"] for v in GR.VARS], 1)
    return dict(feat=feat, mu=feat.mean(0), sd=feat.std(0) + 1e-6, station=np.array([f"S{i % 7}" for i in range(nb)]), **t)


def _snap(rng, n=600, lat=10.0):
    return dict(obs=rng.normal(size=(n, 3, L)).cumsum(2).astype(np.float32), lat=np.full(n, lat) + rng.uniform(-3, 3, n),
                doy=rng.uniform(150, 210, n), year=np.where(np.arange(n) % 5 == 0, 2023, 2015))


def _x(rng):
    return {v: (rng.normal(size=(M, L)).cumsum(1) * .5).astype(np.float32) for v in GR.VARS}


def test_default_off():
    api = pytest.importorskip("tempest_arknet.api")
    assert api.GLOBAL_REORDER_SHRINK is False


def test_shrink_none_is_s1189b():
    rng = np.random.default_rng(0); G = _bank(rng); x = _x(rng)
    a, ua = GR.reorder(x, G); b, ub = GR.reorder(x, G, shrink=None)
    assert ua and ub and all(np.array_equal(a[v], b[v]) for v in GR.VARS)


def test_shrink_values_kept_and_seeded():
    rng = np.random.default_rng(1); G = _bank(rng); B = _snap(rng); x = _x(rng)
    a, u = GR.reorder(x, G, shrink=(B, 10.0, 180.0, np.random.default_rng(4)))
    b, _ = GR.reorder(x, G, shrink=(B, 10.0, 180.0, np.random.default_rng(4)))
    p, _ = GR.reorder(x, G)
    assert u
    for v in GR.VARS:
        assert a[v].dtype == x[v].dtype
        assert np.array_equal(np.sort(a[v], 0), np.sort(x[v], 0))
        assert np.array_equal(a[v], b[v])
    assert any(not np.array_equal(a[v], p[v]) for v in GR.VARS)


def test_local_balloons_rule():
    rng = np.random.default_rng(2); B = _snap(rng)
    b = GR.local_balloons(B, 10.0, 180.0, np.random.default_rng(0), n=50)
    assert b.shape == (50, 3, L)
    assert len(GR.local_balloons(B, 60.0, 180.0, np.random.default_rng(0))) == 0   # no balloon within 6 deg
    k = np.flatnonzero(B["year"] <= 2021)
    assert len(GR.local_balloons(B, 10.0, 180.0, np.random.default_rng(0), n=10 ** 6)) == len(k)   # 2023 rows never used


def test_too_few_balloons_falls_back():
    rng = np.random.default_rng(3); G = _bank(rng); B = _snap(rng, lat=70.0); x = _x(rng)
    a, _ = GR.reorder(x, G, shrink=(B, 10.0, 180.0, np.random.default_rng(4)))
    p, _ = GR.reorder(x, G)
    assert all(np.array_equal(a[v], p[v]) for v in GR.VARS)


def test_shrink_never_widens():
    rng = np.random.default_rng(5); b = rng.normal(size=(400, 3, L)).cumsum(2)
    t = rng.normal(size=(M, 3, L)).cumsum(2) * 2; x = rng.normal(size=(M, 3, L)).cumsum(2) * .3
    s = GR.shrink_templates(t, x, b)
    assert np.allclose(s.mean(0), t.mean(0))
    assert (s[:, :, :].var(0).sum() <= t.var(0).sum() + 1e-9)
    w = GR.shrink_templates(t, t, b)   # members as wide as the templates: nothing to shrink
    assert np.allclose(w, t)


def test_api_off_unchanged():
    api = pytest.importorskip("tempest_arknet.api")
    rng = np.random.default_rng(6); G = _bank(rng)
    nh = api._core.NH
    if nh != L:
        pytest.skip("grid size differs")
    x = np.concatenate([_x(rng)[v] for v in GR.VARS] + [rng.normal(size=(M, 5))], 1).astype(np.float64)
    old = api._REORDER_BANKS.get(api.GLOBAL_REORDER_BANK)
    api._REORDER_BANKS[api.GLOBAL_REORDER_BANK] = G
    try:
        a, fa = api._global_reorder(x)
        b, fb = api._global_reorder(x, 10.0, pd.Timestamp("2022-07-01", tz="UTC"), 3)   # flag off: lat/t/seed ignored
        assert np.array_equal(a, b) and fa == fb == "global-member-reorder-s1189b-simschaake-full"
    finally:
        if old is None:
            api._REORDER_BANKS.pop(api.GLOBAL_REORDER_BANK, None)
        else:
            api._REORDER_BANKS[api.GLOBAL_REORDER_BANK] = old
