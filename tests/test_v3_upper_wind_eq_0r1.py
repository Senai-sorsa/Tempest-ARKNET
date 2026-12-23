"""0r1: opt-in tropical MERRA-2 wind climatology blend of the api upper-wind layer (UPPER_WIND_EQ)."""
import numpy as np
import pandas as pd
import pytest

from tempest_arknet import api


def _bundle(path, u0=20.0):
    z = np.arange(34000.0, 76001.0, 2000.0)
    lat = np.arange(-26.0, 26.1, 2.0)
    lon = np.arange(-180.0, 180.0, 2.5)
    u = np.full((12, 2, z.size, lat.size, lon.size), u0, np.float32)
    v = np.full_like(u, -5.0)
    u[2, 1, :, 13, 72] = 40.0                                    # March, 12 UTC, lat 0, lon 0
    d = path / "eq"
    d.mkdir()
    np.savez(d / "upper_wind_eq.npz", u=u, v=v, z=z, lat=lat, lon=lon, hours=np.array([0, 12]), fit_last=np.array(2021))
    return str(d)


@pytest.fixture
def eqb(tmp_path, monkeypatch):
    b = _bundle(tmp_path)
    monkeypatch.setattr(api, "UPPER_WIND_EQ_BUNDLE", b)
    api._upper_wind_eq_bundle.cache_clear()
    yield b
    api._upper_wind_eq_bundle.cache_clear()


def test_default_off():
    # 0r1 MERRA-2 judge PASS but 0r3 WIRA-C outside check FAIL -> stays opt-in
    assert api.UPPER_WIND_EQ is False
    assert api.UPPER_WIND_EQ_BUNDLE == "models/global/upper_wind_eq_v1"


def test_eq_lookup_and_taper(eqb):
    t = pd.Timestamp("2022-03-10 12:00", tz="UTC")
    z, u, v, w = api._upper_wind_eq(api.LaunchSite("a", 0.0, 0.0, 0.0), t, eqb)
    assert w == 1.0 and np.allclose(u, 40.0) and np.allclose(v, -5.0)
    _, u2, _, _ = api._upper_wind_eq(api.LaunchSite("a", 0.0, 1.25, 0.0), t, eqb)      # half a cell east
    assert np.allclose(u2, 30.0)
    _, u3, _, _ = api._upper_wind_eq(api.LaunchSite("a", 0.0, 0.0, 0.0), pd.Timestamp("2022-03-10 01:00", tz="UTC"), eqb)
    assert np.allclose(u3, 20.0)                                 # 00 UTC slice
    assert api._upper_wind_eq(api.LaunchSite("a", 20.0, 0.0, 0.0), t, eqb)[3] == 0.5
    assert api._upper_wind_eq(api.LaunchSite("a", -30.0, 0.0, 0.0), t, eqb) is None


def _prof(lat, **kw):
    return api.profile(api.LaunchSite("t", lat, 10.0, 0.0), "2022-03-01 12:00", tz="UTC", n=6, seed=1, step_m=2000, top_m=80000, **kw)


def test_api_opt_in(eqb, monkeypatch):
    monkeypatch.setattr(api, "UPPER_WIND_EQ", False)                              # 0r1 flip: reference = blend off
    a0, a50 = _prof(0.0), _prof(50.0)
    monkeypatch.setattr(api, "UPPER_WIND_EQ", True)
    b0, b50 = _prof(0.0), _prof(50.0)
    z = a0.mean.alt_m.to_numpy()
    lo = z <= 34_100
    assert np.array_equal(b50.mean.u.to_numpy(), a50.mean.u.to_numpy())          # outside the tropics: unchanged
    assert np.array_equal(b0.mean.u[lo].to_numpy(), a0.mean.u[lo].to_numpy())     # below the knot: unchanged
    assert np.array_equal(b0.mean.temp.to_numpy(), a0.mean.temp.to_numpy())
    mid = (z > 50_000) & (z < 70_000)
    assert not np.allclose(b0.mean.v[mid], a0.mean.v[mid])
    assert np.allclose(b0.mean.v[(z > 60_000) & (z < 76_000)], -5.0, atol=1.5)    # knot offset gone -> bundle v
    assert any("tropics-merra2" in q for q in b0.info["quality"])


def test_api_missing_bundle(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "UPPER_WIND_EQ_BUNDLE", str(tmp_path / "none"))
    api._upper_wind_eq_bundle.cache_clear()
    a = _prof(0.0)
    monkeypatch.setattr(api, "UPPER_WIND_EQ", True)
    b = _prof(0.0)
    api._upper_wind_eq_bundle.cache_clear()
    assert np.array_equal(a.mean.u.to_numpy(), b.mean.u.to_numpy())
    assert any("upper-wind-eq-bundle-unavailable" in q for q in b.info["quality"])
