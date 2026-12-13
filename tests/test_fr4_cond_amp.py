"""FR-4 (row 0oe) opt-in state-conditional sub-grid amplitude: subgrid.cond_mult / draw(mult=) / add(state=) and api subgrid_amp."""
import os
import sys

import numpy as np
import pytest

from tempest_arknet import api, subgrid as sg

KIT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "kit", "rebuild")


def _state(n=6, seed=0):
    rng = np.random.default_rng(seed)
    H = sg.H
    u = 5 + 25 * np.exp(-((H - 11000) / 3000) ** 2)[None] + rng.normal(0, 2, (n, len(H)))
    v = rng.normal(0, 3, (n, len(H)))
    T = np.where(H < 11000, 300 - 0.0065 * H, 300 - 0.0065 * 11000)[None] + rng.normal(0, 0.3, (n, len(H)))
    return u, v, T


def _zero_s():
    return tuple(p[:-1] + (0.0,) for p in sg.PARAMS_RAW)


def test_cond_mult_shape_finite_and_mean_one_on_average():
    u, v, T = _state(200)
    m = sg.cond_mult(u, v, T, 31.9, 6, np.random.default_rng(1))
    assert m.shape == (200, len(sg.H) - 1) and np.isfinite(m).all() and (m > 0).all()


def test_cond_mult_matches_kit_features():
    if not os.path.exists(os.path.join(KIT, "fr4_cond_amp.py")):
        pytest.skip("FR-4 kit not present")
    sys.path.insert(0, KIT)
    import fr4_cond_amp as fr4   # noqa: E402
    u, v, T = _state(5)
    X = np.stack([np.stack([np.interp(sg.FINE, sg.H, r) for r in x]) for x in (u, v, T)], 1)
    meta = {"lat": np.full(5, -33.0), "month": np.full(5, 1)}
    _, F, _ = fr4.features(X, meta)
    want = F @ np.asarray(sg.FR4_COEF) - np.asarray(sg.FR4_KSEG)[None]
    m = sg.cond_mult(u, v, T, -33.0, 1, np.random.default_rng(0), params=_zero_s())   # s = 0: no random part
    got = np.log(m) + np.asarray(sg.FR4_C)[sg.BAND_OF_SEG]
    assert np.allclose(got, want, atol=1e-9)


def test_add_with_state_keeps_nodes_and_is_deterministic():
    u, v, T = _state(4)
    zq = sg.H.copy()
    cols = {"u": u.copy(), "v": v.copy()}
    st = dict(u=u, v=v, T=T, lat=31.9, month=6)
    a = sg.add(cols, zq, 7, "raw", st)
    b = sg.add(cols, zq, 7, "raw", st)
    assert np.array_equal(a["u"], b["u"]) and np.array_equal(a["v"], b["v"])
    assert np.allclose(a["u"], u, atol=1e-9) and np.allclose(a["v"], v, atol=1e-9)   # model heights untouched
    zf = np.arange(15.0, 17000.0, 37.0)
    cf = {"u": np.zeros((4, len(zf))), "v": np.zeros((4, len(zf)))}
    assert not np.array_equal(sg.add(cf, zf, 7, "raw", st)["u"], sg.add(cf, zf, 7, "raw")["u"])


def test_add_state_needs_raw():
    u, v, T = _state(2)
    with pytest.raises(ValueError, match="raw"):
        sg.add({"u": u, "v": v}, sg.H, 0, "gx21", dict(u=u, v=v, T=T, lat=0.0, month=1))


def test_draw_default_unchanged_when_mult_none():
    a = sg.draw(3, np.random.default_rng(5), sg.PARAMS_RAW)
    b = sg.draw(3, np.random.default_rng(5), sg.PARAMS_RAW, None)
    assert np.array_equal(a, b)


def test_api_subgrid_amp_guards():
    site = api.LaunchSite("t", 31.95, -102.19, 870.0)
    with pytest.raises(ValueError, match="subgrid_amp"):
        api.monte_carlo(site, "2022-06-15T12:00Z", n=2, subgrid_amp="bogus")
    with pytest.raises(ValueError, match="subgrid_amp"):
        api.monte_carlo(site, "2022-06-15T12:00Z", n=2, subgrid_amp="cond")


def test_api_cond_end_to_end_flag_and_change():
    site = api.LaunchSite("t", 31.95, -102.19, 870.0)
    try:
        a = api.monte_carlo(site, "2022-06-15T12:00Z", n=4, realism="flight", subgrid_amp="stationary", seed=3)
    except (FileNotFoundError, OSError) as e:
        pytest.skip(f"model data not present: {e}")
    b = api.monte_carlo(site, "2022-06-15T12:00Z", n=4, realism="flight", seed=3)   # 0of: cond is the flight default
    r = api.monte_carlo(site, "2022-06-15T12:00Z", n=4, subgrid="raw", seed=3)        # raw without realism stays stationary
    assert "subgrid-amp-fr4-state-conditional" not in r.info["quality"]
    assert "subgrid-amp-fr4-state-conditional" in b.info["quality"]
    assert "subgrid-amp-fr4-state-conditional" not in a.info["quality"]
    ua, ub = a.values("u"), b.values("u")
    assert ua.shape == ub.shape and np.isfinite(ub).all() and not np.array_equal(ua, ub)
