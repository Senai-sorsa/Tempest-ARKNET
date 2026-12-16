"""Regression tests for the final external audit (SpaceX-FRR style, 2026-12-12) fixes."""
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_s2_04_scenarios_rejects_nan_outcome():
    from tempest.forecast.scenarios import scenarios
    s = {"x": np.arange(5.0)}
    with pytest.raises(ValueError, match="non-finite"):
        scenarios(s, lambda d: np.where(d["x"] == 0, np.nan, d["x"]))
    assert [r["index"] for r in scenarios(s, lambda d: d["x"], pcts=(0, 100))] == [0, 4]


def test_s1_01_fine_retie_keeps_unlawed_levels():
    from tempest_weather import coherence as C
    rng = np.random.default_rng(0)
    H = np.arange(100.0, 3001.0, 100.0)
    X = [rng.normal(size=(40, len(H))) for _ in range(3)]
    out = C.fine_retie(X, H, [0.0, 1.0, 2.0], np.random.default_rng(1))
    sel = (H >= C.RETIE_RANGE[0]) & (H <= C.RETIE_RANGE[1])
    Hs = H[sel]
    win = np.abs(Hs[:, None] - Hs[None, :]) <= C.RETIE_HALF_M
    D = np.eye(len(Hs)) - win / win.sum(1, keepdims=True)
    top = Hs >= C.RETIE_LAW[-1][0]                                   # the 3000 m level: no law covers it
    for x, o in zip(X, out):   # before the fix the 3000 m member anomaly collapsed to the ensemble mean (spread ~0)
        a, b = (x[:, sel] @ D.T)[:, top].ravel(), (o[:, sel] @ D.T)[:, top].ravel()
        assert np.corrcoef(a, b)[0, 1] > 0.95 and 0.9 < b.std() / a.std() < 1.1


def test_s1_02_tprime_calm_wind_is_finite():
    from tempest_arknet import subgrid as S
    n, F = 4, S.FINE
    z = np.zeros((n, len(F)))
    Tl = np.broadcast_to(288.0 - 0.0065 * F, (n, len(F))).copy()
    t = S.tprime(z, z, Tl, np.random.default_rng(0))
    assert np.isfinite(t).all()


def test_s1_03_nowcast_aware_and_iso_times_match_utc():
    from tempest_weather_v2 import nowcast as N
    A = N._asset()
    st = str(A["stations"][0])
    rows = {str(s): [(1.0, 0.5)] * 8 for s in A["stations"]}
    t = datetime(2022, 7, 1, 18)
    ref = N.predict(st, t, rows, N.LEADS[0])
    local = t.replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=-6)))
    assert N.predict(st, local, rows, N.LEADS[0]) == ref
    assert N.predict(st, "2022-07-01T18:00Z", rows, N.LEADS[0]) == ref


def test_s2_05_spatial_nan_fails_closed():
    from tempest.scoring.spatial import aoa_flag, shrink_weight
    assert list(aoa_flag([0.5, 1.2, 2.0, np.nan], 1.0)) == ["inside", "near", "outside", "outside"]
    np.testing.assert_array_equal(shrink_weight([0.5, np.nan, 3.0], 1.0), [1.0, 0.0, 0.0])


def test_s2_06_router_rejects_nan_lead():
    from tempest.forecast import router as R
    for f in (R.mode, R.climate_weight, R.ensemble_weight):
        with pytest.raises(ValueError):
            f(float("nan"))
    R.mode(3.0); R.climate_weight(3.0); R.ensemble_weight(3.0)


def test_s2_07_crps_cgauss_torch_matches_numpy_at_inf_bounds():
    torch = pytest.importorskip("torch")
    from tempest.forecast.modeF_global import crps_cgauss
    mu, sd, y = np.array([0.0, 1.0]), np.array([1.0, 2.0]), np.array([0.3, -0.5])
    lo, hi = np.array([-np.inf, -1.0]), np.array([np.inf, 3.0])
    ref = crps_cgauss(mu, sd, y, lo, hi)
    got = crps_cgauss(*(torch.tensor(a) for a in (mu, sd, y, lo, hi))).numpy()
    assert np.isfinite(got).all()
    np.testing.assert_allclose(got, ref, rtol=1e-6)


def test_s1_07_launch_window_dst_days(monkeypatch):
    from tempest_arknet import api
    seen = []

    class P:
        mean = pd.DataFrame({"alt_m": [0.0]})

    def fake(site, local, **kw):
        seen.append(local)
        return P()
    monkeypatch.setattr(api, "profile", fake)
    site = api.LaunchSite("x", lat=31.0, lon=-103.6, elev_m=900)
    api.launch_window(site, "2022-03-13", "America/Chicago", hours=[2, 3])   # 02:00 does not exist
    api.launch_window(site, "2022-11-06", "America/Chicago", hours=[1])      # 01:00 happens twice
    assert len(seen) == 3 and all(t.tzinfo is not None for t in seen)
    with pytest.raises(ValueError):
        api.launch_window(site, "2022-07-01", "America/Chicago", hours=[])


def test_s3_04_holdout_check_works_from_any_cwd(tmp_path):
    code = ("from tempest.geo.holdout import check, HoldoutError\n"
            "try:\n    check([37.9], [-75.5])\nexcept HoldoutError:\n    print('blocked')\n")
    r = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(ROOT)})
    assert r.stdout.strip() == "blocked", r.stderr


def test_s1_04_metar_visibility_fraction_is_not_temperature():
    from tempest_weather_v2 import metar
    m = metar.parse("KTCS 161553Z 22010KT 1 1/2 SM FG BKN002 18/17 A3012")
    assert (m.temp_c, m.dew_c) == (18.0, 17.0)


def test_params_raw_fr3_final():
    # FR-3 final seed-0 fit with band-3 s = 0.3, flipped after FR-4 + FR-6 2019 judges passed on both seeds.
    from tempest_arknet import subgrid
    assert subgrid.PARAMS_RAW == ((3.4, 1.5, 1000.0, 0.11, 0.6), (2.8, 1.5, 400.0, 0.049, 0.6), (3.1, 1.7, 800.0, 0.045, 0.3))


def test_s1_11_avionics_guards_and_trapping_flag():
    from tempest_weather.flight import avionics
    with pytest.raises(ValueError, match="two levels"):
        avionics.compute(np.array([0.0]), np.array([101325.0]), np.array([288.0]))
    z = np.array([0.0, 100.0, 200.0])
    r = avionics.compute(z, np.array([101325.0, 100130.0, 98950.0]), np.array([288.15, 287.5, 286.85]))
    assert r["trapping"].shape == r["k_factor"].shape and not r["trapping"].any()
    duct = avionics.compute(z, np.array([101325.0, 100130.0, 98950.0]), np.array([288.15, 287.5, 286.85]), np.array([100.0, 5.0, 5.0]))
    assert duct["trapping"][0, 0]                                       # a sharp humidity drop: dN/dz < -157 /km


def test_s1_10_rocketry_flat_layer_scale_height_is_nan():
    from tempest_arknet import rocketry
    f = pd.DataFrame(dict(alt_m=[0.0, 100.0, 200.0], temp=[288.0, 288.0, 288.0], p=[1e5, 1e5, 1e5], rho=[1.2, 1.19, 1.18]))
    with np.errstate(all="raise"):
        out = rocketry.derived(f, 30.0)
    assert np.isnan(out["p_scale_height_m"]).all() and np.isfinite(out["rho_scale_height_m"]).all()


def test_s2_10_gust_design_scalar_ws():
    from tempest.gust.model import design
    assert design(5.0, 100, 12).shape[0] == 1


def test_s2_12_stress_empty_table_writes_header_only(tmp_path):
    from tempest.scoring import stress
    names = ["doy_sin", "doy_cos", "hour_sin", "hour_cos", "oni"]
    rng = np.random.default_rng(0)
    cond = rng.normal(size=(20, 5))
    ens, truth = rng.normal(size=(20, 8, 2)), rng.normal(size=(20, 2))
    t = stress.write(str(tmp_path / "x"), ens, ens, truth, cond, names, [("t", "all", slice(None))], min_n=10**6)
    assert t.empty and list(t.columns) == ["season", "enso", "time", "var", "band", "n", "cov99", "skill15"]
    assert (tmp_path / "x_stress.csv").read_text().startswith("season,enso")


def test_s1_13_retry_after_is_capped():
    from tempest_weather_v2 import _net
    assert _net._backoff(0, "86400", np.random.default_rng(0)) == _net.MAX_RETRY_AFTER_S


def test_s1_16_engine_input_and_t_cap():
    sys.path.insert(0, str(ROOT / "tests"))
    from test_flight_engine import synthetic_pool
    from tempest_weather.flight import TempestFlightSimEngine
    eng = TempestFlightSimEngine(atm=synthetic_pool(n=800), info={"elevation_m": 1300.0})
    with pytest.raises(ValueError):
        eng.sample_sobol(np.array([0.5, 0.5]))
    b = eng.sample_sobol(np.random.default_rng(0).random((3, 4)))
    assert eng.check_outputs(b) == []
    b["T"] = b["T"].copy(); b["T"][0, 0] = 360.0
    assert any("350" in s for s in eng.check_outputs(b))


def test_s6_02_acoustics_rejects_source_below_ground():
    from tempest_weather.flight.acoustics import AcousticRayTracer
    z = np.linspace(0, 20000, 50)
    tr = AcousticRayTracer(z, 288.0 - 0.0065 * np.minimum(z, 11000), np.zeros(50), np.zeros(50))
    with pytest.raises(ValueError, match="above ground"):
        tr.trace_ray_fan(1000.0, [0.0], [30.0], ground_alt_m=1500.0)
    assert tr.trace_ray_fan(10000.0, [0.0], [30.0])["reaches_ground"].all()


def test_s1_17_profile_at_log_interp_and_direction():
    from tempest_arknet import api
    m = pd.DataFrame(dict(alt_m=[0.0, 1000.0], p=[1e5, 5e4], rho=[1.2, 0.6], temp=[288.0, 282.0], u=[0.0, 10.0], v=[-5.0, -5.0], dir_from=[0.0, 0.0]))
    prof = object.__new__(api.Profile)
    prof.mean = m
    r = prof.at(500.0)
    assert r["p"] == pytest.approx(np.sqrt(1e5 * 5e4)) and r["temp"] == pytest.approx(285.0)
    assert r["dir_from"] == pytest.approx(float(api.wind_dir_from(5.0, -5.0)))


def test_s1_05_stale_accepts_iso_and_naive_now():
    from tempest_weather_v2.launch import Launch
    L = object.__new__(Launch)
    object.__setattr__(L, "created", datetime(2022, 6, 1, 12, tzinfo=timezone.utc))
    assert not L.stale("2022-06-01T15:00:00Z") and L.stale(datetime(2022, 6, 2, 0, 0))


def test_s2_01_balloon_pool_drops_locked_and_handles_empty(tmp_path, monkeypatch):
    from tempest.calibrate.balloon_ranks import Pool
    monkeypatch.delenv("TEMPEST_FINAL_GLOBAL", raising=False)
    assert Pool(2022, str(tmp_path)).near(31.94, -102.19, 500, 3) == []
    np.savez(tmp_path / "locked.npz", lat=np.array([37.9]), lon=np.array([-75.5]))
    np.savez(tmp_path / "open.npz", lat=np.array([31.94]), lon=np.array([-102.19]))
    p = Pool(2022, str(tmp_path))
    assert p.near(31.94, -102.19, 2000, 5) == [0] and [Path(f).name for f in p.files] == ["open.npz"]


def test_s2_02_clim_fit_refuses_test_years():
    from tempest.geo import clim
    t = pd.date_range("2020-01-01", "2025-12-31", freq="D").to_numpy("datetime64[h]")
    with pytest.raises(ValueError):
        clim.fit(t, -100.0, np.ones(len(t)))
    with pytest.raises(ValueError, match="2023"):
        clim.fit(t[:100], -100.0, np.ones(100), last_year=2025)


def test_s1_08_reader_si_calls_do_not_touch_shared_state():
    sys.path.insert(0, str(ROOT / "tempest_weather_v2" / "tests"))
    from test_readers import ELEV, make_samples
    from tempest_weather_v2.readers import Atmosphere
    s = make_samples()
    si = Atmosphere(s, 0, above_top="decay")
    us = Atmosphere(s, 0, above_top="decay", units="us", frame="ned", reference="agl")
    before = (us._ft, us.reference, us._perm, tuple(us._sign))
    for alt in (ELEV + 5.0, ELEV + 3000.0, ELEV + 40000.0):
        assert np.allclose(us.velocity(alt), si.velocity(alt)) and np.allclose(tuple(us.conditions(alt)), tuple(si.conditions(alt)))
    assert us.rocketpy_inputs() == si.rocketpy_inputs()
    assert (us._ft, us.reference, us._perm, tuple(us._sign)) == before


def test_s1_14_forecast_cache_write_is_unique_and_readable(tmp_path, monkeypatch):
    import gzip, json
    from tempest.output import global_forecast as gf
    monkeypatch.setattr(gf, "CACHE", tmp_path)
    now = datetime(2022, 6, 1, 7, tzinfo=timezone.utc)
    doc, err = gf._cached(31.9, -102.2, "2022-06-01", 870.0, now, lambda *a: {"hourly": {"x": [1]}})
    assert err is None and doc["hourly"]["x"] == [1]
    files = list(tmp_path.iterdir())
    assert len(files) == 1 and files[0].name.endswith(".json.gz")
    assert json.load(gzip.open(files[0], "rt"))["hourly"]["x"] == [1]


def test_s2_13_egpd_unpack_no_overflow():
    import numpy as np
    from tempest.calibrate import egpd
    X = np.ones((2, 1))
    s, xi, ka = egpd._unpack(np.array([1e4, 1e4, -1e4]), X)
    assert np.isfinite(s).all() and np.isfinite(xi) and ka > 0
    s0, xi0, ka0 = egpd._unpack(np.array([0.3, -1.0, 0.2]), X)
    assert np.allclose(s0, np.exp(0.3)) and xi0 == np.exp(-1.0) and ka0 == np.exp(0.2)


def test_s2_15_openmeteo_corrupt_cache_refetches(tmp_path, monkeypatch):
    import hashlib, json, os
    from tempest.ingest import openmeteo as om
    params = dict(latitude=1.0, longitude=2.0)
    url = om._url("elevation", params) if "elevation" in om.BASES else None
    api = "elevation" if url else next(iter(om.BASES))
    url = om._url(api, params)
    path = os.path.join(tmp_path, hashlib.sha256(url.encode()).hexdigest()[:32] + ".json")
    with open(path, "w") as f:
        f.write("{corrupted_json")
    monkeypatch.setattr(om, "fetcher", lambda u: json.dumps({"elevation": [5.0]}))
    assert om.get(api, params, cache_dir=str(tmp_path)) == {"elevation": [5.0]}
    with open(path) as f:
        assert json.load(f) == {"elevation": [5.0]}


def test_s6_03_global_bundle_error_is_catchable(tmp_path):
    import json
    import pytest
    from tempest.output import global_atmosphere as ga
    (tmp_path / "gates.json").write_text(json.dumps({"pass_all": False, "pass": {}}))
    with pytest.raises(Exception) as e:                  # a RuntimeError now, no longer only a SystemExit
        ga.GlobalAtmosphere(str(tmp_path))
    assert isinstance(e.value, ga.BundleError) and isinstance(e.value, SystemExit)


def test_s3_05_cli_window_flags_keep_all_variables():
    from tempest_weather_v2 import cli
    assert cli._split_variables(["midland", "wind_speed", "temperature"], True) == (("midland",), None, ["wind_speed", "temperature"])
    assert cli._split_variables(["midland", "2027-06-16 10:00", "wind_speed"]) == (("midland",), "2027-06-16 10:00", ["wind_speed"])


def test_s2_09_logger_p4_rejects_unphysical_members():
    from tempest.ops import logger_p4 as P4
    d = {"time": [f"2026-01-{i:02d}" for i in range(1, 47)]}
    for v in P4.DAILY:
        for m in range(P4.MEMBERS):
            d[v if m == 0 else f"{v}_member{m:02d}"] = [900.0 if v.startswith("surface_pressure") else 1.0] * 46
    assert P4.validate({"daily": d})[0]
    for v in P4.DAILY:
        for m in range(1, 20):
            d[f"{v}_member{m:02d}"] = [-9999.0] * 46
    assert not P4.validate({"daily": d})[0]


class _NotAllowed:
    pass


def test_s2_14_modeF_checkpoints_load_weights_only(tmp_path):
    import numpy as np
    import pytest
    import torch
    from tempest.forecast import modeF_global as mf
    ck = {"state": {"w": torch.ones(2)}, "xm": np.arange(3.0, dtype=np.float32), "names": ["u", "v"], "lag": 0}
    torch.save(ck, tmp_path / "ok.pt")
    got = mf.load_ck(tmp_path / "ok.pt")
    assert torch.equal(got["state"]["w"], ck["state"]["w"]) and np.array_equal(got["xm"], ck["xm"]) and got["names"] == ["u", "v"]

    torch.save({"x": _NotAllowed()}, tmp_path / "evil.pt")
    with pytest.raises(Exception):                         # arbitrary pickled objects are refused
        mf.load_ck(tmp_path / "evil.pt")


def test_s2_03_s3_02_test_year_guards_present():
    import inspect
    from tempest import export_onnx
    from tempest.calibrate import spread
    from tempest.scoring import score, sonde
    for mod in (export_onnx, spread):                      # both refuse 2026 always and 2024-25 without TEMPEST_FINAL_GLOBAL=1
        src = inspect.getsource(mod.main)
        assert ">= 2026 or" in src and ">= 2024 and os.environ.get(\"TEMPEST_FINAL_GLOBAL\") != \"1\"" in src
    assert "default=2021" in inspect.getsource(export_onnx.main)
    for mod in (score, sonde):                             # a calibration fitted on the scored years is refused unless asked
        src = inspect.getsource(mod)
        assert "--allow-cal-overlap" in src and "allow_cal_overlap" in src


def test_s3_13_profile_info_has_model_version():
    import inspect
    import tempest_arknet
    from tempest_arknet import api
    assert "model_version=MODEL_VERSION" in inspect.getsource(api) and tempest_arknet.MODEL_VERSION == "1.001"


def test_s1_13_offline_here_is_per_thread():
    import threading
    from tempest_weather_v2 import _net
    seen = {}
    gate, done = threading.Event(), threading.Event()

    def other():
        gate.wait(5)
        seen["other"] = _net.is_offline()
        done.set()
    t = threading.Thread(target=other)
    t.start()
    prev = _net._offline
    try:
        _net.set_offline(False)
        with _net.offline_here():
            assert _net.is_offline()
            gate.set()
            done.wait(5)
        assert not _net.is_offline()
    finally:
        _net.set_offline(prev)
    t.join(5)
    assert seen["other"] is False


def test_s2_08_health_fails_closed_and_skips_stray_files(tmp_path, monkeypatch):
    import gzip
    import sys
    from datetime import datetime, timezone
    import pytest
    from tempest.ops import health
    d = tmp_path / "raw" / "site" / "ecmwf_ifs025"
    d.mkdir(parents=True)
    for nm in ("20261210_00z", "backup"):
        with gzip.open(d / f"{nm}.json.gz", "wt") as f:
            f.write("{}")
    out = health.scan(str(tmp_path), datetime(2026, 12, 10, 6, tzinfo=timezone.utc))
    assert out["site/ecmwf_ifs025"]["files"] == 1           # backup.json.gz skipped, no crash
    monkeypatch.setattr(sys, "argv", ["health", "--root", str(tmp_path / "none"), "--assets", str(tmp_path)])
    monkeypatch.setattr(health, "assets_check", lambda p: dict(present=True, problems=[]))
    with pytest.raises(SystemExit) as e:                    # no ingest folders at all is a failure
        health.main()
    assert e.value.code == 1


def test_s2_11_to_profiles_survives_all_null_level():
    from tempest.nearterm import ensemble as en
    from test_nearterm import _doc
    clean = en.to_profiles(_doc())
    doc = _doc()
    for k in list(doc["hourly"]):
        if "_1000hPa" in k:                        # 1000 hPa is under ground at 860 hPa, so nulls must not change the column
            doc["hourly"][k] = [None] * len(doc["hourly"][k])
    nulled = en.to_profiles(doc)
    for k in ("u", "v", "T", "RH"):
        np.testing.assert_allclose(nulled[k], clean[k], equal_nan=True)


def test_s1_12_radar_get_honours_offline():
    from tempest_weather_v2 import _net, radar
    with _net.offline_here(), pytest.raises(_net.OfflineError):
        radar._get("https://example.invalid/nvw")


def test_s3_11_percentile_needs_openrocket_csv():
    import argparse
    from tempest_weather_v2 import cli
    with pytest.raises(ValueError, match="openrocket-csv"):
        cli.cmd_atmospheres(argparse.Namespace(percentile=50.0, format="tempest", rest=[]))

def test_s6_01_global_monte_carlo_uses_speed_of_sound_switch():
    src = (ROOT / "tempest_arknet" / "rocketry.py").read_text(encoding="utf-8")
    assert "api._core.thermo_column(" in src         # shared thermo path that honours set_speed_of_sound


def test_s1_18_declination_follows_launch_year():
    from tempest_weather_v2 import weather_calc as W
    d21, d29 = W.declination_deg(28.5, -80.6, 2021.0), W.declination_deg(28.5, -80.6, 2029.0)
    assert np.isfinite(d21) and np.isfinite(d29) and abs(d21 - d29) > 0.05   # secular variation is used, so the year matters
    mid = np.array(["2022-07-02T12:00"], dtype="datetime64[s]").astype("int64")
    year = float(np.clip(1970.0 + np.median(mid) / (365.2425 * 86400.0), 2020.0, 2030.0))   # same formula as Launch.weather
    assert 2022.4 < year < 2022.6
