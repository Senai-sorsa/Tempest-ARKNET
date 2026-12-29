"""V3 mr.51 (task_078): unit tests for opt-in pad_wind in tempest_arknet/api.py."""
import numpy as np
import pandas as pd
import pytest

import tempest_arknet.api as api
from tempest.profiles.to_heights import HEIGHTS

H = np.asarray(HEIGHTS, float)
NH = len(H)
LAUNCH_T = pd.Timestamp("2026-06-15T12:00:00Z")


def _synthetic_atm(n=100, seed=0):
    rng = np.random.default_rng(seed)
    z_corr = np.exp(-np.abs(H[:, None] - H[None, :]) / 2000.0)
    L = np.linalg.cholesky(z_corr + 1e-6 * np.eye(NH))
    u = 5.0 + rng.standard_normal((n, NH)) @ L.T * 3.0
    v = -2.0 + rng.standard_normal((n, NH)) @ L.T * 3.0
    T = np.linspace(295.0, 210.0, NH)[None, :] + rng.standard_normal((n, NH)) @ L.T * 2.0
    return dict(u=u, v=v, T=T, RH=np.full((n, NH), 50.0), t2m=T[:, 0], sp=np.full(n, 101325.0), rh2m=np.full(n, 50.0))


def test_pad_wind_moves_members_respects_sd_and_leaves_above_6km_exact():
    atm = _synthetic_atm(200, seed=1)
    obs_small = dict(u=11.0, v=3.0, sd=0.5, time_utc="2026-06-15T11:45:00Z")
    obs_large = dict(u=11.0, v=3.0, sd=3.0, time_utc="2026-06-15T11:45:00Z")
    out_s, flag_s = api._apply_pad_wind(atm, LAUNCH_T, seed=7, pad_wind=obs_small)
    out_l, flag_l = api._apply_pad_wind(atm, LAUNCH_T, seed=7, pad_wind=obs_large)
    assert flag_s == "pad-wind-update-mr51" and flag_l == "pad-wind-update-mr51"
    mu0 = atm["u"][:, 0].mean()
    assert abs(out_s["u"][:, 0].mean() - 11.0) < abs(out_l["u"][:, 0].mean() - 11.0) < abs(mu0 - 11.0)
    hi = H >= 6000.0
    assert np.array_equal(out_s["u"][:, hi], atm["u"][:, hi])
    assert np.array_equal(out_s["v"][:, hi], atm["v"][:, hi])
    assert np.array_equal(out_s["T"][:, hi], atm["T"][:, hi])
    out_s2, _ = api._apply_pad_wind(atm, LAUNCH_T, seed=7, pad_wind=obs_small)
    assert np.array_equal(out_s["u"], out_s2["u"]) and np.array_equal(out_s["v"], out_s2["v"])


def test_pad_wind_gate_refuses_bad_30ms_reading_bit_for_bit():
    atm = _synthetic_atm(200, seed=2)
    out, flag = api._apply_pad_wind(atm, LAUNCH_T, seed=3, pad_wind=dict(u=38.0, v=-2.0, sd=1.0, time_utc="2026-06-15T11:50:00Z"))
    assert flag == "pad-wind-refused-gate"
    assert np.array_equal(out["u"], atm["u"]) and np.array_equal(out["v"], atm["v"]) and np.array_equal(out["T"], atm["T"])


def test_pad_wind_rejects_invalid_inputs():
    atm = _synthetic_atm(50, seed=3)
    with pytest.raises(ValueError, match="finite"):
        api._apply_pad_wind(atm, LAUNCH_T, 1, dict(u=np.nan, v=0.0, sd=1.0, time_utc="2026-06-15T12:00:00Z"))
    with pytest.raises(ValueError, match="sd"):
        api._apply_pad_wind(atm, LAUNCH_T, 1, dict(u=5.0, v=0.0, sd=0.1, time_utc="2026-06-15T12:00:00Z"))
    with pytest.raises(ValueError, match="speed"):
        api._apply_pad_wind(atm, LAUNCH_T, 1, dict(u=65.0, v=0.0, sd=1.0, time_utc="2026-06-15T12:00:00Z"))
    with pytest.raises(ValueError, match="min"):
        api._apply_pad_wind(atm, LAUNCH_T, 1, dict(u=5.0, v=0.0, sd=1.0, time_utc="2026-06-15T10:30:00Z"))
    with pytest.raises(ValueError, match="height_m"):
        api._apply_pad_wind(atm, LAUNCH_T, 1, dict(u=5.0, v=0.0, sd=1.0, time_utc="2026-06-15T12:00:00Z", height_m=500.0))


def test_pad_wind_height_interpolation_and_balloon_ordering(monkeypatch):
    call_order = []
    atm0 = _synthetic_atm(60, seed=4)
    x0 = np.concatenate([atm0["u"], atm0["v"], atm0["T"], atm0["RH"], atm0["t2m"][:, None], atm0["sp"][:, None], atm0["rh2m"][:, None]], axis=1)

    class FakeGA:
        def sample(self, *a, **k):
            return x0.copy(), dict(aoa="in", dz_m=0.0)

    monkeypatch.setattr(api, "_global_runtime", lambda b: FakeGA())
    monkeypatch.setattr(api, "_global_gust", lambda *a, **k: (None, None))
    orig_apply = api._apply_pad_wind

    def fake_launch_day(atm, *a, **k):
        call_order.append("balloon")
        return dict(atm, u=atm["u"] + 1.0), "launch-day-balloon-ok"

    def wrapped_pad(atm, *a, **k):
        call_order.append("pad_wind")
        return orig_apply(atm, *a, **k)

    monkeypatch.setattr(api, "_launch_day", fake_launch_day)
    monkeypatch.setattr(api, "_apply_pad_wind", wrapped_pad)

    site = api.LaunchSite("TestPad", 32.0, -106.0, 100.0)
    a_none, _ = api._global_climate_set(site, LAUNCH_T, 60, seed=5)
    a_none2, _ = api._global_climate_set(site, LAUNCH_T, 60, seed=5, pad_wind=None)
    assert np.array_equal(a_none["u"], a_none2["u"])

    pw = dict(u=8.0, v=-1.0, sd=1.0, time_utc="2026-06-15T11:55:00Z", height_m=30.0)
    _, info_both = api._global_climate_set(site, LAUNCH_T, 60, seed=5, balloon={"dummy": True}, pad_wind=pw)
    assert call_order == ["balloon", "pad_wind"]
    assert "launch-day-balloon-ok" in info_both["quality"]
    assert "pad-wind-update-mr51" in info_both["quality"]
