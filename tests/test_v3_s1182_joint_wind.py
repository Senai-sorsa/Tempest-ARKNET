"""s1.182: api.UPPER_WIND_JOINT (opt-in) one joint u-v wind draw 36-64 km given each run's own 28-34 km wind."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from tempest_arknet import api
from tempest.output import upper_wind_joint as uwj

REF = Path(__file__).resolve().parents[1] / "docs/ideas/upper_levels_2026-12-22/scripts_short_waves"
BUNDLE = REF / "joint_wind.npz"
need = pytest.mark.skipif(not BUNDLE.exists(), reason="reference bundle joint_wind.npz not present")


def test_default_off():
    assert api.UPPER_WIND_JOINT is None


@need
def test_draw_matches_reference():
    spec = importlib.util.spec_from_file_location("jw_ref", REF / "joint_wind_v2.py")
    ref = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref)
    b = uwj.load(BUNDLE)
    rb = {k: v for k, v in np.load(BUNDLE).items()}
    g = np.random.default_rng(0)
    N, n = 5, 7
    lat = np.array([-60.0, -10.0, 20.0, 45.0, 70.0]); doy = np.array([15.0, 100.0, 200.0, 290.0, 350.0])
    mh = g.normal(0, 10, (N, 2, n, 29)); low = g.normal(0, 10, (N, 2, n, 4))
    a = uwj.draw(b, lat, doy, mh, mh[..., 0], low, np.random.default_rng(3))
    r = ref.draw(rb, lat, doy, mh, mh[..., 0], low, np.random.default_rng(3))
    assert np.array_equal(a, r)
    assert np.allclose(uwj.weights(lat, doy), ref.weights(lat, doy))


@need
def test_served_layers_and_seed():
    b = uwj.load(BUNDLE)
    h = np.arange(0.0, 90e3 + 1, 500.0)
    n = 3000
    u0 = np.tile(np.linspace(0, 40, h.size), (n, 1)); v0 = np.zeros_like(u0)
    u1, v1 = u0 + 1.0, v0 - 1.0                                   # stand-in for the spread / wave result
    u, v = uwj.served(u0, v0, u1, v1, h, 45.0, 30.0, 7, b)
    lo, top = h <= 34e3, h >= 68e3
    assert np.array_equal(u[:, lo], u1[:, lo]) and np.array_equal(v[:, top], v1[:, top])
    assert np.isfinite(u).all() and np.isfinite(v).all()
    j34, j36, j50 = (np.flatnonzero(h == z)[0] for z in (34.5e3, 36e3, 50e3))
    s = (u - u0).std(0)
    assert s[j34] < s[j36] and s[j50] > 1.0                        # ramp in from the knot, real spread mid-layer
    mid = (h >= 36e3) & (h <= 64e3)
    assert abs(float((u - u0)[:, mid].mean())) < 5.0               # sanity: the conditional mean shift stays a few m/s
    k66 = np.flatnonzero(h == 66e3)[0]                             # half-way in the fade
    assert np.allclose(u[:, k66], 0.5 * (u0[:, k66] + (u - u0)[:, np.flatnonzero(h == 64e3)[0]]) + 0.5 * u1[:, k66])
    a = uwj.served(u0, v0, u1, v1, h, 45.0, 30.0, 7, b)
    assert np.array_equal(a[0], u) and np.array_equal(a[1], v)
    assert not np.array_equal(uwj.served(u0, v0, u1, v1, h, 45.0, 30.0, 8, b)[0], u)


def test_load_rejects_bad_bundle(tmp_path):
    p = tmp_path / "bad.npz"
    np.savez(p, lo=np.arange(28, 35, 2), hi=np.arange(36, 65), C=np.zeros((9, 66, 66)), mm=np.zeros((9, 65)), k2=np.ones((9, 3)))
    with pytest.raises(ValueError):
        uwj.load(p)


@need
def test_upper_winds_joint_flag(monkeypatch):
    """flag off = old output bit for bit; on changes u, v only above the knot (temp never); missing bundle = unchanged plus a flag."""
    from tempest.output.strat_ext import EXT_M
    site = api.LaunchSite("t", 40.0, 0.0, 300.0)
    t = api.pd.Timestamp("2022-01-15 12:00", tz="UTC")
    k = len(EXT_M)
    strat = dict(T=np.full((3, k), 230.0), u=np.full((3, k), 5.0), v=np.zeros((3, k)), ext_m=EXT_M)
    alt = np.arange(0.0, 90e3 + 1, 1000.0) + 300.0
    cols = dict(u=np.ones((3, alt.size)), v=np.zeros((3, alt.size)), temp=np.full((3, alt.size), 250.0))
    info = dict(quality=[])
    f = lambda z: (np.full(np.size(z), 10.0), np.full(np.size(z), -2.0))
    monkeypatch.setattr(api, "_upper_wind_clim", lambda s, tt: (f, False))
    api._upper_wind_joint_bundle.cache_clear()
    base, i0 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    monkeypatch.setattr(api, "UPPER_WIND_JOINT", str(BUNDLE))
    new, i1 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    lo = alt <= site.elev_m + EXT_M[-1]
    top = alt >= site.elev_m + 68e3
    assert np.array_equal(new["temp"], base["temp"])
    for c in "uv":
        assert np.array_equal(new[c][:, lo], base[c][:, lo]) and np.array_equal(new[c][:, top], base[c][:, top])
        assert not np.array_equal(new[c][:, ~lo], base[c][:, ~lo]) and np.isfinite(new[c]).all()
    assert any("s1182" in q for q in i1["quality"]) and not any("s1182" in q for q in i0["quality"])
    monkeypatch.setattr(api, "UPPER_WIND_JOINT", "missing/joint_wind.npz")
    same, i2 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    assert np.array_equal(same["u"], base["u"]) and np.array_equal(same["v"], base["v"])
    assert "upper-wind-joint-bundle-unavailable-no-joint-draw" in i2["quality"]


BUNDLE3 = REF / "joint_wind_v3.npz"
need3 = pytest.mark.skipif(not BUNDLE3.exists(), reason="reference bundle joint_wind_v3.npz not present")


@need3
def test_v3_draw_matches_reference():
    """s1.182 v3: hi 36..77 km bundle; the module draws what the peer's joint_wind_v3.py draws, bit for bit."""
    spec = importlib.util.spec_from_file_location("jw_ref3", REF / "joint_wind_v3.py")
    ref = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref)
    b = uwj.load(BUNDLE3)
    assert b["hi"][-1] == 77 and b["C"].shape == (9, 92, 92)
    rb = {k: v for k, v in np.load(BUNDLE3).items()}
    g = np.random.default_rng(1)
    N, n = 5, 6
    lat = np.array([-70.0, -5.0, 0.0, 30.0, 55.0]); doy = np.array([3.0, 80.0, 181.0, 250.0, 364.0])
    mh = g.normal(0, 10, (N, 2, n, 42)); low = g.normal(0, 10, (N, 2, n, 4))
    a = uwj.draw(b, lat, doy, mh, mh[..., 0], low, np.random.default_rng(5))
    r = ref.draw(rb, lat, doy, mh, mh[..., 0], low, np.random.default_rng(5))
    assert np.array_equal(a, r)


@need3
def test_v3_served_no_fade():
    """v3 served: spread arm kept at and below 34 km only; above, u0 + joint departure, the 77 km departure held flat higher up."""
    b = uwj.load(BUNDLE3)
    h = np.arange(0.0, 90e3 + 1, 500.0)
    n = 2000
    u0 = np.tile(np.linspace(0, 40, h.size), (n, 1)); v0 = np.zeros_like(u0)
    u1, v1 = u0 + 1.0, v0 - 1.0
    u, v = uwj.served(u0, v0, u1, v1, h, -30.0, 200.0, 4, b)
    lo = h <= 34e3
    assert np.array_equal(u[:, lo], u1[:, lo]) and np.array_equal(v[:, lo], v1[:, lo])
    assert np.isfinite(u).all() and np.isfinite(v).all()
    d = u - u0
    j77 = np.flatnonzero(h == 77e3)[0]
    assert np.allclose(d[:, j77:], d[:, [j77]])                     # held flat above 77 km
    assert not np.allclose(u[:, h >= 68e3], u1[:, h >= 68e3])       # no hand-back to the spread arm
    assert d[:, (h >= 66e3) & (h <= 76e3)].std() > 1.0
    # v2 bundle still fades (unchanged path)
    b2 = uwj.load(BUNDLE) if BUNDLE.exists() else None
    if b2 is not None:
        u2, _ = uwj.served(u0, v0, u1, v1, h, -30.0, 200.0, 4, b2)
        assert np.array_equal(u2[:, h >= 68e3], u1[:, h >= 68e3])
