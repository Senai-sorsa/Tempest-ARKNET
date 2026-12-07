"""Fixes from the 4-round deep audit (2026-12-06): S6-001 oni_lag, S6-002 subset 0-D flags, S3-007 norm_cdf on empty input,
S3-009 std_temperature below 0 m, S1-004 oracle_inputs, S2-004 global lon wrap formula."""
import datetime

import numpy as np


def _indices():
    from tempest_weather.sources.indices import Indices
    months = np.array([y * 100 + m for y in range(2000, 2004) for m in range(1, 13)])
    k = np.arange(len(months), dtype=float)
    z = dict(months=months, oni=np.sin(k / 5.0), qbo30=np.cos(k / 7.0), qbo50=np.sin(k / 9.0), wwv=1e13 * np.cos(k / 4.0),
             gmst_months=months, gmst=k / 100.0)
    return Indices(z), months, z


def test_oni_lag_observed_and_forecast():
    ind, months, z = _indices()
    i = int(np.flatnonzero(months == 200211)[0])
    assert ind.oni_lag(datetime.date(2003, 2, 15)) == float(z["oni"][i])            # 3 months back, across the year end
    assert np.isfinite(ind.oni_lag(datetime.date(2004, 6, 1)))                       # past the record: ridge forecast mean


def test_subset_passes_0d_flags():
    from tempest.forecast.modeF_global_eval import subset
    r = dict(a=np.arange(5.0), fix_rh=np.array(True))
    out = subset(r, np.array([1, 3]))
    assert out["a"].tolist() == [1.0, 3.0] and bool(out["fix_rh"])


def test_norm_cdf_empty_and_values():
    from tempest_weather.distributions.base import norm_cdf
    assert norm_cdf(np.array([])).shape == (0,)
    assert abs(float(norm_cdf(0.0)) - 0.5) < 1e-12


def test_std_temperature_below_sea_level():
    from tempest_arknet.api import std_temperature
    t = std_temperature(np.array([-200.0, 0.0, 100.0]))
    assert np.all(np.isfinite(t)) and abs(t[1] - 288.15) < 1e-9
    assert abs((t[0] - t[1]) / 200.0 - 0.0065) < 1e-9                                # first layer extended below 0 m


def test_oracle_inputs_are_active_daily_inputs():
    from tempest.generator.features import DAILY_INPUTS, FEATURES, oracle_inputs
    o = oracle_inputs()
    assert set(o) <= set(DAILY_INPUTS) and set(o) <= set(FEATURES)


def test_lon_wrap():
    w = lambda lon: (float(lon) + 180.0) % 360.0 - 180.0
    assert [w(x) for x in (0, 179.5, 180, 270, 359.75, -180)] == [0.0, 179.5, -180.0, -90.0, -0.25, -180.0]
