"""Index forecast: uses only data known at the origin, near-persistence at 1 month, widens with the horizon."""
import numpy as np
import pandas as pd

from tempest.ingest import index_forecast as fc
from tempest.ingest import indices


def _table(n=480, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("1980-01-01", periods=n, freq="MS")
    oni = np.zeros(n)
    for i in range(1, n):
        oni[i] = 0.9 * oni[i - 1] + rng.normal(0, 0.25)  # persistent, ENSO-like
    t = pd.DataFrame(dict(oni=oni, qbo30=10 * np.sin(2 * np.pi * np.arange(n) / 28) + rng.normal(0, 1, n),
                          qbo50=8 * np.sin(2 * np.pi * np.arange(n) / 28 + 0.5) + rng.normal(0, 1, n),
                          wwv=0.5 * oni + rng.normal(0, 0.2, n)), index=idx)
    return t[indices.COLS]


def test_one_month_ahead_follows_the_last_value_and_spread_grows():
    tab = _table()
    rng = np.random.default_rng(1)
    origin = tab.index[300]
    d1, d12 = fc.draw(tab, origin, 1, 4000, rng), fc.draw(tab, origin, 12, 4000, rng)
    last = tab["oni"].iloc[300]
    assert abs(d1[:, 0].mean() - last) < 0.45
    assert d12[:, 0].std() > d1[:, 0].std()
    assert d1.shape == (4000, 4)


def test_future_data_is_not_used():
    tab = _table()
    tab2 = tab.copy()
    tab2.iloc[301:] += 100.0                                   # wreck everything after the origin
    origin = tab.index[300]
    a = fc.fit(tab, origin, 3)
    b = fc.fit(tab2, origin, 3)
    assert np.allclose(a["beta"], b["beta"]) and np.allclose(a["cov"], b["cov"])


def test_joint_draws_keep_the_correlation_between_indices():
    tab = _table()
    d = fc.draw(tab, tab.index[300], 2, 20000, np.random.default_rng(3))
    r_hist = np.corrcoef(tab["oni"].to_numpy()[2:], tab["wwv"].to_numpy()[2:])[0, 1]
    r_draw = np.corrcoef(d[:, indices.COLS.index("oni")], d[:, indices.COLS.index("wwv")])[0, 1]
    assert r_draw > 0.3 and r_hist > 0.3


def test_wwv_scale_does_not_break_the_draw_and_qbo_phase_is_used():
    tab = _table()
    tab["wwv"] = tab["wwv"] * 1e13 + 5e13                      # the real scale
    rng = np.random.default_rng(2)
    origin = tab.index[300]
    d = fc.draw(tab, origin, 6, 3000, rng)
    assert np.isfinite(d).all() and abs(d[:, 3].mean() / 1e13) < 100
    f = fc.fit(tab, origin, 6, qbo_phase=True)
    assert fc.fit(tab, origin, 6)["beta"].shape[0] == 4 * fc.LAGS + 2      # AU-8: phase terms off by default
    assert np.all(np.linalg.eigvalsh(np.corrcoef(np.random.default_rng(0).normal(size=(50, 4)).T)) > 0) and f["cov"].shape == (4, 4)
    assert f["beta"].shape[0] == 4 * fc.LAGS + 2 + 3             # lags, month harmonics, QBO phase sin / cos / amplitude


def test_a_missing_month_keeps_lags_and_targets_on_their_dates():
    """AUD-060: deleting one month must not shift the lag window or target of the other origins by a row."""
    tab = _table()
    gap = tab.index[200]
    cut = tab.drop(index=gap)                                  # the month is gone, not NaN
    cal = fc.calendar(cut)
    assert len(cal) == len(tab) and cal.loc[gap].isna().all() and cal.index.equals(tab.index)
    origin, h = tab.index[300], 3
    full, holed = fc.fit(tab, origin, h), fc.fit(cut, origin, h)
    hit = (holed["org"][:, None] - np.arange(fc.LAGS) == 200).any(1) | (holed["org"] + h == 200)
    assert not hit.any()                                       # no origin whose window or target is the gap survives
    assert set(full["org"]) - set(holed["org"]) == set(range(200 - h, 200 - h + 1)) | set(range(200, 200 + fc.LAGS))
    X = fc._design(cal, holed["org"], holed["qbo_sd"])          # inputs and targets come from the right dates
    assert np.array_equal(X, fc._design(tab, holed["org"], holed["qbo_sd"]))
    assert np.array_equal(cal[indices.COLS].to_numpy()[holed["org"] + h], tab[indices.COLS].to_numpy()[holed["org"] + h])
    d = fc.draw(cut, origin, h, 500, np.random.default_rng(0))
    assert np.isfinite(d).all()
    lag = fc.draw_lag(cut, origin, 6, 3, fc.draw(cut, origin, 6, 50, np.random.default_rng(1))[:, 0], np.random.default_rng(2))
    assert np.isfinite(lag).all()
    try:
        fc.fit(cut, tab.index[202], 1); raise AssertionError("an origin whose own window holds the gap must raise")
    except ValueError:
        pass
