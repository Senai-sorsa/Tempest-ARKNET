"""V3 s1.183: opt-in learned links between heights for the 19-34 km sampler (strat_ext.links, api.STRAT_LINKS)."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

from tempest.output import strat_ext as se

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINKS = os.path.join(ROOT, "docs/ideas/upper_levels_2026-12-22/scripts_short_waves/strat_links.npz")
BUNDLE = os.path.join(ROOT, "models/global/strat_v2_fit2021")
need = pytest.mark.skipif(not (os.path.exists(LINKS) and os.path.exists(BUNDLE)), reason="links or strat bundle missing")


def _inputs(n=300, seed=0):
    r = np.random.default_rng(seed)
    top = {"u": r.normal(5, 10, (n, 3)), "v": r.normal(0, 5, (n, 3)), "T": r.normal(215, 8, (n, 3))}
    return r.uniform(-80, 80, n), r.uniform(-180, 180, n), np.datetime64("2019-03-01T12:00"), 100.0, top, r.normal(0, 10, (n, 2))


@need
def test_off_is_bit_for_bit():
    a, b = se.StratExt(BUNDLE), se.StratExt(BUNDLE, links=None)
    assert b.links is None
    x, y = a.sample(*_inputs(), seed=3), b.sample(*_inputs(), seed=3)
    for v in se.VARS:
        assert np.array_equal(x[v], y[v])


@need
def test_matches_reference_and_keeps_means():
    sys.path.insert(0, os.path.dirname(LINKS))
    import strat_links as ref
    ext, on = se.StratExt(BUNDLE), se.StratExt(BUNDLE, links=LINKS)
    lat, lon, t, el, top, q = _inputs(5000)          # over one chunk of 4096
    got = on.sample(lat, lon, t, el, top, q, seed=7)
    want = ref.sample(ext, ref.load(LINKS), lat, lon, t, el, top, q, seed=7)
    for v in se.VARS:
        np.testing.assert_allclose(got[v], want[v], rtol=0, atol=5e-5)   # the reference keeps y in float32
    C = se.links(on.links, se.features(lat, lon, t, el, top, q)[:50], ext.predict(se.features(lat, lon, t, el, top, q))[1][:50])
    np.testing.assert_allclose(np.diagonal(C, 0, 1, 2), 1.0, atol=1e-6)
    # same means: the average over many seeds of on and off agree to noise
    off = ext.sample(lat[:1].repeat(4000), lon[:1].repeat(4000), t, el, {k: v[:1].repeat(4000, 0) for k, v in top.items()}, q[:1].repeat(4000, 0), seed=1)
    onn = on.sample(lat[:1].repeat(4000), lon[:1].repeat(4000), t, el, {k: v[:1].repeat(4000, 0) for k, v in top.items()}, q[:1].repeat(4000, 0), seed=1)
    for v in se.VARS:
        assert np.abs(off[v].mean(0) - onn[v].mean(0)).max() < 0.25 * off[v].std(0).max()


def test_api_flag_off_by_default():
    from tempest_arknet import api
    assert api.STRAT_LINKS is None


def test_api_flag_routes_to_links(monkeypatch):
    from tempest_arknet import api
    seen = []

    class Ext:
        gates = {"status": "x"}

        def sample(self, lat, lon, when, elev, top, q, seed=0):
            return {v: np.zeros((len(top["T"]), len(se.EXT_M))) for v in se.VARS}

    def fake(b, links=None):
        seen.append(links)
        return Ext()
    monkeypatch.setattr(api, "_strat_ext", fake)
    site = api.LaunchSite("t", 30.0, -100.0, 0.0)
    n = 4
    atm = {c: np.zeros((n, len(api._core.HEIGHTS))) for c in ("u", "v", "T")}
    t = pd.Timestamp(2019, 3, 1, 12, tz="UTC")
    api._balloon_extension(site, t, atm, 0)
    monkeypatch.setattr(api, "STRAT_LINKS", "some/links.npz")
    api._balloon_extension(site, t, atm, 0)
    assert seen == [None, "some/links.npz"]
