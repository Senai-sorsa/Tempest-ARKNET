"""Tests for the tempest_arknet package (mirrors dynamics/tools/weather/earthgram/tests).

    python tempest_arknet/tests/test_tempest_arknet.py      (from the Tempest-ARKNET folder)

The offline tests feed a small synthetic Tempest sample set through the wrapper. The live
tests run the real Tempest-ARKNET engine and are skipped when no asset set is present.
Exit code 1 on any failure.
"""
import math
import sys
import tempfile
import traceback
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))  # Tempest-ARKNET
import tempest_arknet as ta  # noqa: E402
from tempest_arknet import __main__ as cli  # noqa: E402
from tempest_arknet import api  # noqa: E402
from tempest_weather import _core  # noqa: E402

SITE = ta.LaunchSite("West TX", lat=31.024, lon=-103.6616, elev_m=900)
H = _core.HEIGHTS.astype(float)


def raises(exc, fn, *args, **kwargs) -> bool:
    try:
        fn(*args, **kwargs)
    except exc:
        return True
    return False


def fake_atm(n=3, seed=0):
    """A standard-atmosphere-like sample set in tempest_weather's layout, runs scattered by a few K / m/s."""
    rng = np.random.default_rng(seed)
    dT, du = rng.normal(0, 2, (n, 1)), rng.normal(0, 3, (n, 1))
    T = 300.0 - 0.0065 * H + dT
    sp = np.full(n, 91_000.0)
    t2m, rh2m = T[:, 0] + 0.5, np.full(n, 30.0)
    RH = np.full((n, len(H)), 30.0)
    th = _core.thermo_column(H, T, RH, sp, t_sfc=t2m, rh_sfc=rh2m, z_sfc=SITE.elev_m)
    u = 2.0 + 0.002 * H + du
    v = np.full_like(u, -1.0)
    atm = dict(u=u, v=v, T=T, RH=RH, t2m=t2m, sp=sp, rh2m=rh2m, p=th["p"], rho=th["rho"], a=th["a"],
               w=np.zeros_like(u), gust_mu=None, gust_beta=None)
    return atm, dict(mode="ai", source="fake", quality=[])


def with_fake(fn, n=3):
    calls = []

    def fake(lat, lon, when, n=n, seed=0, **kw):
        calls.append(dict(lat=lat, lon=lon, when=when, n=n, seed=seed, **kw))
        return fake_atm(n, seed)
    with mock.patch.object(api.tw, "atmosphere_set", fake), mock.patch.object(api, "check_install", lambda: None):
        return fn(), calls


# ---------------------------------------------------------------- offline

def test_wind_direction_convention():
    d = api.wind_dir_from(np.array([0.0, -5.0, 5.0, 0.0]), np.array([-5.0, 0.0, 0.0, 5.0]))
    assert np.allclose(d, [0.0, 90.0, 270.0, 180.0])


def test_altitude_grid_and_limits():
    assert np.allclose(api._altitudes(SITE, 1900, 250), [900, 1150, 1400, 1650, 1900])
    assert api._altitudes(SITE, None, 1000)[-1] == 29_900           # 30 km default top, grid from the ground
    assert raises(ValueError, api._altitudes, SITE, 800, 250)
    assert raises(ValueError, api._altitudes, SITE, 90_000, 250)    # above the standard-atmosphere table
    assert raises(ValueError, api._altitudes, SITE, 2000, 0)


def test_top_above_model_is_flagged_standard_atmosphere():
    p, _ = with_fake(lambda: ta.profile(SITE, "2026-06-15 18:00", "UTC", top_m=30_000, step_m=1000, n=3, extension="std76"))
    m, z_top = p.mean, SITE.elev_m + 18_000
    assert p.info["model_top_m"] == z_top and any("standard-atmosphere-extension" in q for q in p.info["quality"])
    assert (np.diff(m["p"]) < 0).all() and (np.diff(m["rho"]) < 0).all() and (m["p"] > 0).all()
    hi = m[m["alt_m"] > z_top]
    shape = api.std_temperature(hi["alt_m"].to_numpy()) - api.std_temperature(z_top)
    assert np.allclose(hi["temp"] - shape, hi["temp"].iloc[0] - shape[0])   # std-atm shape, offset kept
    assert np.allclose(hi["u"], hi["u"].iloc[0])                             # wind held at the model top
    assert np.allclose(hi["sos"], np.sqrt(1.4 * 287.05 * hi["temp"]), rtol=1e-3)
    flat, _ = with_fake(lambda: ta.profile(SITE, "2026-06-15 18:00", "UTC", top_m=5000, n=3))
    assert "model_top_m" not in flat.info


def test_balloon_extension():
    """extension="balloon": 19-34 km from models/global/strat_v1 (flagged, gate status carried); the model heights and the
    std76 answer are untouched; above 34 km the standard shape again."""
    prof = lambda **k: with_fake(lambda: ta.profile(SITE, "2026-06-15 18:00", "UTC", top_m=40_000, step_m=1000, n=3, **k))[0]
    std, bal, again = prof(extension="std76"), prof(extension="balloon"), prof(extension="balloon")
    z_top, z_ext = SITE.elev_m + 18_000, SITE.elev_m + 34_000
    lo = std.mean["alt_m"] <= z_top
    assert std.mean[lo].equals(bal.mean[lo]) and bal.mean.equals(again.mean)          # same numbers below; same seed, same draw
    q = bal.info["quality"]
    assert any("balloon-trained-extension" in s for s in q) and f"above-{z_ext:.0f}m-msl-standard-atmosphere-extension-not-model-output" in q
    assert any(s.startswith("strat-extension-gate:") for s in q) and any(s.startswith("strat-extension-qbo:ridge-forecast") for s in q)
    assert not any("balloon" in s for s in std.info["quality"])
    m = bal.mean
    mid = m[(m["alt_m"] > z_top) & (m["alt_m"] <= z_ext)]
    assert not np.allclose(mid["u"], mid["u"].iloc[0]) and (np.diff(m["p"]) < 0).all() and (m["p"] > 0).all()
    assert np.allclose(m["sos"], np.sqrt(1.4 * 287.05 * m["temp"]), rtol=2e-2)
    top = m[m["alt_m"] >= z_ext]
    shape = api.std_temperature(top["alt_m"].to_numpy()) - api.std_temperature(z_ext)
    assert np.allclose(top["temp"] - shape, top["temp"].iloc[0] - shape[0]) and np.allclose(top["u"], top["u"].iloc[0])
    assert raises(ValueError, lambda: with_fake(lambda: ta.profile(SITE, "2026-06-15 18:00", "UTC", n=3, extension="gram")))


def test_subgrid_is_opt_in():
    """subgrid=True (GX21): u, v change only between model heights; default and every other column untouched; flagged."""
    mc = lambda **k: with_fake(lambda: ta.monte_carlo(SITE, "2026-06-15 18:00", "UTC", n=3, top_m=2900, **k))[0]
    std, off, sub, again = mc(), mc(subgrid=False), mc(subgrid=True), mc(subgrid=True)
    assert std.runs.equals(off.runs) and sub.runs.equals(again.runs)
    agl = sub.runs["alt_m"] - SITE.elev_m; node = np.isin(agl, [0, 500, 750, 1000, 1250, 1500, 2000])
    assert np.array_equal(sub.runs["u"][node], std.runs["u"][node]) and (sub.runs["v"][~node] != std.runs["v"][~node]).all()
    assert sub.runs["temp"].equals(std.runs["temp"]) and "subgrid-wind-gx21-statistical-not-model-output" in sub.info["quality"]
    assert not any("subgrid" in s for s in std.info["quality"])
    raw, fl = mc(subgrid="raw"), mc(realism="flight", subgrid_t=False, subgrid_amp="stationary")   # FR-6/FR-7 opt-ins: same node rule, own flag
    flt, rawt = mc(realism="flight"), mc(subgrid="raw", subgrid_t=True, subgrid_amp="cond")   # 0o8 / 0of: flight carries subgrid_t and FR-4 cond by default
    assert flt.runs.equals(rawt.runs) and not flt.runs["temp"].equals(fl.runs["temp"]) and raw.runs["temp"].equals(std.runs["temp"])
    assert raw.runs.equals(fl.runs) and np.array_equal(raw.runs["u"][node], std.runs["u"][node]) and (raw.runs["u"][~node] != sub.runs["u"][~node]).all()
    assert "subgrid-wind-gx21raw-statistical-not-model-output" in fl.info["quality"] and mc(realism="tables").runs.equals(std.runs)
    assert raises(ValueError, lambda: mc(realism="physics")) and raises(ValueError, lambda: mc(realism="flight", subgrid=True))


def test_height_frame_is_opt_in():
    """height_frame="wgs84" (GX24d): default and "g0" bit-for-bit; wgs84 moves values by at most a fraction of a level
    step, ground untouched, p still falls with height, flagged; a bad value raises."""
    mc = lambda **k: with_fake(lambda: ta.monte_carlo(SITE, "2026-06-15 18:00", "UTC", n=3, top_m=17000, **k))[0]
    std, g0, w = mc(), mc(height_frame="g0"), mc(height_frame="wgs84")
    assert std.runs.equals(g0.runs) and "height-frame-wgs84-gx24d" in w.info["quality"]
    assert not any("height-frame" in q for q in std.info["quality"])
    agl = w.runs["alt_m"] - SITE.elev_m
    assert np.array_equal(w.runs["temp"][agl == 0], std.runs["temp"][agl == 0])
    hi = (agl > 5000).to_numpy()
    d = np.abs(w.runs["temp"] - std.runs["temp"]).to_numpy()
    assert 0 < d[hi].max() < 0.0065 * 60                      # < 60 m of lapse rate, and not zero
    assert (np.diff(w.runs[w.runs["run"] == 0]["p"].to_numpy()) < 0).all()
    assert raises(ValueError, lambda: mc(height_frame="wgs"))


def test_runs_have_w_and_w_sd():
    mc, _ = with_fake(lambda: ta.monte_carlo(SITE, "2026-06-15 18:00", "UTC", n=3, top_m=1900))
    assert {"w", "w_sd"} <= set(mc.runs.columns) and {"w", "w_sd"} <= set(mc.mean.columns)
    assert np.allclose(mc.runs.groupby("alt_m")["w"].std(ddof=1), mc.mean["w_sd"])
    assert np.isnan(api._w_stats(np.full((3, 4), np.nan))[1]).all()         # ensemble: no w -> NaN, not 0


def test_time_is_sent_as_utc_instant():
    _, calls = with_fake(lambda: ta.profile(SITE, "2026-06-15 13:00", "America/Chicago", top_m=1900, n=3))
    assert pd.Timestamp(calls[0]["when"]) == pd.Timestamp("2026-06-15 18:00", tz="UTC")
    assert calls[0]["elevation"] == 900
    assert raises(ValueError, ta.profile, SITE, "2026-06-15 13:00")   # naive time, no tz


def test_columns_hit_model_heights_exactly():
    atm, _ = fake_atm()
    alt = SITE.elev_m + np.array([0.0, 10.0, 1000.0, 18_000.0])
    c = api._columns(atm, SITE.elev_m, alt)
    assert np.allclose(c["temp"][:, 0], atm["t2m"]) and np.allclose(c["p"][:, 0], atm["sp"])
    assert np.allclose(c["u"][:, 0], atm["u"][:, 0])                 # wind held at its 10 m value below 10 m
    i1000 = int(np.flatnonzero(H == 1000)[0])
    assert np.allclose(c["temp"][:, 2], atm["T"][:, i1000]) and np.allclose(c["p"][:, 2], atm["p"][:, i1000])
    assert np.allclose(c["rho"][:, 3], atm["rho"][:, -1])
    # rho may rise from 0 to 10 m (2 m air warmer than 10 m air on a sunny afternoon), so only above that
    assert (np.diff(c["p"], axis=1) < 0).all() and (np.diff(c["rho"][:, 1:], axis=1) < 0).all()


def test_profile_mean_and_sigma():
    p, _ = with_fake(lambda: ta.profile(SITE, "2026-06-15 18:00", "UTC", top_m=1900, n=3))
    m = p.mean
    assert len(m) == 5 and np.allclose(m["alt_m"], [900, 1150, 1400, 1650, 1900])
    assert (np.diff(m["p"]) < 0).all() and (np.diff(m["rho"]) < 0).all() and (m["temp_sd"] > 0).all()
    for k in (-3, 0, 2):
        s = p.sigma(k)
        assert np.allclose(s["temp"], m["temp"] + k * m["temp_sd"])
        assert np.allclose(s["p"], m["p"] + k * m["p_sd"])
        assert (s["speed"] >= 0).all()
    mid = p.at(1025.0)
    assert abs(mid["temp"] - (m["temp"][0] + m["temp"][1]) / 2) < 1e-9
    assert raises(ValueError, p.at, 5000)
    assert p.info["mode"] == "ai"
    assert p.info["model_version"] == "1.001"                    # audit S3-13


def test_monte_carlo_views():
    mc, _ = with_fake(lambda: ta.monte_carlo(SITE, "2026-06-15 18:00", "UTC", n=3, top_m=1900))
    assert mc.n == 3 and len(mc.runs) == 15 and mc.values("temp").shape == (3, 5)
    assert np.allclose(mc.runs["speed"], np.hypot(mc.runs["u"], mc.runs["v"]))
    assert np.allclose(mc.mean["temp"], mc.values("temp").mean(0))   # the mean is of the same runs
    r2 = mc.run_profile(2)
    assert len(r2) == 5 and np.allclose(r2["temp"], mc.values("temp")[2])
    assert raises(IndexError, mc.run_profile, 3)
    q = mc.percentiles([5, 50, 95], cols=("temp", "speed"))
    assert list(q.columns) == ["alt_m", "temp_p5", "temp_p50", "temp_p95", "speed_p5", "speed_p50", "speed_p95"]
    assert (q["temp_p5"] <= q["temp_p50"]).all() and (q["temp_p50"] <= q["temp_p95"]).all()
    assert np.allclose(q["temp_p95"], mc.runs.groupby("alt_m")["temp"].quantile(0.95).to_numpy())
    assert raises(ValueError, ta.monte_carlo, SITE, "2026-06-15 18:00", "UTC", n=0)


def test_openrocket_export():
    p, _ = with_fake(lambda: ta.profile(SITE, "2026-06-15 18:00", "UTC", top_m=1900, n=3))
    mc, _ = with_fake(lambda: ta.monte_carlo(SITE, "2026-06-15 18:00", "UTC", n=3, top_m=1900))
    with tempfile.TemporaryDirectory() as d:
        w = pd.read_csv(ta.openrocket_wind_csv(p.mean, Path(d) / "w.csv"))
        assert list(w.columns) == ["altitude", "speed", "direction", "stddev"] and len(w) == 5
        assert w["direction"].between(0, 360).all() and (w["stddev"] > 0).all()
        assert (pd.read_csv(ta.openrocket_wind_csv(mc.run_profile(0), Path(d) / "r.csv"))["stddev"] == 0).all()


def test_cli_writes_csvs():
    with tempfile.TemporaryDirectory() as d:
        argv = ["--lat", "31.024", "--lon", "-103.6616", "--elev", "900", "--time", "2026-06-15 13:00",
                "--tz", "America/Chicago", "--top", "3000", "--mc", "3", "--out", d, "--csv", f"{d}/t.csv"]
        rc, _ = with_fake(lambda: cli.main(argv))
        assert rc == 0
        assert {"mean_profile.csv", "openrocket_wind.csv", "monte_carlo_runs.csv", "percentiles.csv", "t.csv"} <= {
            f.name for f in Path(d).iterdir()}
        t = pd.read_csv(Path(d) / "t.csv")
        assert list(t.columns) == ["alt_m", "alt_ft", "temp", "temp_sd", "p", "rho", "speed", "speed_sd", "speed_mph", "dir_from"]


def test_missing_install_is_reported():
    with mock.patch.object(api.tw, "regions", lambda root=None: {}):
        assert not ta.is_installed()
        assert raises(ta.TempestNotFound, ta.profile, SITE, "2026-06-15 18:00", "UTC")


def fake_ensemble_profiles(m=4):
    """tempest.nearterm.ensemble.to_profiles layout: (M, T, 44) and (M, T), two hourly steps."""
    a, _ = fake_atm(m)
    two = lambda x, d: np.stack([x, x + d], axis=1)  # noqa: E731
    return dict(u=two(a["u"], 2.0), v=two(a["v"], 0.0), T=two(a["T"], 1.0), RH=two(a["RH"], 0.0),
                t2m=two(a["t2m"], 1.0), sp=two(a["sp"], 0.0), rh2m=two(a["rh2m"], 0.0),
                time=np.array(["2026-11-22T18:00", "2026-11-22T19:00"], dtype="datetime64[s]"))


def test_ensemble_set_interpolates_and_pools():
    from datetime import datetime, timezone
    from tempest_arknet import nearterm
    prof = fake_ensemble_profiles(4)
    with mock.patch.object(nearterm, "_download", lambda *a: ({}, None)), \
         mock.patch.object(nearterm._ens, "to_profiles", lambda doc, elevation: prof):
        t = datetime(2026, 11, 22, 18, 30, tzinfo=timezone.utc)
        atm, info = nearterm.ensemble_set(SITE.lat, SITE.lon, SITE.elev_m, t, n=8, seed=1, models=["a", "b"],
                                          now=datetime(2026, 11, 22, 18, tzinfo=timezone.utc))
        assert atm["u"].shape == (8, len(H)) and atm["w"] is None and info["mode"] == "ensemble"
        assert any(q.startswith("n-8-above-the-8-members") for q in info["quality"]) is False   # 2 models x 4 = 8, no repeat
        mid = prof["u"][:, 0] + 1.0                                     # halfway between the two hours
        assert all(any(np.allclose(r, x) for x in mid) for r in atm["u"])
        assert (np.diff(atm["p"], axis=1) < 0).all()
        atm, info = nearterm.ensemble_set(SITE.lat, SITE.lon, SITE.elev_m, t, n=20, models=["a"])
        assert any("members-repeat" in q for q in info["quality"])
        assert raises(LookupError, nearterm.ensemble_set, SITE.lat, SITE.lon, SITE.elev_m,
                      datetime(2026, 12, 30, tzinfo=timezone.utc), 5, models=["a"])


def test_latest_metar_moves_ground_toward_report():
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from tempest_arknet import nearterm
    from tempest_weather_v2 import obs as O
    atm, info = fake_atm(50)
    t = datetime(2026, 11, 22, 18, tzinfo=timezone.utc)
    rep = SimpleNamespace(wind_from_deg=270.0, wind_speed_ms=12.0, variable=False, temp_c=30.0, altimeter_hpa=None)
    with mock.patch.object(O, "nearest", lambda *a, **k: [("KTST", 40.0, SITE.elev_m)]), \
         mock.patch.object(O, "latest_report", lambda *a, **k: (t - timedelta(minutes=20), rep)):
        new, inf = nearterm.apply_latest_metar(atm, info, SITE.lat, SITE.lon, SITE.elev_m, t, now=t)
    g = inf["observation"]["gain"]
    assert 0 < g < 1 and any(q.startswith("metar-KTST") for q in inf["quality"])
    m0, m1 = np.median(atm["u"][:, 0]), np.median(new["u"][:, 0])
    assert abs(m1 - (m0 + g * (12.0 - m0))) < 0.05 * abs(12.0 - m0)    # median moved g of the way (wind from W -> u > 0)
    assert new["u"][:, 0].std() < atm["u"][:, 0].std()                  # spread shrinks at the ground
    assert np.allclose(new["u"][:, -1], atm["u"][:, -1])                # no effect aloft
    assert np.median(new["t2m"]) > np.median(atm["t2m"])                # 30 C report warms the ground
    with mock.patch.object(O, "nearest", lambda *a, **k: []):
        same, inf = nearterm.apply_latest_metar(atm, info, SITE.lat, SITE.lon, SITE.elev_m, t, now=t)
    assert same is atm and "no-metar-station-within-150km" in inf["quality"]


def test_auto_routing_by_lead_time():
    from tempest_arknet import nearterm
    now = pd.Timestamp("2026-11-22 20:00", tz="UTC")
    seen = []

    def tempest(lat, lon, when, n, seed, mode=None, answer="forecast", **kw):
        seen.append("tempest")
        return fake_atm(n)[0], dict(mode=answer, source="t", quality=[] if answer == "forecast" else ["fallback-mode"])

    def ens(*a, **k):
        seen.append("ensemble")
        return fake_atm(3)[0], dict(mode="ensemble", source="e", quality=[])

    def route(days, mode="auto", answer="forecast", obs=False):
        seen.clear()
        f = lambda *a, **k: tempest(*a, answer=answer, **k)  # noqa: E731
        with mock.patch.object(api.tw, "atmosphere_set", f), mock.patch.object(nearterm, "ensemble_set", ens):
            _, info = api._atmospheres(SITE, now + pd.Timedelta(days=days), 3, 0, mode, obs, dict(now=now))
        return list(seen), info

    assert route(0.2)[0] == ["ensemble"]                         # today
    assert route(-2)[0] == ["ensemble"]                          # the last days
    assert route(3.5)[0] == ["tempest"]                          # Tempest's corrected IFS window
    assert route(3.5, answer="ai")[0] == ["tempest", "ensemble"]  # mode F declined: still a forecast
    assert route(12)[0] == ["ensemble"]                          # second week
    assert route(20, answer="ai")[0] == ["tempest"]              # beyond the ensemble: climate
    assert route(3.5, mode="ensemble")[0] == ["ensemble"]
    assert raises(ValueError, route, 1, mode="nonsense")
    with mock.patch.object(nearterm, "apply_latest_metar", lambda a, i, *x, **k: (a, dict(i, quality=["obs"]))):
        assert route(0.1, obs="auto")[1]["quality"] == ["obs"]
        assert route(2, obs="auto")[1]["quality"] == []          # 2 days ahead: no observation yet


# ---------------------------------------------------------------- live (needs the Tempest assets)

def live(fn):
    fn.live = True
    return fn


@live
def test_r9_global_forecast_routing():
    """R9: outside the regional areas, auto uses the global corrected forecast (gate pass), raw ensemble the flagged fallback;
    inside NM/TX the routing never touches it."""
    from tempest_arknet import nearterm
    from tempest_weather import _core
    now = pd.Timestamp("2026-11-22 20:00", tz="UTC")
    far = ta.LaunchSite("Kiruna", 67.89, 21.1, 400.0)                            # no regional assets here
    seen = []
    nh = _core.NH

    class Fc:
        def __init__(self, status="pass", err=None):
            self.status, self.err = status, err

        def sample(self, lat, lon, t, n=200, seed=0, now=None):
            seen.append("global")
            if self.err:
                raise self.err
            z = _core.HEIGHTS.astype(np.float64)
            row = np.concatenate([np.full(nh, 5.0), np.full(nh, -2.0), 280 - 0.0065 * z, np.full(nh, 50.0), [285.0, 95000.0, 60.0]])
            return np.tile(row, (n, 1)).astype(np.float32), dict(mode="forecast", source="g", ground_m=300.0, quality=[])

    def tempest(lat, lon, when, n, seed, mode=None, **kw):
        seen.append("tempest")
        if tw_region(lat, lon) is None:
            raise ValueError("outside the trained area")
        return fake_atm(n)[0], dict(mode="forecast", source="t", quality=[])

    def ens(*a, **k):
        seen.append("ensemble")
        return fake_atm(3)[0], dict(mode="ensemble", source="e", quality=[])

    tw_region = api.tw.region_assets

    def route(site, days, fc, **kw):
        seen.clear()
        with mock.patch.object(api.tw, "atmosphere_set", tempest), mock.patch.object(nearterm, "ensemble_set", ens),                 mock.patch.object(api, "_global_forecast", lambda b: fc):
            atm, info = api._atmospheres(site, now + pd.Timedelta(days=days), 3, 0, None, False, dict(now=now, **kw))
        return list(seen), atm, info

    for d in (0.2, 3.5, 12):                                                     # NM/TX: as before, never global
        assert "global" not in route(SITE, d, Fc())[0]
    s_, atm, info = route(far, 3.5, Fc())
    assert s_ == ["global"] and info["mode"] == "forecast" and "global-corrector-outside-regional-area" in info["quality"]
    assert "site-shift-dz:100m" in info["quality"] and atm["sp"][0] < 95000 and np.isfinite(atm["rho"]).all()
    s_, _, info = route(far, 3.5, Fc(err=RuntimeError("fetch failed")))
    assert s_ == ["global", "ensemble"] and any(q.startswith("global-forecast-unavailable:RuntimeError") for q in info["quality"])
    s_, _, info = route(far, 3.5, Fc("partial"))                                 # default off unless the gate passed
    assert s_ == ["ensemble"] and any("gate status partial" in q for q in info["quality"])
    assert route(far, 3.5, Fc("partial"), global_forecast=True)[0] == ["global"]
    assert raises(ValueError, route, far, 3.5, Fc(), global_forecast=False)     # off: the old behaviour (refused outside)
    assert route(far, 12, Fc())[0] == ["ensemble"]                               # beyond 10 days: unchanged
    with mock.patch.object(api, "_global_climate_set", lambda *a: (fake_atm(3)[0], dict(mode="climate", quality=["gc"]))):
        s_, _, info = route(far, 40, Fc())                                       # past the forecast range: global climatology
        assert s_ == ["tempest"] and info["mode"] == "climate"
        assert raises(ValueError, route, far, 3.5, Fc(), global_forecast=False)  # inside it: still refused, never a silent climatology


def test_live_profile_is_physical():
    m = ta.profile(SITE, "2027-06-15 13:00", "America/Chicago", top_m=15_000, step_m=500, n=400).mean
    assert m["alt_m"].iloc[0] == 900 and m["alt_m"].iloc[-1] == 14_900
    assert 85_000 < m["p"].iloc[0] < 95_000          # ~91 kPa at 900 m
    assert 290 < m["temp"].iloc[0] < 320             # June afternoon, West Texas
    assert (np.diff(m["p"]) < 0).all() and (np.diff(m["rho"]) < 0).all()
    trop = m[m["alt_m"].between(2000, 11_000)]
    assert (np.diff(trop["temp"]) < 0).all()         # cooling through the troposphere
    assert (m["temp_sd"] > 0).all() and (m["speed_sd"] > 0).all()


@live
def test_live_season():
    b = ta.profile(SITE, "2027-06-15 13:00", "America/Chicago", top_m=2000, n=400).mean
    d = ta.profile(SITE, "2027-01-15 13:00", "America/Chicago", top_m=2000, n=400).mean
    assert b["temp"].iloc[0] - d["temp"].iloc[0] > 10  # June warmer than January


@live
def test_live_launch_window():
    w = ta.launch_window(SITE, "2027-06-15", "America/Chicago", hours=[7, 13], top_m=1900, n=200)
    assert list(w.columns[:2]) == ["local_time", "alt_m"] and len(w) == 2 * 5
    first = w[w["alt_m"] == 900].set_index("local_time")["temp"]
    assert first.iloc[1] - first.iloc[0] > 3  # afternoon warmer than morning


@live
def test_live_monte_carlo_stats_and_seed():
    kw = dict(n=300, top_m=5000, step_m=500)
    a = ta.monte_carlo(SITE, "2027-06-15 13:00", "America/Chicago", seed=42, **kw)
    a2 = ta.monte_carlo(SITE, "2027-06-15 13:00", "America/Chicago", seed=42, **kw)
    b = ta.monte_carlo(SITE, "2027-06-15 13:00", "America/Chicago", seed=43, **kw)
    assert a.n == 300 and np.allclose(a.runs, a2.runs) and not np.allclose(a.runs, b.runs)
    for c in ("temp", "u", "v"):
        assert np.allclose(a.values(c).std(0, ddof=1), a.mean[f"{c}_sd"])
        assert abs(a.values(c).mean() - a.mean[c].mean()) < 1e-9 * max(1, abs(a.mean[c].mean())) + 1e-9
    assert math.isfinite(a.runs["w"].iloc[0])


@live
def test_live_outside_region_global_climate():
    """Outside every regional area and the forecast range: auto answers with the global climate generator at the site
    elevation (flagged); a forced regional mode still raises."""
    from tempest.generator import features
    keep = list(features.FEATURES)                    # the global runtime switches the module-wide feature list: restore it for later tests
    try:
        _live_outside_region_global_climate()
    finally:
        features.FEATURES[:] = keep


def _live_outside_region_global_climate():
    site = ta.LaunchSite("College Station", 30.7875, -96.593, 90)
    p = ta.profile(site, "2027-06-15 13:00", "UTC", top_m=1000, n=10)
    q = p.info["quality"]
    assert p.info["mode"] == "climate" and "global-climate-outside-regional-area" in q and "global-g4-unseen-place-gate:fail" in q
    m = p.mean
    assert m.alt_m.iloc[0] == 90 and (np.diff(m.p) < 0).all() and m[["temp", "p", "rho", "u", "sos"]].notna().all().all()
    assert 250 < m.temp.iloc[0] < 330 and 9e4 < m.p.iloc[0] < 1.05e5
    assert p.mean.equals(ta.profile(site, "2027-06-15 13:00", "UTC", top_m=1000, n=10).mean)    # same seed, same draw
    assert raises(ValueError, ta.profile, site, "2027-06-15 13:00", "UTC", top_m=1000, n=10, mode="past")


def test_global_mode_wiring():
    """Global mode: local time -> UTC instant, 179 named columns; a missing bundle is a clean CLI error, not a crash."""
    from tempest.scoring.score import physical_names
    seen = {}

    class Fake:
        def sample(self, lat, lon, t, n, seed, elevation=None):
            seen.update(t=t, n=n, elevation=elevation)
            return np.zeros((n, 179), np.float32), {"aoa": "inside"}
    with mock.patch.object(api, "_global_runtime", lambda b: Fake()):
        df, info = ta.global_atmosphere(30.6, -96.3, "2025-03-01 00:00", tz="America/Chicago", n=7)
        assert seen["elevation"] is None                                           # default: no site elevation
        ta.global_atmosphere(30.6, -96.3, "2025-03-01 00:00", tz="America/Chicago", n=7, elevation=95.0)
        assert seen["elevation"] == 95.0                                           # opt-in: passed to the runtime
    assert seen["t"] == pd.Timestamp("2025-03-01 06:00", tz="UTC") and seen["n"] == 7
    assert df.shape == (7, 179) and list(df.columns) == physical_names() and info["aoa"] == "inside"
    assert cli.main(["global", "--bundle", "no/such/bundle", "--lat", "0", "--lon", "0", "--when", "2025-01-01"]) == 2


def test_global_chain_aux_passthrough():
    """API1: chain= / aux= reach the climate runtime only when set (default call unchanged); refused off climate mode."""
    seen = []

    class Fake:
        def sample(self, lat, lon, t, n, seed, elevation=None, **kw):
            seen.append(kw)
            return np.zeros((n, 179), np.float32), {}
    c, x = {}, {"u": ([0.0, 1000.0], [1.0, 2.0])}
    with mock.patch.object(api, "_global_runtime", lambda b: Fake()):
        ta.global_atmosphere(0.0, 0.0, "2025-03-01 00:00", tz="UTC", n=2)
        ta.global_atmosphere(0.0, 0.0, "2025-03-01 00:00", tz="UTC", n=2, chain=c, aux=x)
        ta.global_atmosphere(0.0, 0.0, "2025-03-01 00:00", tz="UTC", n=2, scale=1.0)
        ta.global_atmosphere(0.0, 0.0, "2025-03-01 00:00", tz="UTC", n=2, scale=1.3)
        assert raises(ValueError, ta.global_atmosphere, 0.0, 0.0, "2025-03-01", tz="UTC", mode="auto", chain=c)
        assert raises(ValueError, ta.global_atmosphere, 0.0, 0.0, "2025-03-01", tz="UTC", mode="auto", scale=1.3)
    assert seen == [{}, {"chain": c, "aux": x}, {}, {"scale": 1.3}] and seen[1]["chain"] is c


def test_global_forecast_mode_routing():
    """mode="climate" (default) never touches the forecast; "auto" uses it only for a passed gate, else climate, flagged."""
    calls = []

    class Clim:
        def sample(self, lat, lon, t, n, seed, elevation=None):
            calls.append("climate")
            return np.zeros((n, 179), np.float32), {"aoa": "inside", "quality": []}

    class Fc:
        def __init__(self, status="pass", err=None):
            self.status, self.err = status, err

        def sample(self, lat, lon, t, n=200, seed=0, now=None):
            calls.append("forecast")
            if self.err:
                raise self.err
            return np.full((n, 179), 280.0, np.float32), {"mode": "forecast", "ground_m": 50.0, "quality": []}

    def run(fc, **kw):
        calls.clear()
        with mock.patch.object(api, "_global_runtime", lambda b: Clim()), mock.patch.object(api, "_global_forecast", lambda b: fc):
            return ta.global_atmosphere(0.0, 0.0, "2026-12-03 12:00", tz="UTC", n=3, **kw)
    df, info = run(Fc())
    assert calls == ["climate"] and "mode" not in info                                  # default: climate only, info unchanged
    df, info = run(Fc(), mode="auto")
    assert calls == ["forecast"] and info["mode"] == "forecast" and df.to_numpy().max() == 280 and "dz_m" not in info
    _, info = run(Fc("partial"), mode="auto")
    assert calls == ["climate"] and any("gate status partial" in q for q in info["quality"])
    _, info = run(Fc(err=LookupError("lead 300 h outside")), mode="auto")
    assert calls == ["forecast", "climate"] and any(q.startswith("forecast-unavailable:LookupError") for q in info["quality"])
    base, _ = run(Fc(), mode="forecast")
    for m in ("forecast", "auto"):                                                   # elevation= shifts the forecast too
        df, info = run(Fc(), mode=m, elevation=95.0)
        assert calls == ["forecast"] and info["dz_m"] == 45.0 and info["heights_above"] == "site"
        assert info["site_shift"] == "reindex" and "site-shift-unscored-on-forecast" in info["quality"]
        assert not np.array_equal(df.to_numpy(), base.to_numpy())
    _, info = run(Fc(), mode="forecast", elevation=50.0)
    assert info["dz_m"] == 0 and info["site_shift"] is None and info["quality"] == []   # site at grid: no shift
    _, info = run(Fc(), mode="forecast", elevation=1500.0)
    assert "site_shift_note" in info
    assert raises(ValueError, run, Fc(), mode="forecast", elevation=1e5) and calls == []  # refused before the fetch
    assert raises(ValueError, run, Fc(), mode="bogus")
    assert cli._split_mode(["--lat", "0", "--mode", "auto", "--n", "5"]) == ("auto", ["--lat", "0", "--n", "5"])
    assert cli._split_mode(["--lat", "0"]) == ("climate", ["--lat", "0"])
    assert cli.main(["global", "--mode", "bogus", "--lat", "0", "--lon", "0", "--when", "2026-12-03"]) == 2
    with mock.patch.object(api, "_global_runtime", lambda b: Clim()), mock.patch.object(api, "_global_forecast", lambda b: Fc()):
        calls.clear()
        assert cli.main(["global", "--mode", "auto", "--lat", "0", "--lon", "0", "--when", "2026-12-03 12:00", "--n", "2"]) == 0
        assert calls == ["forecast"]                                                      # naive --when is UTC


def test_site_shift_torch_free():
    """GX8: the default site shift ("reindex") imports and runs without torch (fresh interpreter, torch blocked)."""
    import subprocess
    code = ("import sys, numpy as np\n"
            "class B:\n"
            "    def find_spec(self, n, *a):\n"
            "        if n == 'torch' or n.startswith('torch.'): raise ModuleNotFoundError('torch blocked')\n"
            "sys.meta_path.insert(0, B())\n"
            "from tempest.output import site_shift as ss\n"
            "p = np.zeros((2, 179)); p[:, 88:132] = 280.0; p[:, 132:176] = 50.0; p[:, 176] = 285.0; p[:, 177] = 1e5; p[:, 178] = 60.0\n"
            "ss.apply(p, 120.0)\n"
            "assert 'torch' not in sys.modules and np.isfinite(p).all()\n")
    r = subprocess.run([sys.executable, "-c", code], cwd=str(HERE.parents[1]), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def main() -> int:
    tests =[(n, f) for n, f in globals().items() if n.startswith("test_") and callable(f)]
    installed = ta.is_installed()
    failed = skipped = 0
    for name, fn in tests:
        if getattr(fn, "live", False) and not installed:
            print(f"SKIP {name} (Tempest assets not present)")
            skipped += 1
            continue
        try:
            fn()
            print(f"ok   {name}")
        except Exception:
            failed += 1
            print(f"FAIL {name}")
            traceback.print_exc()
    print(f"\n{len(tests) - failed - skipped} passed, {failed} failed, {skipped} skipped")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
