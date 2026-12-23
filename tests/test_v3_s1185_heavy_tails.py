"""V3 s1.185: opt-in calm / stormy member factor for the 19-34 km sampler (tempest.output.heavy_tails, api.STRAT_TAILS)."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

from tempest.output import heavy_tails as ht
from tempest.output import strat_ext as se

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "docs/ideas/upper_levels_2026-12-22/scripts_extremes")
TAILS = os.path.join(REF, "tails.npz")
BUNDLE = os.path.join(ROOT, "models/global/strat_v1")
need = pytest.mark.skipif(not (os.path.exists(TAILS) and os.path.exists(BUNDLE)), reason="tails or strat bundle missing")


def _inputs(n=300, seed=0, lat=None):
    r = np.random.default_rng(seed)
    top = {"u": r.normal(5, 10, (n, 3)), "v": r.normal(0, 5, (n, 3)), "T": r.normal(215, 8, (n, 3))}
    la = r.uniform(-80, 80, n) if lat is None else lat
    return la, r.uniform(-180, 180, n), np.datetime64("2019-03-01T12:00"), 100.0, top, r.normal(0, 10, (n, 2))


@need
def test_matches_reference_tables_and_scale():
    sys.path.insert(0, REF)
    import heavy_tails as ref
    t = ht.load(TAILS)
    for lat in (0.0, 12.5, 25.0, 40.0, -55.0, 80.0):
        for a, b in zip(ht.tables(t, lat), ref.tables(lat)):
            np.testing.assert_array_equal(a, b)
    np.testing.assert_array_equal(ht.scale(t, 40.0, 50, 3), ref.scale(40.0, 50, 3))
    # no jump at the belt borders, mean square of the random part 1
    for q in (25.0, 50.0):
        assert np.abs(ht.tables(t, q - 1e-6)[0] - ht.tables(t, q + 1e-6)[0]).max() < 1e-6
    m = ht.scale(t, 40.0, 200_000, 1)
    r = (m ** 2).mean(0) / ht.tables(t, 40.0)[0][0] ** 2
    assert np.abs(r - 1).max() < 0.02


@need
def test_off_is_bit_for_bit():
    a, b = se.StratExt(BUNDLE), se.StratExt(BUNDLE, tails=None)
    assert b.tails is None
    x, y = a.sample(*_inputs(), seed=3), b.sample(*_inputs(), seed=3)
    for v in se.VARS:
        assert np.array_equal(x[v], y[v])


@need
def test_on_scales_departure_and_keeps_means():
    off, on = se.StratExt(BUNDLE), se.StratExt(BUNDLE, tails=TAILS)
    lat, lon, t, el, top, q = _inputs(300)
    x, y = off.sample(lat, lon, t, el, top, q, seed=5), on.sample(lat, lon, t, el, top, q, seed=5)
    mu = off.predict(se.features(lat, lon, t, el, top, q))[0]
    ne = len(se.EXT_M)
    m = ht.scale(ht.load(TAILS), lat, len(lat), 5)
    for i, v in enumerate(se.VARS):
        base = top[v][:, -1:] + mu[:, i * ne:(i + 1) * ne]
        np.testing.assert_allclose(y[v] - base, m[:, i * ne:(i + 1) * ne] * (x[v] - base), rtol=1e-9, atol=1e-9)
    # one place, many members: member means agree to sampling error
    n = 6000
    one = (lat[:1].repeat(n), lon[:1].repeat(n), t, el, {k: w[:1].repeat(n, 0) for k, w in top.items()}, q[:1].repeat(n, 0))
    a, b = off.sample(*one, seed=1), on.sample(*one, seed=1)
    for v in se.VARS:
        assert np.abs(a[v].mean(0) - b[v].mean(0)).max() < 4 * 1.3 * a[v].std(0).max() / np.sqrt(n)


@need
def test_scalar_lat_and_with_links_and_noise():
    on = se.StratExt(BUNDLE, tails=TAILS)
    lat, lon, t, el, top, q = _inputs(40)
    a = on.sample(33.0, lon, t, el, top, q, seed=2)
    b = on.sample(np.full(40, 33.0), lon, t, el, top, q, seed=2)
    for v in se.VARS:
        assert np.array_equal(a[v], b[v])
    e = np.random.default_rng(9).standard_normal((40, 3 * len(se.EXT_M)))
    c = on.sample(lat, lon, t, el, top, q, seed=2, e=e)       # s1.184 corridor noise: same g, other normals
    d = on.sample(lat, lon, t, el, top, q, seed=2, e=e)
    assert all(np.array_equal(c[v], d[v]) for v in se.VARS)
    links = os.path.join(ROOT, "docs/ideas/upper_levels_2026-12-22/scripts_short_waves/strat_links.npz")
    if os.path.exists(links):
        both = se.StratExt(BUNDLE, links=links, tails=TAILS).sample(lat, lon, t, el, top, q, seed=2)
        assert all(np.isfinite(both[v]).all() for v in se.VARS)


@need
def test_api_flag_off_default_and_on_changes_only_19_34():
    from tempest_arknet import api
    assert api.STRAT_TAILS is None
    site = api.LaunchSite("t", 40.0, -105.0, 1600.0)
    when = pd.Timestamp("2022-06-01 12:00", tz="UTC")
    kw = dict(tz="UTC", n=16, seed=3, top_m=40_000, step_m=1000, extension="balloon_msis")
    base = api.monte_carlo(site, when, **kw)
    try:
        api.STRAT_TAILS = TAILS
        on = api.monte_carlo(site, when, **kw)
    finally:
        api.STRAT_TAILS = None
    again = api.monte_carlo(site, when, **kw)
    x, y, z = (np.asarray(m.values("u"), float) for m in (base, on, again))
    assert np.array_equal(x, z)
    alt = base.mean["alt_m"].to_numpy()
    lo = alt <= 1600 + 18_000
    assert np.array_equal(x[:, lo], y[:, lo])
    assert not np.array_equal(x, y)
