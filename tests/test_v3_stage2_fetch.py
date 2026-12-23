"""Offline self-checks of the V3 stage 2 pullers (0pz): D22 point time series, D7 RO 8-40 km, D8 SABER / MLS."""
import importlib.util
import os

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", "global", name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_d22_encode_and_selftest():
    m = _load("fetch_d22_ts")
    m._selftest()
    s, b = m.encode([123456.0], [1500.4])
    assert s[0] == 1235 and b[0] == 1500 and s.dtype == np.int16


def test_d7_profile_and_year_lock():
    m = _load("fetch_d7_ro")
    m._selftest()
    assert m.Z[0] == 8000 and m.Z[-1] == 40000 and m.Z.size == 65
    with pytest.raises(ValueError):
        m.url("cosmic1", 2024, 11)


def test_d8_interp_and_days():
    m = _load("fetch_d8_satT")
    m._selftest()
    assert max(y for y, _, _ in m.day_list("saber")) == 2023
    assert m.Z[0] == 15 and m.Z[-1] == 110


def test_d31_tidi_selftest_and_lock():
    m = _load("fetch_d31_tidi")
    m.selftest()
    with pytest.raises(ValueError):
        m.year_files(2024)


def test_d32_wira_selftest():
    _load("parse_d32_wira").selftest()


def test_d8_balance_wind_selftest():
    _load("build_d8_balance_wind").selftest()


def test_e12b_mlt_wind_tidi_selftest_and_lock(tmp_path):
    m = _load("e12b_mlt_wind_tidi")
    m.selftest()
    # a 2024 file and an empty-day marker are never used
    np.savez(tmp_path / "2024_001.npz", z_km=np.array(m.LEV), u=np.zeros((1, 4)))
    np.savez(tmp_path / "2021_001.npz", none=np.array(1), source_file=np.array("x"))
    D, n = m.load(str(tmp_path), (2020, 2030))
    assert n == 1 and len(D["lat"]) == 0


def test_e12c_balance_vs_wira_selftest():
    _load("e12c_balance_vs_wira").selftest()


def test_e12d_upper_wind_layer_selftest_and_lock():
    m = _load("e12d_upper_wind_layer")
    m.selftest()
    B = dict(day=np.array([2021001, 2024001]), uc=np.zeros((2, 3, 1, 5)), vc=np.zeros((2, 3, 1, 5)),
             z_km=np.tile(np.array([30.0, 60.0, 90.0])[:, None], (2, 1, 1)))
    U, V, M = m.build(B, (2020, 2030))
    assert len(M) == 1                       # the 2024 day is never used


def test_build_upper_wind_bundle_selftest():
    _load("build_upper_wind_bundle").selftest()


def test_e12e_upper_T_mls_selftest():
    _load("e12e_upper_T_mls").selftest()


def test_e12f_mls_clim_vs_lidar_selftest():
    _load("e12f_mls_clim_vs_lidar").selftest()


def test_build_upper_T_bundle_selftest():
    _load("build_upper_T_bundle").selftest()


def test_e11_d6_upper_wind_selftest_and_lock():
    m = _load("e11_d6_upper_wind")
    m.selftest()
    with pytest.raises(ValueError):
        m.day_list(ROOT, 2024, 2024)


def test_e12g_upper_T_cosmic2_selftest_and_lock():
    m = _load("e12g_upper_T_cosmic2")
    m.selftest()
    with pytest.raises(ValueError):
        m.day_files(ROOT, (2022, 2024))


def test_e13a_upper_T_spread_selftest():
    _load("e13a_upper_T_spread").selftest()
    _load("e13b_upper_T_spread_lidar").selftest()


def test_f1a_cache_selftest_and_lock(monkeypatch, tmp_path):
    m = _load("f1a_cache")
    m.selftest()
    log = tmp_path / "pull.log"
    log.write_text("1991 done 10:00\nsomething\n1992 done 10:20\n")
    assert m.done_years(str(log)) == {1991, 1992}
    monkeypatch.setattr("sys.argv", ["f1a_cache.py", "--years", "2020", "2024", "--out", str(tmp_path / "c")])
    with pytest.raises(SystemExit):
        m.main()


def test_f1a_train_selftest_and_year_lock(monkeypatch):
    m = _load("f1a_train")
    m.selftest()
    monkeypatch.setattr("sys.argv", ["f1a_train.py", "--tag", "x", "--train", "1991", "2019", "--check", "2022", "2023"])
    with pytest.raises(SystemExit):
        m.main()


def test_f1a_mls_judge_selftest_and_lock(monkeypatch):
    m = _load("f1a_mls_judge")
    m.selftest()
    monkeypatch.setattr("sys.argv", ["f1a_mls_judge.py", "--pt", "x.pt", "--out", "x.json", "--years", "2023", "2024"])
    with pytest.raises(SystemExit):
        m.main()
