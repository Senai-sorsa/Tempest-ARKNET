"""Regression tests for the fixes from the 2026-12-04 second audit verification, run 2 (REBUILD_LOCAL_EXPERIMENTS.md)."""
import os
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_d2_001_periodic_blend_has_no_midnight_jump():
    from tempest.calibrate.station import blend_weights
    t = dict(lat=np.array([40.0]), lon=np.array([-105.0]))
    sh = np.array([23.999, 0.0, 5.0, 17.0])
    _, old = blend_weights(t, np.full(4, 40.0), np.full(4, -105.0), sh)
    _, new = blend_weights(t, np.full(4, 40.0), np.full(4, -105.0), sh, periodic=True)
    assert old[0] == 0.0 and old[1] == 1.0                       # default unchanged (the cliff)
    assert abs(new[0] - new[1]) < 1e-3 and new[2] == pytest.approx(1.0) and new[3] == pytest.approx(0.0)


def test_d2_002_tailcal_all_nan_cell_stays_one():
    from tempest.forecast.tailcal import fit_from_quantiles
    n, rng = 600, np.random.default_rng(0)
    y = rng.standard_normal((n, 2))
    q = np.stack([np.full((n, 2), v) for v in (-2.6, -1.6, 1.6, 2.6)])
    q[:, :, 1] = np.nan                                          # var 1: no finite quantiles at all
    tab = fit_from_quantiles(q, y, np.ones(n, int), np.array([0, 1]), smooth=False)
    assert tab["n"][0, 1] == 0 and tab["lo"][0, 1] == 1.0 and tab["hi"][0, 1] == 1.0


def test_d3_002_pre_record_dates_are_flagged():
    from tempest_weather.sources.indices import Indices
    ind = Indices(np.load(os.path.join(ROOT, "tempest_weather", "assets", "indices.npz")))
    v, note = ind.draws(datetime(1970, 6, 15), 3, np.random.default_rng(0), expected=True)
    assert note.startswith("date before the index record") and v.shape == (3, 4)
    _, note2 = ind.draws(datetime(2000, 6, 15), 3, np.random.default_rng(0), expected=True)
    assert note2 == "observed"


def test_d2_003_analog_nan_lag_stays_nan():
    from tempest.ingest import indices
    idx = pd.date_range("1980-01-01", "2000-12-01", freq="MS")
    t = pd.DataFrame({c: np.sin(np.arange(len(idx)) / (3 + k)) for k, c in enumerate(indices.COLS)}, index=idx)
    t.loc["1990-10-01"] = np.nan
    out = indices.analog(t, pd.DatetimeIndex(["1991-01-15", "1995-01-15"]), 90, 4, np.random.default_rng(0), before=1995)
    assert np.isnan(out[0]).all() and np.isfinite(out[1]).all()


def test_d2_004_pit_m_plus_1_is_flat():
    from tempest.scoring.extras import pit_table
    rng = np.random.default_rng(0)
    x, y = rng.standard_normal((20000, 50, 1)), rng.standard_normal((20000, 1))
    g = [("v", "b", slice(0, 1))]
    old = pit_table(x, y, g).iloc[0, 2:].to_numpy(float)
    new = pit_table(x, y, g, m_plus_1=True).iloc[0, 2:].to_numpy(float)
    assert old[9] > 0.11 and abs(new[9] - 0.1) < 0.01


def test_d2_006_enc_out_of_range_is_missing():
    from tempest.ingest.igra_to_heights import MISSING, enc
    assert list(enc(np.array([4000.0, -4000.0, 12.34, np.nan]), 10)) == [MISSING, MISSING, 123, MISSING]


def test_d2_007_scenarios_skip_zero_weight():
    from tempest.forecast.scenarios import scenarios
    s = scenarios({"x": np.array([1.0, 1.1, 5.0, 9.0])}, lambda d: d["x"], pcts=(50,), weights=[1.0, 0.0, 1.0, 0.0])
    assert s[0]["index"] in (0, 2)


def test_d2_008_merra2_lon_180():
    from tempest.ingest.fetch_merra2 import box_index
    assert box_index(-90, 90, -180, 180) == (0, 360, 0, 575)


def test_d3_001_v1_interp_top_level():
    from tempest_weather.forecast import interp_columns
    out = interp_columns(np.array([[10.0, 100, 1000, 18000]]), np.array([[1.0, 2, 3, 4]]), [10, 1000, 18000])
    assert np.allclose(out, [[1.0, 3.0, 4.0]])


def test_d3_004_boundary_inputs_no_level_above_ground():
    from tempest_weather.forecast import G0, boundary_inputs
    z = np.array([[1000.0, 2000.0], [1000.0, 3000.0]]) * G0
    lapse, dpd = boundary_inputs(np.full((2, 2), 280.0), np.full((2, 2), 50.0), z, np.array([285.0, 285.0]), np.array([2500.0, 2500.0]) * G0)
    assert np.isnan(lapse[0]) and np.isnan(dpd[0]) and np.isfinite(lapse[1])


def test_d3_005_bilinear_other_longitude_convention():
    from tempest_weather import _core
    lat = np.array([40.0, 40, 41, 41])
    _, w = _core.bilinear(lat, np.array([253.0, 254, 253, 254]), 40.5, -106.5)
    assert np.allclose(w, 0.25)


def test_d3_006_v1_tail_above_86km():
    from tempest_weather.flight_sim_readers import _Tail
    assert _Tail(86100.0, 200.0, 0.3).at(86100.0) == (200.0, 0.3)


def test_d3_007_dryden_input_checks():
    from tempest_weather.flight import dryden
    z = np.array([0.0, 100.0, 500.0])
    u = np.ones((1, 3)) * 5
    with pytest.raises(ValueError):
        dryden.envelopes(z, u, u, u + 280, z0=10.0)
    with pytest.raises(ValueError):
        dryden.synthesize(z, u, u, u + 280, uw_corr=1.5)


def test_d3_008_metar_cor_and_bad_direction():
    from tempest_weather_v2 import metar
    m = metar.parse("METAR COR KTCS 011200Z 18010KT 10SM 20/05 A3000")
    assert m.station == "KTCS" and m.wind_from_deg == 180     # a direction > 360 stays as parsed: Launch.observe refuses it (E4 test)


def test_d3_009_roughness_nan_direction():
    from tempest_weather_v2.roughness import RoughnessMap
    rm = RoughnessMap(np.full((4, 12, 2, 2), 128, np.uint8), 40.0, -105.0, 0.1, 0.1)
    z = rm.z0(40.0, -105.0, np.array([180.0, np.nan]), 6)
    assert np.isfinite(z[0]) and np.isnan(z[1])


def test_d3_010_sitecal_calm_and_method():
    from tempest_weather_v2.sitecal import apply_site
    cal = dict(method="quantile", src=np.linspace(1.0, 10.0, 99), dst=np.linspace(2.0, 12.0, 99))
    assert apply_site(cal, [0.0])[0] == pytest.approx(2.0)      # default unchanged
    assert apply_site(cal, [0.0], calm_zero=True)[0] == 0.0
    with pytest.raises(ValueError):
        apply_site(dict(method="nope"), [1.0])


def test_d3_011_download_resumable_rejects_unknown_kwargs(tmp_path):
    from tempest_weather_v2 import _net
    with pytest.raises(TypeError):
        _net.download_resumable("http://x", str(tmp_path / "f"), retries=3)


def test_d3_012_bias_ur5_antimeridian():
    from tempest_weather import ur5
    T = dict(lat=np.array([0.0, 0.0]), lon=np.array([179.9, -170.0]))
    assert ur5.nearest(T, 0.0, -179.9) == 0


def test_d2_010_soak_tz_aware():
    from tempest.output.soak import Library
    lib = Library.__new__(Library)
    lib.t_start, lib.years, lib.window, lib.n = pd.Timestamp("2000-01-01"), np.array([2001]), 1, 10 ** 6
    a = lib.candidates(pd.Timestamp("2021-06-01 12:00", tz="UTC"))
    b = lib.candidates(pd.Timestamp("2021-06-01 12:00"))
    assert np.array_equal(a, b)


def test_d3_013_weather_str_without_fields():
    from tempest_weather_v2.results import Weather
    w = Weather.__new__(Weather)
    w.label, w.fields = "x", lambda: []
    assert str(w) == "x"
