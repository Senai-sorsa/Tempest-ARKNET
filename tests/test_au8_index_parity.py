"""AU-8 (New_Plan 15.3): the tool's index forecast (tempest_weather/sources/indices.py) equals tempest.ingest.index_forecast on the shipped snapshot."""
import pathlib
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from tempest.ingest import index_forecast as fc
from tempest_weather.sources.indices import COLS, Indices

SNAP = pathlib.Path(__file__).parents[1] / "tempest_weather" / "assets" / "indices.npz"


@pytest.mark.parametrize("h", [1, 6, 12])
def test_tool_forecast_equals_the_ingest_ridge(h):
    z = np.load(SNAP)
    ind = Indices(z)
    y, m = divmod(ind.last(), 100)
    k = y * 12 + m - 1 + h
    mean, cov, hh = ind.forecast(datetime(k // 12, k % 12 + 1, 15))
    assert hh == h
    months = pd.to_datetime([f"{v // 100}-{v % 100:02d}-01" for v in ind.months])
    tab = pd.DataFrame({c: np.asarray(z[c], float) for c in COLS}, index=months)
    f = fc.fit(tab, months[-1], h)
    x = (fc._design(tab.dropna(subset=COLS), np.array([f["pos"]]), f["qbo_sd"]) - f["mean_x"]) / f["sd_x"]
    mean_i = f["mean_y"] + f["scale"] * (x @ f["beta"])[0]
    cov_i = f["cov"] * np.outer(f["scale"], f["scale"])
    assert np.allclose(mean, mean_i, rtol=1e-6, atol=0)
    assert np.allclose(cov, cov_i, rtol=5e-3, atol=0)     # ddof 1 (tool) vs 0 (ingest) in the residual sd: n / (n - 1) with n ~ 500


@pytest.mark.parametrize("h", [1, 6])
def test_tool_forecast_equals_the_ingest_ridge_with_a_missing_month(h):
    """AUD-060 follow-up: one month deleted inside the record; the tool keeps lags and targets on their dates, as index_forecast.calendar does."""
    z = dict(np.load(SNAP))
    gap = len(z["months"]) - 40
    zg = {k: (np.delete(np.asarray(v), gap) if k in COLS + ["months"] else v) for k, v in z.items()}
    ind = Indices(zg)
    assert len(ind.months) == len(z["months"]) and np.isnan(ind.table[gap]).all()
    assert ind.observed(datetime(int(z["months"][gap]) // 100, int(z["months"][gap]) % 100, 15)) is None
    y, m = divmod(ind.last(), 100)
    k = y * 12 + m - 1 + h
    mean, cov, _ = ind.forecast(datetime(k // 12, k % 12 + 1, 15))
    months = pd.to_datetime([f"{v // 100}-{v % 100:02d}-01" for v in zg["months"]])
    tab = pd.DataFrame({c: np.asarray(zg[c], float) for c in COLS}, index=months)
    f = fc.fit(tab, months[-1], h)
    x = (fc._design(fc.calendar(tab), np.array([f["pos"]]), f["qbo_sd"]) - f["mean_x"]) / f["sd_x"]
    assert np.allclose(mean, f["mean_y"] + f["scale"] * (x @ f["beta"])[0], rtol=1e-6, atol=0)
    assert np.allclose(cov, f["cov"] * np.outer(f["scale"], f["scale"]), rtol=5e-3, atol=0)


def test_gap_free_snapshot_is_unchanged_by_the_calendar():
    z = np.load(SNAP)
    ind = Indices(z)
    assert np.array_equal(ind.months, np.asarray(z["months"]))
    assert np.array_equal(ind.table, np.stack([z[c] for c in COLS], 1).astype(float))
