"""10 m wind filter: the rule itself, nothing else touched, off = bit for bit."""
import os, sys
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
import wind_qc as W

H = np.array([10, 50, 100, 150, 200, 300], float); N = np.nan


def test_rule_by_hand():
    u = np.array([[76, 15, 4, 4, 4, 5],      # fault: nothing above supports it
                  [65, 70, 74, 78, 80, 82],  # hurricane: supported
                  [59, 5, 4, 4, 4, 5],       # under the limit: never judged
                  [70, N, N, N, N, 70],      # no level at 50-200 m: not supported
                  [70, 68, 45, 20, 5, 5],    # interpolated from the fault: nearest level agrees, higher ones do not
                  [N, 5, 4, 4, 4, 5],        # missing stays missing
                  [90, 61, N, N, N, 5]], float)   # one finite level within 30 m/s supports it
    v = np.zeros_like(u)
    assert W.flag(u, v, H).tolist() == [True, False, False, True, True, False, False]
    u2 = np.array([[65, -65, -65, -65, -65, -65]], float)      # same speed, opposite direction: not supported
    assert W.flag(u2, np.zeros_like(u2), H).tolist() == [True]
    cu, cv, bad = W.clean(u, v, H)
    assert np.isnan(cu[bad, 0]).all() and np.isnan(cv[bad, 0]).all()
    assert np.array_equal(cu[:, 1:], u[:, 1:], equal_nan=True) and np.array_equal(cu[~bad], u[~bad], equal_nan=True)
    assert u[0, 0] == 76                                       # the input is not changed


def test_truth_switch(monkeypatch):
    y = {k: np.full((2, 6), 3.0) for k in ("u", "v", "T")}; y["u"][0, 0] = 90.0
    monkeypatch.delenv("E_WIND_QC", raising=False)
    assert W.truth(y, H) is y
    monkeypatch.setenv("E_WIND_QC", "1"); z = W.truth(y, H)
    assert np.isnan(z["u"][0, 0]) and np.isnan(z["v"][0, 0]) and z["T"] is y["T"] and np.isfinite(z["u"][1]).all()
    y["u"][1, 0] = 90.0; z = W.truth(y, H, years=[2022, 2024])      # locked years: never judged
    assert np.isnan(z["u"][0, 0]) and z["u"][1, 0] == 90.0
    monkeypatch.setenv("E_WIND_QC", "yes")
    with pytest.raises(SystemExit):
        W.truth(y, H)


def test_years_after_2023_are_not_logged():
    t = np.array(["2018-01-01T00", "2020-01-01T00", "2023-01-01T00", "2024-01-01T00"], "M8[h]")
    u = np.zeros((4, 6)); u[:, 0] = 90
    n, d = W._rows("x", "s", t, u, np.zeros((4, 6)), H)
    assert n == dict(fit_to_2018=1, screen_2019_21=1, dev_2022_23=1) and [q["time"][:4] for q in d] == ["2018", "2020", "2023"]
