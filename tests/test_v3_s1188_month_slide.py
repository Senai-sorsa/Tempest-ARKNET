"""s1.188: api.MONTH_SLIDE (opt-in) reads the monthly QBO index and MLS wind table as lines between mid-months (no jump on the 1st)."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tempest_arknet import api
from tempest.output import month_slide as ms

REF = Path(__file__).resolve().parents[1] / "docs/ideas/upper_levels_2026-12-22/scripts_density"
have_wind = pytest.mark.skipif(not (Path(api.UPPER_WIND_BUNDLE) / "upper_wind.npz").exists(), reason="upper wind bundle not present")
have_idx = pytest.mark.skipif(not Path("data/raw/indices").exists(), reason="index table not present")


def test_default_off():
    assert api.MONTH_SLIDE is False


def test_weights_match_reference_and_keep_means():
    src = (REF / "b2_month_slide.py").read_text(encoding="utf-8")
    ns = {"np": np}
    a, b = src.index("ML = np.array"), src.index("def layer")        # the table-free part of the reference (weights, KEEP)
    exec(compile(src[a:b], "b2_weights", "exec"), ns)
    d = np.random.default_rng(0).uniform(0, 365.25, 500)
    for keep in (False, True):
        assert np.allclose(ms.weights(d, keep), ns["weights"](d, keep), atol=1e-12)
    w = ms.weights(ms._FINE, True)
    for k in range(12):                                                # each month's own mean is its table
        e = np.zeros(12); e[k] = 1.0
        assert np.allclose(w[ms._OWN == k].mean(0), e, atol=1e-9)
    assert np.allclose(ms.weights(d, True).sum(1), 1.0)
    j = ms.weights(np.array([31.0 - 1e-6, 31.0 + 1e-6]), True)        # no step at a month end
    assert np.abs(j[1] - j[0]).max() < 1e-5


@have_wind
def test_wind_clim_no_month_jump(monkeypatch):
    site = api.LaunchSite("t", 40.0, 10.0, 0.0)
    z = np.arange(36e3, 80e3, 2e3)
    t0, t1 = pd.Timestamp("2022-03-31 23:30", tz="UTC"), pd.Timestamp("2022-04-01 00:30", tz="UTC")
    base = [np.array(api._upper_wind_clim(site, t)[0](z)) for t in (t0, t1)]
    monkeypatch.setattr(api, "MONTH_SLIDE", True)
    new = [np.array(api._upper_wind_clim(site, t)[0](z)) for t in (t0, t1)]
    assert np.abs(base[1] - base[0]).max() > 5 * np.abs(new[1] - new[0]).max()
    assert np.isfinite(new[0]).all()
    monkeypatch.setattr(api, "MONTH_SLIDE", False)
    again = np.array(api._upper_wind_clim(site, t0)[0](z))
    assert np.array_equal(again, base[0])


@have_idx
def test_qbo_slide_line_and_mid_month():
    tab = api._qbo_table()
    m = pd.Timestamp("2021-06-01")
    mid = m + pd.Timedelta(days=15)
    q, src = ms.qbo(tab, mid, 3, 7)
    assert np.array_equal(q, np.tile(tab.loc[m, ["qbo30", "qbo50"]].to_numpy(float), (3, 1))) and src == "observed-month-slide"
    a, _ = ms.qbo(tab, pd.Timestamp("2021-06-30 23:30"), 1, 7)
    b, _ = ms.qbo(tab, pd.Timestamp("2021-07-01 00:30"), 1, 7)
    step = np.abs(tab.loc["2021-07-01", ["qbo30", "qbo50"]].to_numpy(float) - tab.loc[m, ["qbo30", "qbo50"]].to_numpy(float))
    assert (np.abs(b - a)[0] <= step / 100 + 1e-9).all()
    last = tab.index[-1]                                                # across the end of the record: line from the last
    t = last + pd.Timedelta(days=last.days_in_month - 0.01)             # observed month to its first forecast draw
    q2, s2 = ms.qbo(tab, t, 4, 9)
    assert s2.startswith("observed-to-ridge-forecast-1mo") and np.isfinite(q2).all() and q2.shape == (4, 2)


@have_idx
def test_balloon_extension_flag(monkeypatch):
    """off = old QBO bit for bit; on at mid-month = the same; on near a month end differs."""
    seen = []

    class Ext:
        gates = {"status": "x"}

        def sample(self, lat, lon, t, elev, top, q, seed=None):
            seen.append(np.array(q))
            return dict(T=top["T"], u=top["u"], v=top["v"])
    monkeypatch.setattr(api, "_strat_ext", lambda b: Ext())
    from tempest.output.strat_ext import TOP_M
    k = len(api._core.HEIGHTS)
    atm = {c: np.ones((2, k)) for c in ("u", "v", "T")}
    site = api.LaunchSite("t", 5.0, 0.0, 0.0)
    for tt in ("2021-06-16 00:00", "2021-06-30 23:00"):
        t = pd.Timestamp(tt, tz="UTC")
        _, f0 = api._balloon_extension(site, t, atm, 3)
        monkeypatch.setattr(api, "MONTH_SLIDE", True)
        _, f1 = api._balloon_extension(site, t, atm, 3)
        monkeypatch.setattr(api, "MONTH_SLIDE", False)
        assert "strat-extension-qbo:observed" in f0 and "strat-extension-qbo:observed-month-slide" in f1
    assert np.array_equal(seen[0], seen[1]) and not np.array_equal(seen[2], seen[3])
    assert len(TOP_M) > 0


have_f1a = pytest.mark.skipif(not Path("models/global/f1a_api_v1/f1a_api.npz").exists(), reason="f1a bundle not present")


def test_f1a_flag_default_off_and_inputs(monkeypatch):
    assert api.MONTH_SLIDE_F1A is False
    site = api.LaunchSite("x", 10.0, 20.0, 0.0)
    t = pd.Timestamp("2022-03-31 23:30", tz="UTC")
    d0, _ = api._f1a_inputs(site, t, 3)
    if d0 is None:
        pytest.skip("f1a bundle not present")
    assert "clim_w" not in d0
    monkeypatch.setattr(api, "MONTH_SLIDE_F1A", True)
    d1, _ = api._f1a_inputs(site, t, 3)
    assert np.allclose(d1["clim_w"], ms.weights(ms.doy_of(t.tz_convert(None)), keep=True)[0])


@have_f1a
def test_f1a_clim_slide():
    from tempest.output import upper_f1a as uf
    B = uf.load()
    C = B["clim"]
    lat = np.array([-62.3, -5.0, 0.0, 37.5, 81.0])
    m = np.array([0, 3, 6, 9, 11])
    plain = uf._clim_cols(C, lat, m)
    assert np.allclose(uf._clim_cols(C, lat, m, np.eye(12)[m]), plain, atol=1e-5)   # one-hot shares = the calendar month
    # the b3 reference 'slid' form
    LC = .5 * (uf.LAT_E[1:] + uf.LAT_E[:-1]); w = ms.weights(np.array([10., 80., 170., 260., 340.]), True)
    j = np.clip(np.searchsorted(LC, lat) - 1, 0, len(LC) - 2); f = np.clip((lat - LC[j]) / (LC[j + 1] - LC[j]), 0, 1)
    ref = sum(w[:, k, None, None] * ((1 - f)[:, None, None] * C[k].astype(float)[j] + f[:, None, None] * C[k].astype(float)[j + 1]) for k in range(12))
    assert np.allclose(uf._clim_cols(C, lat, m, w), ref, atol=1e-4)
    # whole net, fixed inputs: the jump of the mean over a month end shrinks; default path untouched
    X = np.zeros((4, 5, uf.Z.size)); X[:, 0, uf.IN_K] = 215.0; X[:, 4, uf.K34] = np.log(700.0)
    kw = dict(lat=20.0, lon=30.0, hour=0.0, seed=1)
    a = uf.draws_TUV(B, X, month=2, doy=89.98, with_mean=True, **{k: v for k, v in kw.items() if k != "hour"}, hour=23.5)
    b = uf.draws_TUV(B, X, month=3, doy=90.02, with_mean=True, **{k: v for k, v in kw.items() if k != "hour"}, hour=0.5)
    wa, wb = (ms.weights(np.array([x]), True)[0] for x in (89.98, 90.02))
    a2 = uf.draws_TUV(B, X, month=2, doy=89.98, with_mean=True, clim_w=wa, **{k: v for k, v in kw.items() if k != "hour"}, hour=23.5)
    b2 = uf.draws_TUV(B, X, month=3, doy=90.02, with_mean=True, clim_w=wb, **{k: v for k, v in kw.items() if k != "hour"}, hour=0.5)
    hard = np.abs(b[1] - a[1]).max(); soft = np.abs(b2[1] - a2[1]).max()
    assert soft < hard
    a0 = uf.draws_TUV(B, X, month=2, doy=89.98, with_mean=True, clim_w=None, **{k: v for k, v in kw.items() if k != "hour"}, hour=23.5)
    for x, y in zip(a, a0):
        assert np.array_equal(x, y)
