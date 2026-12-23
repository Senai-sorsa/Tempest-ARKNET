"""s1.194: api.UPPER_WIND_JOINT_FORM = "v5" (opt-in) blends the joint wind draw's cells after they answer, not before."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

from tempest_arknet import api
from tempest.output import upper_wind_joint as uwj

REF = Path(__file__).resolve().parents[1] / "docs/ideas/upper_levels_2026-12-22/scripts_short_waves"
B3, B4 = REF / "joint_wind_v3.npz", REF / "joint_wind_v4.npz"
need = pytest.mark.skipif(not (B3.exists() and (REF / "joint_wind_v5.py").exists()), reason="reference v3 bundle / joint_wind_v5.py not present")


def _ref():
    sys.path.insert(0, str(REF))
    try:
        spec = importlib.util.spec_from_file_location("jw_ref5", REF / "joint_wind_v5.py")
        ref = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ref)
    finally:
        sys.path.remove(str(REF))
    return ref


def test_default_off():
    assert api.UPPER_WIND_JOINT_FORM == "v3" and uwj.FORM == "v3"


@need
def test_draw_v5_matches_reference():
    ref = _ref()
    b = uwj.load(B3); rb = {k: v for k, v in np.load(B3).items()}
    g = np.random.default_rng(2)
    N, n = 5, 6
    lat = np.array([-70.0, -5.0, 0.0, 37.3, 55.0]); doy = np.array([3.0, 80.0, 181.0, 15.0, 364.0])
    mh = g.normal(0, 10, (N, 2, n, 42)); low = g.normal(0, 10, (N, 2, n, 4))
    a = uwj.draw_v5(b, lat, doy, mh, mh[..., 0], low, np.random.default_rng(7))
    r = ref.draw(rb, lat, doy, mh, mh[..., 0], low, np.random.default_rng(7))
    assert np.array_equal(a, r)
    p, q = uwj.parts(b), ref.parts(rb)
    assert all(np.array_equal(x, y) for x, y in zip(p, q))


@need
def test_pure_cell_mean_equals_v3_and_mean_v5_matches_draw():
    """in a pure cell both forms give the same conditional mean (v3 inverts the one covariance, v5 solves with it)."""
    b = uwj.load(B3); nh = 42; IL, IH = uwj._idx(nh)
    lat, doy = np.array([62.5]), np.array([0.5 * 30.44])             # far belt centre, mid-January: one cell
    w = uwj.weights(lat, doy)[0]; assert np.isclose(w.max(), 1.0)
    C = np.tensordot(w, b["C"].astype(float), 1); mm = w @ b["mm"]
    H3 = C[np.ix_(IH, IL)] @ np.linalg.inv(C[np.ix_(IL, IL)] + np.eye(2 * uwj.NL))
    a = np.random.default_rng(0).normal(0, 8, (1, 2 * uwj.NL))
    m3 = (a - mm[IL]) @ H3.T
    assert np.allclose(uwj.mean_v5(b, lat, doy, a), m3, atol=1e-8)
    # mean_v5 is the noise-free part of draw_v5: average of many members tends to it
    low = np.zeros((1, 2, 4000, 4)); low[0, :, :, :] = a.reshape(2, 4)[:, None, :]
    mh = np.zeros((1, 2, 4000, nh))
    d = uwj.draw_v5(b, np.array([40.0]), doy, mh, mh[..., 0], low, np.random.default_rng(1))
    mv = uwj.mean_v5(b, np.array([40.0]), doy, a)[0].reshape(2, nh)
    assert np.abs(d[0].mean(1) - mv).max() < 1.0


@need
def test_served_v5_smooth_in_latitude_fixed_seed():
    """the repair: one member with a fixed seed changes smoothly over 0.2 deg of latitude near the 37.5 deg belt centre."""
    b = uwj.load(B3)
    h = np.arange(0.0, 90e3 + 1, 1000.0)
    u0 = np.tile(np.linspace(0, 40, h.size), (3, 1)); v0 = np.zeros_like(u0) + 5.0
    steps = {}
    for form in ("v3", "v5"):
        o = np.stack([np.stack(uwj.served(u0, v0, u0 + 1, v0 - 1, h, la, 15.0, 11, b, form=form)) for la in np.arange(30.0, 45.01, 0.2)])
        steps[form] = float(np.abs(np.diff(o[..., h > 36e3], axis=0)).max())
    assert steps["v5"] < 0.5 < steps["v3"]
    with pytest.raises(ValueError):
        uwj.served(u0, v0, u0, v0, h, 40.0, 15.0, 1, b, form="v4")


@need
def test_api_form_flag(monkeypatch):
    """FORM "v3" = s1.182 path bit for bit; "v5" changes u, v only above the knot, never temp."""
    from tempest.output.strat_ext import EXT_M
    site = api.LaunchSite("t", 37.0, 0.0, 300.0)
    t = api.pd.Timestamp("2022-01-15 12:00", tz="UTC")
    k = len(EXT_M)
    strat = dict(T=np.full((3, k), 230.0), u=np.full((3, k), 5.0), v=np.zeros((3, k)), ext_m=EXT_M)
    alt = np.arange(0.0, 90e3 + 1, 1000.0) + 300.0
    cols = dict(u=np.ones((3, alt.size)), v=np.zeros((3, alt.size)), temp=np.full((3, alt.size), 250.0))
    info = dict(quality=[])
    f = lambda z: (np.full(np.size(z), 10.0), np.full(np.size(z), -2.0))
    monkeypatch.setattr(api, "_upper_wind_clim", lambda s, tt: (f, False))
    api._upper_wind_joint_bundle.cache_clear()
    monkeypatch.setattr(api, "UPPER_WIND_JOINT", str(B3))
    base, _ = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    monkeypatch.setattr(api, "UPPER_WIND_JOINT_FORM", "v3")
    same, _ = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    assert all(np.array_equal(same[c], base[c]) for c in ("u", "v", "temp"))
    monkeypatch.setattr(api, "UPPER_WIND_JOINT_FORM", "v5")
    new, _ = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    lo = alt <= site.elev_m + EXT_M[-1]
    assert np.array_equal(new["temp"], base["temp"])
    for c in "uv":
        assert np.array_equal(new[c][:, lo], base[c][:, lo]) and not np.array_equal(new[c][:, ~lo], base[c][:, ~lo]) and np.isfinite(new[c]).all()
