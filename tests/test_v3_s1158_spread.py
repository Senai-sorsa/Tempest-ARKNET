"""s1.158 / s1.159: api.UPPER_WIND_SPREAD (opt-in) top-up noise above the 34 km knot."""
import numpy as np
import pytest

from tempest_arknet import api


def _bundle(tmp_path, sd=4.0):
    d = tmp_path / "sp"
    d.mkdir()
    z = np.arange(36e3, 76e3 + 1, 2e3)
    np.savez(d / "upper_wind_spread.npz", z_m=z, zone_edges=np.array([15.0, 40.0, 60.0]), ramp_m=np.array(2000.0),
             v=np.full((16, z.size), sd), u=np.zeros((16, z.size)), u_const=np.full((16, z.size), sd),
             chol_u=np.eye(z.size), chol_v=np.linalg.cholesky(np.exp(-0.5 * ((z[:, None] - z) / 6e3) ** 2) + 1e-9 * np.eye(z.size)))
    api._upper_wind_spread_bundle.cache_clear()
    return str(d)


def test_default_off():
    assert api.UPPER_WIND_SPREAD is None


def test_cell():
    e = [15.0, 40.0, 60.0]
    assert api.upper_wind_spread_cell(50.0, 0, e) == 2 * 4 + 0        # north, January: DJF
    assert api.upper_wind_spread_cell(-50.0, 0, e) == 2 * 4 + 2       # south, January: shifted to JJA
    assert api.upper_wind_spread_cell(5.0, 6, e) == 0 * 4 + 2
    assert api.upper_wind_spread_cell(70.0, 9, e) == 3 * 4 + 3


def test_topup_shape_ramp_and_spread(tmp_path):
    B = api._upper_wind_spread_bundle(_bundle(tmp_path))
    alt = np.arange(0.0, 90e3 + 1, 500.0)
    x = np.tile(np.linspace(0, 30, alt.size), (4000, 1))
    y = api.upper_wind_topup(x, alt, 34e3, 45.0, 6, 7, 1, B, "v")
    lo = alt <= 34e3
    assert np.array_equal(y[:, lo], x[:, lo])
    sd = (y - x).std(0)
    assert abs(sd[alt == 35e3][0] - 2.0) < 0.15                       # half way up the 2 km ramp
    assert np.all(np.abs(sd[alt >= 36e3] - 4.0) < 0.25)               # full table above the ramp, held above 76 km
    assert np.array_equal(y, api.upper_wind_topup(x, alt, 34e3, 45.0, 6, 7, 1, B, "v"))   # same seed, same draw
    assert not np.array_equal(y, api.upper_wind_topup(x, alt, 34e3, 45.0, 6, 8, 1, B, "v"))
    assert np.array_equal(api.upper_wind_topup(x, alt, 34e3, 45.0, 6, 7, 0, B, "u"), x)   # zero table: unchanged


def test_upper_winds_flag(tmp_path, monkeypatch):
    """flag off = the old function bit for bit; flag on changes only u, v above the knot, and only the keyed winds."""
    from tempest.output.strat_ext import EXT_M
    site = api.LaunchSite("t", 40.0, 0.0, 0.0)
    t = api.pd.Timestamp("2022-07-15 12:00", tz="UTC")
    k = len(EXT_M)
    strat = dict(T=np.full((3, k), 230.0), u=np.full((3, k), 5.0), v=np.zeros((3, k)), ext_m=EXT_M)
    alt = np.arange(0.0, 90e3 + 1, 1000.0)
    cols = dict(u=np.ones((3, alt.size)), v=np.zeros((3, alt.size)), temp=np.full((3, alt.size), 250.0))
    info = dict(quality=[])
    f = lambda z: (np.full(np.size(z), 10.0), np.full(np.size(z), -2.0))
    monkeypatch.setattr(api, "_upper_wind_clim", lambda s, tt: (f, False))
    base, i0 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    base2, _ = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0)
    for c in base:
        assert np.array_equal(base[c], base2[c])
    monkeypatch.setattr(api, "UPPER_WIND_SPREAD", _bundle(tmp_path))
    monkeypatch.setattr(api, "UPPER_WIND_SPREAD_KEYS", (None, "v"))
    new, i1 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    lo = alt <= EXT_M[-1]
    assert np.array_equal(new["u"], base["u"]) and np.array_equal(new["temp"], base["temp"])
    assert np.array_equal(new["v"][:, lo], base["v"][:, lo]) and not np.array_equal(new["v"][:, ~lo], base["v"][:, ~lo])
    assert any("spread-topup-s1158" in q for q in i1["quality"]) and not any("s1158" in q for q in i0["quality"])
    monkeypatch.setattr(api, "UPPER_WIND_SPREAD", str(tmp_path / "missing"))
    same, i2 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    assert np.array_equal(same["v"], base["v"]) and "upper-wind-spread-bundle-unavailable-served-spread-kept" in i2["quality"]
