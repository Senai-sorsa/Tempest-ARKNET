"""0p5 (V3-17 E5): extension="balloon_msis" = balloon-trained 19-34 km, then the NRLMSIS 2.1 temperature shape (offset kept),
then the msis splice. Default since 0p9 (was std76); the other extensions unchanged."""
import numpy as np
import pytest

pytest.importorskip("pymsis")
api = pytest.importorskip("tempest_arknet.api")
from tempest.output import upper_msis as um   # noqa: E402


def _atm(n=3):
    nh = api._core.NH
    z = api._core.HEIGHTS.astype(float)
    T = np.tile(288.0 - 6.5e-3 * np.minimum(z, 11e3), (n, 1)) + np.arange(n)[:, None]
    p = np.tile(1e5 * np.exp(-z / 7500.0), (n, 1))
    return dict(u=np.ones((n, nh)), v=np.zeros((n, nh)), T=T, RH=np.full((n, nh), 10.0), p=p, rho=p / (287.05 * T),
                a=np.sqrt(1.4 * 287.05 * T), t2m=np.full(n, 290.0), sp=np.full(n, 1.01e5), rh2m=np.full(n, 50.0), w=None)


def test_extend_top_shape_none_is_std76_and_shape_used_above_last_knot():
    atm = _atm()
    from tempest.output.strat_ext import EXT_M
    k = len(EXT_M)
    strat = dict(T=np.full((3, k), 230.0), u=np.full((3, k), 5.0), v=np.zeros((3, k)), ext_m=EXT_M)
    alt = np.arange(0.0, 80e3 + 1, 1000.0)
    a = api._columns(atm, 0.0, alt, strat)
    b = api._columns(atm, 0.0, alt, strat, shape=api.std_temperature)
    for c in a:
        assert np.array_equal(a[c], b[c], equal_nan=True)                         # shape=std_temperature == default
    f = lambda z: 200.0 + 1e-3 * np.asarray(z, float)                             # noqa: E731  linear test shape
    c = api._columns(atm, 0.0, alt, strat, shape=f)
    lo = alt <= EXT_M[-1]
    for col in a:
        assert np.array_equal(a[col][:, lo], c[col][:, lo], equal_nan=True)        # balloon part untouched
    up = alt > EXT_M[-1]
    assert np.allclose(c["temp"][:, up], 230.0 + 1e-3 * (alt[up] - EXT_M[-1]))      # offset kept, shape followed
    assert np.all(np.diff(np.log(c["p"][:, up]), axis=1) < 0)


def test_msis_shape_function():
    s = api.LaunchSite("t", 45.0, 10.0, 100.0)
    f = api._msis_shape(s, api.pd.Timestamp("2023-07-01 12:00", tz="UTC"))
    z = np.array([34e3, 50e3, 70e3])
    T = f(z)
    assert T.shape == (3,) and np.all((T > 150) & (T < 300)) and T[1] > T[0]       # stratopause warmer than 34 km
    assert np.allclose(T, um.column(z, 45.0, 10.0, np.datetime64("2023-07-01T12:00", "s"))["T"])


@pytest.mark.skipif(not api.is_installed(), reason="Tempest assets not installed")
def test_api_balloon_msis_opt_in():
    s = api.LaunchSite("t", 28.5, -80.6, 3.0)
    kw = dict(tz="UTC", n=4, seed=3, step_m=1000)
    a = api.profile(s, "2023-06-01 12:00", top_m=80000, extension="balloon", **kw)
    b = api.profile(s, "2023-06-01 12:00", top_m=200000, extension="balloon_msis", **kw)
    from tempest.output.strat_ext import EXT_M
    k = int((a.mean["alt_m"] <= s.elev_m + EXT_M[-1]).sum())
    api.pd.testing.assert_frame_equal(a.mean.iloc[:k], b.mean.iloc[:k])           # balloon part bit for bit
    assert any("msis21-temperature-shape-v3-17-e5" in q for q in b.info["quality"]) and um.FLAG in b.info["quality"]
    assert np.all(np.isfinite(b.mean[["temp", "p", "rho", "sos"]].to_numpy()))
    api.profile(s, "2023-06-01 12:00", top_m=60000, extension="balloon_msis", space_weather="max", **kw)
    with pytest.raises(ValueError, match="space_weather"):
        api.profile(s, "2023-06-01 12:00", top_m=60000, extension="balloon", space_weather="max", **kw)


@pytest.mark.skipif(not api.is_installed(), reason="Tempest assets not installed")
def test_default_extension_is_balloon_msis_and_falls_back_without_bundle(monkeypatch):
    """0p9 flip, then 0qs: no extension= gives the balloon_msis_f1a answer; a missing strat bundle gives the standard shape, flagged."""
    assert api.DEFAULT_EXTENSION == "balloon_msis_f1a"
    s, kw = api.LaunchSite("t", 28.5, -80.6, 3.0), dict(tz="UTC", n=4, seed=3, step_m=1000)
    a = api.profile(s, "2023-06-01 12:00", top_m=40000, **kw)
    b = api.profile(s, "2023-06-01 12:00", top_m=40000, extension="balloon_msis_f1a", **kw)
    api.pd.testing.assert_frame_equal(a.mean, b.mean)
    assert any("balloon-trained-extension" in q for q in a.info["quality"])
    import os
    if os.path.exists("models/global/f1a_api_v1/f1a_api.npz"):
        assert any(q.startswith("above-34km-f1a") for q in a.info["quality"])   # 0qs: F1a T above 34 km by default

    def gone(*_a, **_k):
        raise FileNotFoundError("strat bundle")
    monkeypatch.setattr(api, "_balloon_extension", gone)
    c = api.profile(s, "2023-06-01 12:00", top_m=40000, **kw)
    d = api.profile(s, "2023-06-01 12:00", top_m=40000, extension="msis", **kw)
    api.pd.testing.assert_frame_equal(c.mean, d.mean)
    assert "balloon-extension-unavailable-standard-shape-used" in c.info["quality"]


def test_knot_offset_decay_0q1():
    """0q1 flip: above the last balloon knot the offset from the MSIS shape e-folds over MSIS_OFFSET_DECAY_M;
    decay_m=None is the old constant-offset answer and the balloon part is untouched either way."""
    assert api.MSIS_OFFSET_DECAY_M == 10_000.0
    atm = _atm()
    from tempest.output.strat_ext import EXT_M
    k = len(EXT_M)
    strat = dict(T=np.full((3, k), 230.0), u=np.full((3, k), 5.0), v=np.zeros((3, k)), ext_m=EXT_M)
    strat["T"][1] += 4.0
    alt = np.arange(0.0, 80e3 + 1, 1000.0)
    f = lambda z: 200.0 + 1e-3 * np.asarray(z, float)                             # noqa: E731
    old = api._columns(atm, 0.0, alt, strat, shape=f)
    old2 = api._columns(atm, 0.0, alt, strat, shape=f, decay_m=None)
    new = api._columns(atm, 0.0, alt, strat, shape=f, decay_m=10_000.0)
    for c in old:
        assert np.array_equal(old[c], old2[c], equal_nan=True)
    lo = alt <= EXT_M[-1]
    for c in old:
        assert np.array_equal(old[c][:, lo], new[c][:, lo], equal_nan=True)
    up = alt > EXT_M[-1]
    zk = EXT_M[-1]
    off = strat["T"][:, -1] - f(zk)
    want = f(alt[up])[None, :] + off[:, None] * np.exp(-(alt[up] - zk) / 10_000.0)[None, :]
    assert np.allclose(new["temp"][:, up], want)
    assert np.all(np.diff(np.log(new["p"][:, up]), axis=1) < 0)
    assert np.allclose(new["rho"][:, up], new["p"][:, up] / (api._core.RD * new["temp"][:, up]))


def _wind_bundle(tmp_path):
    zm = np.arange(34.0, 80.1, 2.0)
    lat = np.arange(-82.5, 83, 5.0)
    mu = np.zeros((12, len(lat), len(zm), 5), np.float32)
    mu[:, :, :, 0] = zm[None, None, :]                          # u mean = z_km
    mu[:, :, :, 1] = 10.0                                       # + 10 cos(lon)
    mv = np.zeros_like(mu)
    mv[6, :, :, 0] = -3.0                                       # July v = -3
    tu = np.full((12, 18, 8, 4), 100.0, np.float32)
    tv = np.full((12, 18, 8, 4), np.nan, np.float32)            # missing TIDI -> the MLS top value
    filled = np.abs(lat) < 15
    d = tmp_path / "uw"
    d.mkdir()
    np.savez(d / "upper_wind.npz", mls_z_km=zm, mls_lat=lat, mls_u=mu, mls_v=mv, mls_filled_lat=filled,
             mls_days=np.full(12, 20), tidi_z_km=np.array([82.5, 85.0, 87.5, 90.0]),
             tidi_lat_edges=np.arange(-90.0, 90.1, 10.0), tidi_nlst=np.array(8), tidi_u=tu, tidi_v=tv)
    return str(d)


def test_upper_wind_layer_0q4(tmp_path, monkeypatch):
    """0q4 flip (H = 30 km): the winds above the last knot relax to the MLS / TIDI climatology with the knot offset
    e-folding; below the knot nothing changes; UPPER_WIND_EFOLD_M=None keeps the held winds; missing bundle -> held."""
    assert api.UPPER_WIND_EFOLD_M == 30_000.0
    from tempest.output.strat_ext import EXT_M
    site = api.LaunchSite("t", 40.0, 0.0, 0.0)
    t = api.pd.Timestamp("2022-07-15 12:00", tz="UTC")
    bundle = _wind_bundle(tmp_path)
    f, filled = api._upper_wind_clim(site, t, bundle)
    u, v = f(np.array([40e3, 80e3, 81.25e3, 86e3, 95e3]))
    assert np.allclose(u, [50.0, 90.0, 95.0, 100.0, 100.0]) and np.allclose(v, -3.0) and not filled
    assert api._upper_wind_clim(api.LaunchSite("e", 2.0, 0.0, 0.0), t, bundle)[1]
    k = len(EXT_M)
    strat = dict(T=np.full((3, k), 230.0), u=np.full((3, k), 5.0), v=np.zeros((3, k)), ext_m=EXT_M)
    strat["u"][2] += 6.0
    alt = np.arange(0.0, 100e3 + 1, 1000.0)
    cols = api._columns(_atm(), 0.0, alt, strat)
    info = dict(quality=["winds-held-above-model-top"])
    monkeypatch.setattr(api, "_upper_wind_clim", lambda s, tt: (f, False))
    new, inf2 = api._upper_winds(cols, info, site, t, alt, strat, 10_000.0)
    lo = alt <= EXT_M[-1]
    for c in cols:
        assert np.array_equal(new[c][:, lo], cols[c][:, lo], equal_nan=True)
        if c not in ("u", "v"):
            assert np.array_equal(new[c], cols[c], equal_nan=True)
    up = ~lo
    cu, _ = f(alt[up])
    ck = f(np.array([EXT_M[-1]]))[0][0]
    want = cu[None, :] + (strat["u"][:, -1:] - ck) * np.exp(-(alt[up] - EXT_M[-1]) / 10_000.0)[None, :]
    assert np.allclose(new["u"][:, up], want) and np.allclose(new["v"][:, up], -3.0 + 3.0 * np.exp(-(alt[up] - EXT_M[-1]) / 1e4))
    assert "winds-held-above-model-top" not in inf2["quality"] and "winds-held-above-90000m-msl" in inf2["quality"]
    monkeypatch.undo()

    def missing(s, tt):
        raise FileNotFoundError
    monkeypatch.setattr(api, "_upper_wind_clim", missing)
    same, inf3 = api._upper_winds(cols, info, site, t, alt, strat, 10_000.0)
    assert same is cols and "upper-wind-climatology-unavailable-winds-held" in inf3["quality"]


@pytest.mark.skipif(not api.is_installed(), reason="Tempest assets not installed")
def test_upper_wind_default_end_to_end_0q4(monkeypatch):
    """Default (H 30 km) vs UPPER_WIND_EFOLD_M=None through api.profile: identical at and below the last knot, winds
    differ above it, flags swap; temp / p / rho untouched everywhere."""
    import os
    if not os.path.exists(os.path.join(api.UPPER_WIND_BUNDLE, "upper_wind.npz")):
        pytest.skip("upper wind bundle not built")
    from tempest.output.strat_ext import EXT_M
    s, kw = api.LaunchSite("t", 28.5, -80.6, 3.0), dict(tz="UTC", n=4, seed=3, step_m=1000)
    a = api.profile(s, "2023-06-01 12:00", top_m=120000, **kw)
    monkeypatch.setattr(api, "UPPER_WIND_EFOLD_M", None)
    b = api.profile(s, "2023-06-01 12:00", top_m=120000, **kw)
    k = int((a.mean["alt_m"] <= s.elev_m + EXT_M[-1] + 1e-6).sum())
    api.pd.testing.assert_frame_equal(a.mean.iloc[:k], b.mean.iloc[:k])
    for c in ("temp", "p", "rho", "sos"):
        assert np.array_equal(a.mean[c].to_numpy(), b.mean[c].to_numpy())
    assert not np.allclose(a.mean["u"].to_numpy()[k:], b.mean["u"].to_numpy()[k:])
    assert np.all(np.isfinite(a.mean[["u", "v"]].to_numpy()))
    assert any("relax-efold-30km" in q for q in a.info["quality"]) and "winds-held-above-model-top" not in a.info["quality"]
    assert "winds-held-above-model-top" in b.info["quality"]


def test_upper_T_blend_0q5(monkeypatch, tmp_path):
    """_upper_T_clim: lat-linear, z-linear, held ends; _blend_shape weights and taper; missing bundle -> FileNotFoundError."""
    assert api.MSIS_CLIM_BLEND_W == 0.4 and api.BLEND_TAPER_M == (80_000.0, 90_000.0)
    lat_c = np.arange(-87.5, 88, 5.0)
    z = np.arange(34e3, 80e3 + 1, 2e3)
    T = np.broadcast_to((200.0 + lat_c)[None, :, None] + 0.001 * (z - 34e3)[None, None, :], (12, 36, 24)).copy()
    T[6] += 10.0
    np.savez(tmp_path / "upper_T.npz", z_m=z, lat_c=lat_c, T=T.astype(np.float32), fit_years=np.array([2004, 2021]))
    api._upper_T_bundle.cache_clear()
    f = api._upper_T_clim(api.LaunchSite("t", 45.0, 10.0, 0.0), api.pd.Timestamp("2010-07-15", tz="UTC"), str(tmp_path))
    assert np.allclose(f([30e3, 34e3, 57e3, 80e3, 95e3]), [255, 255, 278, 301, 301], atol=1e-3)
    g = api._blend_shape(lambda zz: np.full(len(zz), 300.0), lambda zz: np.full(len(zz), 200.0), 0.4)
    assert np.allclose(g([40e3, 80e3, 85e3, 90e3, 120e3]), [260, 260, 280, 300, 300])
    with pytest.raises(FileNotFoundError):
        api._upper_T_clim(api.LaunchSite("t", 0.0, 0.0, 0.0), api.pd.Timestamp("2010-07-15", tz="UTC"), str(tmp_path / "none"))
    api._upper_T_bundle.cache_clear()


def test_upper_T_default_end_to_end_0q5(monkeypatch):
    """Default blend vs MSIS_CLIM_BLEND_W=None through api.profile: identical at and below the last knot, temp differs
    above it (and only there), winds untouched, flag added; missing bundle -> MSIS shape with a flag."""
    import os
    if not os.path.exists(os.path.join(api.UPPER_T_BUNDLE, "upper_T.npz")):
        pytest.skip("upper T bundle not built")
    from tempest.output.strat_ext import EXT_M
    monkeypatch.setattr(api, "F1A_WINDS", False)   # 0qy: F1a u depends on the 34 km ln p, which the blend nudges (1e-5 m/s)
    s, kw = api.LaunchSite("t", 28.5, -80.6, 3.0), dict(tz="UTC", n=4, seed=3, step_m=1000)
    a = api.profile(s, "2023-06-01 12:00", top_m=120000, **kw)
    monkeypatch.setattr(api, "MSIS_CLIM_BLEND_W", None)
    b = api.profile(s, "2023-06-01 12:00", top_m=120000, **kw)
    k = int((a.mean["alt_m"] <= s.elev_m + EXT_M[-1] + 1e-6).sum())
    api.pd.testing.assert_frame_equal(a.mean.iloc[:k], b.mean.iloc[:k])
    for c in ("u", "v"):
        assert np.array_equal(a.mean[c].to_numpy(), b.mean[c].to_numpy())
    da = np.abs(a.mean["temp"].to_numpy() - b.mean["temp"].to_numpy())
    alt = a.mean["alt_m"].to_numpy()
    assert da[k:][alt[k:] < 80_000].max() > 0.1 and da[alt > 100_000].max() < 1e-9
    assert np.all(np.isfinite(a.mean[["temp", "p", "rho", "sos"]].to_numpy()))
    assert any(q.startswith("msis-shape-blend-0.4") for q in a.info["quality"])
    assert not any(q.startswith("msis-shape-blend") for q in b.info["quality"])
    monkeypatch.setattr(api, "MSIS_CLIM_BLEND_W", 0.4)
    monkeypatch.setattr(api, "_upper_T_clim", lambda site, t: (_ for _ in ()).throw(FileNotFoundError("x")))
    c = api.profile(s, "2023-06-01 12:00", top_m=120000, **kw)
    assert np.array_equal(c.mean["temp"].to_numpy(), b.mean["temp"].to_numpy())
    assert "upper-T-climatology-unavailable-msis-shape-only" in c.info["quality"]


def test_upper_wind_bundle_v2_0q7():
    """0q7: the default wind bundle is v2 (all fit MLS days); fit <= 2021 only."""
    import os
    import numpy as np
    from tempest_arknet import api
    assert api.UPPER_WIND_BUNDLE.endswith("upper_wind_v2")
    path = os.path.join(api.UPPER_WIND_BUNDLE, "upper_wind.npz")
    if not os.path.exists(path):
        pytest.skip("bundle not built here")
    z = np.load(path, allow_pickle=False)
    assert int(z["mls_days"].sum()) >= 600 and (z["mls_days"] >= 3).all()
    assert "fit <= 2021" in str(z["note"])
    assert np.isfinite(z["mls_u"]).all() and np.isfinite(z["mls_v"]).all()
