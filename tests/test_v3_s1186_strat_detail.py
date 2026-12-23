"""V3 s1.186: opt-in detail between the served heights 18-34 km (tempest.output.strat_detail, api.STRAT_DETAIL)."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

from tempest.output import strat_detail as sd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "docs/ideas/upper_levels_2026-12-22/scripts_short_waves")
TAB = os.path.join(REF, "detail_grad.npz")
BUNDLE = os.path.join(ROOT, "models/global/strat_v1")
need = pytest.mark.skipif(not os.path.exists(TAB), reason="detail_grad.npz missing")
need_api = pytest.mark.skipif(not (os.path.exists(TAB) and os.path.exists(BUNDLE)), reason="detail table or strat bundle missing")


def _served(n=400, seed=0):
    b = sd.load(TAB)
    H = b["served"]
    r = np.random.default_rng(seed)
    T = 215 + 1.0 * (H - 18000) / 1000 + r.normal(0, 2, (n, 1)) + r.normal(0, .5, (n, len(H)))
    u, v = (np.cumsum(r.normal(0, 2, (n, len(H))), 1) for _ in range(2))
    return b, H, r.uniform(-90, 90, n), u, v, T


@need
def test_draw_matches_reference():
    sys.path.insert(0, REF)
    try:
        import detail_18_34 as ref
    finally:
        sys.path.remove(REF)
    b, H, lat, u, v, T = _served()
    rb = ref.load(TAB)
    a = sd.draw(b, lat, u, v, T, np.random.default_rng(5))
    c = ref.draw(rb, lat, u, v, T, np.random.default_rng(5))
    for x, y in zip(a, c):
        assert np.array_equal(x, y)
    z, TT = a[0], a[3]
    assert np.allclose(sd.pressure(z, TT, np.full(len(TT), 7500.)), ref.pressure(z, TT, np.full(len(TT), 7500.)))


@need
def test_apply_keeps_served_heights_and_outside_and_is_stable():
    b, H, lat, u, v, T = _served(200)
    zq = np.arange(0., 40001., 50.)
    cols = {k: np.stack([np.interp(zq, H, r) for r in x]) for k, x in (("u", u), ("v", v), ("temp", T))}
    cols["rho"] = np.full_like(cols["temp"], .05)
    cols["sos"] = np.sqrt(1.4 * 287.05 * cols["temp"])
    snap = {k: x.copy() for k, x in cols.items()}
    out, flag = sd.apply(b, cols, zq, 40.0, 7)
    assert flag == sd.FLAG
    assert all(np.array_equal(cols[k], snap[k]) for k in cols)                     # input not modified
    at = np.isin(zq, H)
    out_side = (zq < H[0]) | (zq > H[-1])
    for k in ("u", "v", "temp"):
        assert np.abs(out[k][:, at] - cols[k][:, at]).max() < 1e-6
        assert np.array_equal(out[k][:, out_side], cols[k][:, out_side])
        assert np.abs(out[k] - cols[k]).max() > 0
    m = (zq >= H[0]) & (zq <= H[-1])
    g = np.diff(out["temp"][:, m], axis=1) / 50.
    gs = np.diff(cols["temp"][:, m], axis=1) / 50.
    assert ((g > -sd.GAM - 1e-9) | (gs <= -sd.GAM)).all()
    assert np.allclose(out["rho"] * out["temp"], cols["rho"] * cols["temp"])
    again, _ = sd.apply(b, cols, zq, 40.0, 7)
    assert np.array_equal(again["u"], out["u"])
    other, _ = sd.apply(b, cols, zq, 40.0, 8)
    assert not np.array_equal(other["u"], out["u"])


@need
def test_apply_skips_short_columns():
    b, H, lat, u, v, T = _served(5)
    zq = np.arange(0., 30001., 100.)
    cols = {k: np.zeros((5, zq.size)) for k in ("u", "v", "temp")}
    out, flag = sd.apply(b, cols, zq, 10.0, 1)
    assert flag == sd.FLAG_SKIP and out is cols


@need_api
def test_api_flag_off_default_and_on_changes_only_18_34():
    from tempest_arknet import api
    assert api.STRAT_DETAIL is None
    site = api.LaunchSite("t", 40.0, -105.0, 1600.0)
    when = pd.Timestamp("2022-06-01 12:00", tz="UTC")
    kw = dict(tz="UTC", n=8, seed=3, top_m=1600 + 36_000, step_m=100, extension="balloon_msis", subgrid="raw")
    base = api.monte_carlo(site, when, **kw)
    plain = api.monte_carlo(site, when, **{k: x for k, x in kw.items() if k != "subgrid"})
    try:
        api.STRAT_DETAIL = TAB
        on = api.monte_carlo(site, when, **kw)
        on_plain = api.monte_carlo(site, when, **{k: x for k, x in kw.items() if k != "subgrid"})
    finally:
        api.STRAT_DETAIL = None
    again = api.monte_carlo(site, when, **kw)
    alt = base.mean["alt_m"].to_numpy()
    z = alt - 1600
    H = sd.load(TAB)["served"]
    inside = (z > 18_000) & (z < 34_000) & ~np.isin(np.round(z), H)
    for var in ("u", "v", "temp", "p"):
        x, y, w = (np.asarray(m.values(var), float) for m in (base, on, again))
        assert np.array_equal(x, w)
        assert np.array_equal(np.asarray(plain.values(var), float), np.asarray(on_plain.values(var), float))   # needs subgrid on
        out_side = (z < 18_000 - 1e-6) | (z > 34_000 + 1e-6)
        assert np.array_equal(x[:, out_side], y[:, out_side])
        if var == "p":
            assert np.array_equal(x, y)
        else:
            assert np.abs(x[:, np.isin(np.round(z), H)] - y[:, np.isin(np.round(z), H)]).max() < 1e-6
            assert np.abs(x[:, inside] - y[:, inside]).max() > 0
    assert sd.FLAG in on.info["quality"]
