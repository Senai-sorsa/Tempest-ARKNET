"""s1.175: api.UPPER_WIND_WAVES (opt-in) joint u, v wave draw above the 34 km knot."""
import numpy as np

from tempest_arknet import api


def _bundle(tmp_path, sd=3.0, x=0.5):
    d = tmp_path / "wv"
    d.mkdir()
    z = np.arange(36e3, 76e3 + 1, 2e3)
    n = z.size
    W = sd * sd * np.exp(-np.abs(z[:, None] - z) / 6e3)
    X = x * W                                                          # commutes with W: joint matrix stays positive
    ch = {nm: np.linalg.cholesky(np.block([[W, s * X], [s * X, W]]) + 1e-9 * np.eye(2 * n)) for nm, s in (("chol_n", 1.0), ("chol_s", -1.0))}
    np.savez(d / "upper_wind_waves.npz", z_m=z, ramp_m=np.array(2000.0), W=W, X=X, **ch)
    api._upper_wind_waves_bundle.cache_clear()
    return str(d)


def test_default_off():
    assert api.UPPER_WIND_WAVES is None


def test_waves_ramp_sign_and_seed(tmp_path):
    B = api._upper_wind_waves_bundle(_bundle(tmp_path))
    alt = np.arange(0.0, 90e3 + 1, 500.0)
    u = np.tile(np.linspace(0, 30, alt.size), (4000, 1))
    v = np.zeros_like(u)
    un, vn = api.upper_wind_waves(u, v, alt, 34e3, 45.0, 7, B)
    lo = alt <= 34e3
    assert np.array_equal(un[:, lo], u[:, lo]) and np.array_equal(vn[:, lo], v[:, lo])
    sd = (un - u).std(0)
    on = np.isin(alt, np.arange(36e3, 76e3 + 1, 2e3))                  # grid levels (between them the linear interpolation is a bit smaller)
    assert abs(sd[alt == 35e3][0] - 1.5) < 0.12 and np.all(np.abs(sd[on] - 3.0) < 0.2)
    assert np.all(np.abs(sd[alt > 76e3] - 3.0) < 0.2)                 # held above the top
    j = np.flatnonzero(alt == 50e3)[0]
    cn = np.corrcoef(un[:, j] - u[:, j], vn[:, j])[0, 1]
    us, vs = api.upper_wind_waves(u, v, alt, 34e3, -45.0, 7, B)
    cs = np.corrcoef(us[:, j] - u[:, j], vs[:, j])[0, 1]
    assert cn > 0.4 and cs < -0.4                                     # turning term changes sign with hemisphere
    a = api.upper_wind_waves(u, v, alt, 34e3, 45.0, 7, B)
    assert np.array_equal(a[0], un) and np.array_equal(a[1], vn)
    assert not np.array_equal(api.upper_wind_waves(u, v, alt, 34e3, 45.0, 8, B)[0], un)


def test_upper_winds_waves_flag(tmp_path, monkeypatch):
    """flag off = old output bit for bit; on changes u and v only above the knot; missing bundle = unchanged plus a flag."""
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
    monkeypatch.setattr(api, "UPPER_WIND_WAVES", _bundle(tmp_path))
    new, i1 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    lo = alt <= EXT_M[-1]
    assert np.array_equal(new["temp"], base["temp"])
    for c in "uv":
        assert np.array_equal(new[c][:, lo], base[c][:, lo]) and not np.array_equal(new[c][:, ~lo], base[c][:, ~lo])
    assert any("s1175" in q for q in i1["quality"]) and not any("s1175" in q for q in i0["quality"])
    monkeypatch.setattr(api, "UPPER_WIND_WAVES", str(tmp_path / "missing"))
    same, i2 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    assert np.array_equal(same["u"], base["u"]) and np.array_equal(same["v"], base["v"])
    assert "upper-wind-waves-bundle-unavailable-no-wave-draw" in i2["quality"]
