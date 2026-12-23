"""V3 R3 truth (0pw): the NDACC lidar Ames 2110 parser (scripts/global/parse_ndacc_lidar.py)."""
import importlib.util
import os

import numpy as np

_P = os.path.join(os.path.dirname(__file__), "..", "scripts", "global", "parse_ndacc_lidar.py")
_spec = importlib.util.spec_from_file_location("parse_ndacc_lidar", _P)
pl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pl)


def test_selftest():
    pl._selftest()


def test_t_column_skips_derived_and_errors():
    assert pl.t_column(["Ozone (ppmv)", "Temperature Uncertainty (K)", "Lidar Temperature (K)"]) == 2
    assert pl.t_column(["Derived Potential Temperature (K)", "Temperature std-dev (K)"]) is None


def test_record_time_and_lock_year():
    names = ["Number of altitudes", "Year (UT)", "Month (UT)", "Day (UT)", "Hour - Mean (UT)", "Minute - Mean (UT)"]
    assert pl.record_time(names, np.array([5, 2023, 12, 31, 23, 59.0])) == np.datetime64("2023-12-31T23:59")
    assert pl.record_time(names, np.array([5, np.nan, 1, 1, 0, 0.0])) is None
    assert pl.LAST_YEAR == 2023
