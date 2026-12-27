"""mr.06 (one pressure integration), mr.07 (day-mean blend), mr.08 (pad-height wind), mr.54 (wider wind kernel) and the new kinds of the
sl.0x screens: off = untouched, on = what the comments say."""
import os
import sys

import numpy as np
import pytest

sys.path[:0] = ["scripts/global"]
import tempest_arknet.api as A
from tempest.output import global_atmosphere as G
from tempest.output import site_shift as SS
from tempest.output import upper_wind_joint as U

SITE = dict(lat=40.0, lon=-100.0, elev=700.0, t="2020-07-15 18:00")
needs_bundle = pytest.mark.skipif(not os.path.exists("models/global/bundle_v3/clim_2deg.npz"), reason="served bundle not here")


def test_everything_is_off_by_default():
    assert A.HYDRO_COLUMN_M is None and A.PAD_WIND_SHIFT is False and G.BLEND_DAY_MEAN is None and U.KERNEL_WIDTH == 1


# ---------- mr.54 ----------
def test_kernel_width():
    la, dy = np.random.default_rng(0).uniform(-90, 90, 300), np.random.default_rng(1).uniform(1, 366, 300)
    assert np.array_equal(U.weights(la, dy), U._weights(la, dy)) and np.array_equal(U.weights(la, dy, 1), U._weights(la, dy))
    for k in (1.5, 2, 3):
        w = U.weights(la, dy, k)
        assert (w >= 0).all() and np.allclose(w.sum(1), 1) and not np.allclose(w, U._weights(la, dy))
        assert np.abs(U.weights([-.01], [100], k) - U.weights([.01], [100], k)).max() < .01        # over the equator
        assert np.abs(U.weights([50], [365.2], k) - U.weights([50], [.01], k)).max() < .02         # over new year
    for bad in (.5, 0, np.nan, np.inf):
        with pytest.raises(ValueError):
            U.weights(la, dy, bad)


# ---------- mr.06 ----------
def test_one_integration_is_hydrostatic_and_step_free():
    from tempest_weather import _core
    z = np.arange(18000., 85001., 250.); T = 250 + 30 * np.sin(z / 9000)[None] + np.array([[0.], [5.]]); p = G.hydrostatic_lnp(z, T, np.log([7500., 7600.]))
    g = _core.G0 * (_core.R_EARTH / (_core.R_EARTH + (z[1:] + z[:-1]) / 2)) ** 2
    assert np.abs(np.diff(p, axis=1) + g * 250 / (_core.RD * (T[:, 1:] + T[:, :-1]) / 2)).max() < 1e-9
    got = {s: G.hydrostatic_at(z, T, p, np.arange(18000., 80001., s)) for s in (100., 250., 1000.)}
    assert np.allclose(got[250.][1], p[:, :len(got[250.][1][0])], atol=1e-12)
    assert np.abs(got[100.][1][:, ::10] - got[1000.][1]).max() < 1e-9 and np.abs(got[250.][1][:, ::4] - got[1000.][1]).max() < 1e-9
    with pytest.raises(ValueError):
        G.hydrostatic_lnp(z[::-1], T, [9., 9.])
    with pytest.raises(ValueError):
        G.hydrostatic_at(z, T, p, np.array([90000.]))


def run(**kw):
    mc = A.monte_carlo(A.LaunchSite("x", SITE["lat"], SITE["lon"], SITE["elev"]), SITE["t"], "UTC", **{**dict(n=8, seed=3, top_m=80000., step_m=500., obs=False), **kw})
    return mc.mean["alt_m"].to_numpy(float), {k: np.asarray(mc.values(k)) for k in ("u", "v", "temp", "p", "rho")}, mc


@needs_bundle
def test_column_and_pad_wind_in_the_package(monkeypatch):
    z, a, _ = run(); low = z <= SITE["elev"] + 18000
    monkeypatch.setattr(A, "HYDRO_COLUMN_M", 250.); _, b, _ = run()
    assert all(np.array_equal(a[k][:, low], b[k][:, low]) for k in a) and not np.array_equal(a["p"], b["p"]) and all(np.array_equal(a[k], b[k]) for k in "uv")
    monkeypatch.setattr(A, "HYDRO_COLUMN_M", None); _, c, _ = run()
    assert all(np.array_equal(a[k], c[k]) for k in a)
    monkeypatch.setattr(A, "PAD_WIND_SHIFT", True); _, d, _ = run(top_m=15000.); monkeypatch.setattr(A, "PAD_WIND_SHIFT", False); zz, e, _ = run(top_m=15000.)
    assert np.array_equal(d["temp"], e["temp"]) and np.array_equal(d["u"][:, zz <= SITE["elev"] + 1000], e["u"][:, zz <= SITE["elev"] + 1000])
    monkeypatch.setattr(A, "HYDRO_COLUMN_M", -1.)
    with pytest.raises(ValueError):
        run()


# ---------- mr.08 ----------
def test_pad_wind():
    H, n = SS.H, SS.NH; x = np.random.default_rng(0).normal(size=(5, 179)); x[:, :n] = .002 * H + 3; x[:, n:2 * n] = -.001 * H
    assert A._pad_wind(x, 0) is x and A._pad_wind(x, None) is x
    y = A._pad_wind(x, 700.); lo, hi = H <= 1500, (H >= 3000) & (H <= 17000)
    assert np.array_equal(y[:, :n][:, lo], x[:, :n][:, lo]) and np.array_equal(y[:, 2 * n:], x[:, 2 * n:])
    assert np.allclose(y[:, :n][:, hi], .002 * (H[hi] + 700) + 3) and np.allclose(y[:, n:2 * n][:, hi], -.001 * (H[hi] + 700))
    assert np.isfinite(A._pad_wind(x, -3000.)).all()


# ---------- mr.07 ----------
def test_day_mean_weight():
    from tempest.profiles.to_heights import HEIGHTS
    w = G.day_mean_weight(); h = np.asarray(HEIGHTS, float); assert w.shape == (179,) and w[-3:].tolist() == [1, 0, 1]
    q = w[:len(h)]; assert (q[h <= 1000] == 1).all() and (q[h >= 3000] == 0).all() and (np.diff(q) <= 0).all()


@needs_bundle
def test_day_mean_blend_leaves_the_main_draws(monkeypatch):
    from tempest.profiles.to_heights import HEIGHTS
    ga = G.GlobalAtmosphere(); h = np.asarray(HEIGHTS, float); hi = np.flatnonzero(np.tile(h >= 3000, 4))
    f = lambda: np.asarray(ga.sample(SITE["lat"], SITE["lon"], SITE["t"], 199, 5)[0])
    a = f(); monkeypatch.setattr(G, "BLEND_DAY_MEAN", 1.0); b = f(); monkeypatch.setattr(G, "BLEND_DAY_MEAN", None); c = f()
    assert np.array_equal(a, c) and np.array_equal(a[:, hi], b[:, hi]) and not np.array_equal(a[:, :5], b[:, :5]) and np.isfinite(b).all()
    monkeypatch.setattr(G, "BLEND_DAY_MEAN", 9.0)
    with pytest.raises(ValueError):
        f()


# ---------- s1.226 ----------
def test_balloon_mixed_layer_depth():
    from v3_s1226_blcap import depth, median_change
    H = np.array([10., 100, 500, 1000, 2000, 3000]); T = np.tile(300 - 9.8e-3 * H, (4, 1)); T[0, 4:] += 5; T[1, 0] = np.nan; T[1, 5] += 2; T[2, 1] = np.nan
    d = depth(H, T); assert np.isclose(d[0], 1200) and np.isclose(d[1], 2500) and np.isnan(d[2]) and np.isnan(d[3])
    a = np.arange(1., 41); m = median_change(a, a / 2, np.repeat(np.arange(8), 5)); assert np.allclose(m, -50)
