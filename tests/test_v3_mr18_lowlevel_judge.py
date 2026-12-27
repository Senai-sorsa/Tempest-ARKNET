"""mr.18 low-level judge: time bins, sensor heights, sensor choice, day swing, calm and inversion shares on made-up reports."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import v3_mr18_lowlevel_judge as J  # noqa: E402


@pytest.mark.parametrize("lon", [-179.5, -100.0, 0.0, 77.3, 179.9])
def test_case_time_is_the_bin_centre(lon):
    for b in range(8):
        t = J.case_time(2020, 2, b, lon)
        k, ok = J.solar_bin([t], lon)
        assert (t.year, t.month, t.day) == (2020, 2, 15) and k[0] == b and ok[0]
        h = (t.hour + lon / 15 - J.BIN_H[b] - J.phase(lon)) % 24
        assert t.hour % 3 == 0 and min(h, 24 - h) < 1e-6 and abs(J.phase(lon)) <= 1.5


def test_three_hourly_stations_keep_all_bins_at_any_longitude():
    t = pd.date_range("2020-01-01", periods=8, freq="3h")
    for lon in np.arange(-180, 180, 7.3):
        b, ok = J.solar_bin(t, lon)
        assert ok.all() and sorted(b) == list(range(8))


def test_heights():
    x = np.zeros((1, 19)); x[0, :6] = [3, 5, 6, 7, 8, 9]; x[0, 12:18] = [10, 11, 12, 13, 14, 15]; x[0, 18] = 8
    assert J.at_wind(x, 7) == 3 and J.at_wind(x, 30) == 4 and J.at_wind(x, 100) == 6 and J.at_wind(x, 250) == 8.5
    assert J.at_temp(x, 1) == 8 and J.at_temp(x, 2) == 8 and J.at_temp(x, 6) == 9 and J.at_temp(x, 30) == 10.5 and J.at_temp(x, 200) == 14


def test_tower_sensor_choice():
    f = lambda v, z, n, y=2020, s="S1": [f"a/hourly/{v}agl{z}{s}/{v}agl{z}{s}_{y}{m:02d}.nc" for m in range(1, n + 1)]
    s = J.tower_sensors(f("wind", 80, 12) + f("wind", 98, 6) + f("wind", 12, 3) + f("wind", 10, 9, 2016) + f("ta", 2, 5), J.YEARS)
    assert [q and q[1] for q in s["w"]] == [None, 12.0, None, 98.0, None] and s["T"][0][1] == 2.0 and s["T"][3] is None


def _world(scale=1.0, sites=4):
    """reports with a day swing in 10 m wind; the net has scale x that swing and the same spread"""
    rng = np.random.default_rng(0); C, oc, W, T, X = [], [], [], [], []
    for s in range(sites):
        for m in range(1, 13):
            for b in range(8):
                c = np.cos(2 * np.pi * (J.BIN_H[b] - 14) / 24)
                w = np.full((60, 5), np.nan); t = np.full((60, 5), np.nan)
                w[:, 1] = 5 + 2 * c + rng.normal(0, .5, 60); w[:, 3] = 9 - c + rng.normal(0, .5, 60)
                t[:, 0] = 10 + 4 * c + rng.normal(0, .2, 60); t[:, 3] = 10 + rng.normal(0, .2, 60)
                x = np.zeros((J.NQ, 19)); x[:, 0] = 5 + 2 * scale * c + rng.normal(0, .5, J.NQ); x[:, 1:6] = (9 - c + rng.normal(0, .5, J.NQ))[:, None]
                x[:, 18] = 10 + 4 * c + rng.normal(0, .2, J.NQ); x[:, 12:18] = (10 + rng.normal(0, .2, J.NQ))[:, None]
                oc.append(np.full(60, len(C))); C.append((s, m, b)); W.append(w); T.append(t); X.append(x)
    C = np.array(C); h = np.tile([np.nan, 10, np.nan, 100, np.nan], (sites, 1)); ht = np.tile([2, np.nan, np.nan, 100, np.nan], (sites, 1))
    d = dict(lon=np.zeros(sites), site=C[:, 0], month=C[:, 1], bin=C[:, 2], group=np.array(["tower"] * sites), hW=h, hT=ht, obs_case=np.concatenate(oc),
             obs_W=np.concatenate(W), obs_T=np.concatenate(T), past=np.full((len(C), 2, 5, J.NQ), np.nan))
    return d, np.array(X)


def test_read_finds_a_weak_day_swing():
    cs = np.arange(4 * 96)
    full, half = (_world(q) for q in (1.0, .5))
    a, b = (J.case_stats(d, x, cs) for d, x in (full, half))
    ra, rb = (J.read(full[0], k, cs, np.random.default_rng(0))["tower"] for k in (a, b))
    assert abs(ra["wind_10"]["swing_share"][0] - 1) < .05 and abs(rb["wind_10"]["swing_share"][0] - .5) < .05
    assert ra["wind_10"]["peak_h_obs_net"][0] == pytest.approx(14, abs=.2) and ra["wind_10"]["peak_gap_h"] < .3
    assert ra["wind_100"]["peak_h_obs_net"][0] == pytest.approx(2, abs=.4)
    o, n, k = ra["inv_night_obs_net"]; assert o > .9 and abs(o - n) < .05 and k == 4
    assert ra["inv_day_obs_net"][0] < .05 and ra["shear_night_obs_net"][0] > ra["shear_day_obs_net"][0]
    c = J.compare(full[0], a, b, cs, np.random.default_rng(0))["tower"]
    assert c["wind_10"][1] > 0 and c["T_2"][0] == pytest.approx(0, abs=1e-9)      # half the swing scores worse; T is untouched


def test_calm_share_and_site_cases():
    n = 3 * 366 * 24; t = pd.date_range("2019-01-01", periods=n, freq="h")
    t = t[t.year <= 2021]; W = np.full((len(t), 5), np.nan); W[:, 1] = np.where(np.arange(len(t)) % 2, 0.0, 4.0)
    cases, rows, past = J.site_cases(t, W, np.full_like(W, np.nan), 15.0, 0)
    assert len(cases) == 96 and {c[0] for c in cases} == set(J.YEARS) and np.isnan(past).all()      # no 2014-18 reports: no own past
    assert (np.bincount(rows[0].astype(int)) >= J.MIN_N).all()
    assert J.site_cases(t[:24 * 40], W[:24 * 40], np.full_like(W[:24 * 40], np.nan), 15.0, 0)[0][0][:2] == (2019, 1)


def test_fit_ids_are_only_the_stations_with_rows(tmp_path):
    import inspect
    p = tmp_path / "rows.npz"
    np.savez(p, airport_station=np.array([-1, -1, 2, 0, 2], np.int16), airport_ids=np.array(["A", "B", "C"]))
    f = next(v for k, v in list(globals().items()) if inspect.ismodule(v) and hasattr(v, "fit_ids")).fit_ids
    assert list(f(p)) == ["A", "C"]
