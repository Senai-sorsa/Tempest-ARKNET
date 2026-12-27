"""V3 s1.200 + dr.31: opt-in launch-day update of the global climate set on one earlier balloon (api kw balloon=)."""
import os
import shutil

import numpy as np
import pandas as pd
import pytest

from tempest.output import launch_day as ld

BANK = "data/kit/v3/s1200"
NEED = ("m1_memory.npz", "m3_law.npz", "m5_matrix.npz", "observe_profile.npz")
have_bank = all(os.path.exists(os.path.join(BANK, f)) for f in NEED)


def _balloon(H, x, t, lat=-23.0, lon=133.0):
    return dict(heights_m=np.asarray(H, float), u=x[0], v=x[1], T=x[2], time_utc=t, lat=lat, lon=lon)


def test_levels_and_checks():
    H = np.array([10.0, 500, 1000, 4000, 9000])
    s = _balloon([10, 1000, 6000], np.array([[1, 2, 3], [0, 0, 0], [290, 280, 250.0]]), "2022-01-01 00:00")
    y = ld.balloon_levels(s, H)
    assert np.isclose(y[0, 1], 1 + 490 / 990) and np.isnan(y[0, 4])
    s2 = dict(s, u=np.array([1, np.nan, 3.0]))
    assert np.isnan(ld.balloon_levels(s2, H)[0, 2])            # 5990 m gap > 2500 m
    with pytest.raises(ValueError):
        ld.balloon_levels(dict(s, T=np.array([290, 280, 400.0])), H)
    assert ld.check(s, -23.0, 133.0, "2022-01-01 12:00", "s1200") == (12.0, None)
    assert ld.check(s, -23.0, 133.0, "2022-01-03 00:00", "s1200")[1].startswith("age-48h")
    assert ld.check(s, -23.0, 133.0, "2022-01-03 00:00", "dr31")[1] is None
    assert ld.check(s, -23.0, 133.0, "2022-01-04 01:00", "dr31")[1].startswith("age-73h")
    assert ld.check(s, -21.0, 133.0, "2022-01-01 12:00", "s1200")[1].startswith("not-own-station")
    with pytest.raises(ValueError):
        ld.check(s, -23.0, 133.0, "2021-12-31 12:00", "s1200")


@pytest.fixture
def bank(tmp_path, monkeypatch):
    if not have_bank:
        pytest.skip("s1.200 bank not present")
    from tempest_arknet import api
    if not os.path.isdir(api.GLOBAL_BUNDLE):
        pytest.skip("global bundle not present")
    for f in NEED:
        shutil.copy(os.path.join(BANK, f), tmp_path / f)
    np.savez(tmp_path / "storm_coef.npz", co_12=np.zeros((3, 5, 6)), co_24=np.zeros((3, 5, 6)))   # sizes 1 = pattern form
    monkeypatch.setattr(api, "LAUNCH_DAY_BANK", str(tmp_path))
    ld.load.cache_clear()
    yield api
    ld.load.cache_clear()


def test_api_off_on(bank):
    api = bank
    site = api.LaunchSite("t", -23.0, 133.0, 300.0)
    t = pd.Timestamp("2022-07-01 12:00", tz="UTC")
    off, io = api._global_climate_set(site, t, 20, 5)
    off2, _ = api._global_climate_set(site, t, 20, 5, balloon=None)
    for k in ("u", "v", "T", "RH", "t2m", "sp", "p", "rho"):
        assert np.array_equal(off[k], off2[k])
    H = api._core.HEIGHTS
    x0 = np.stack([off[v][0] for v in ("u", "v", "T")]) + np.array([5.0, -5.0, 3.0])[:, None]
    for age, form, applied in ((12, "s1200", True), (24, "s1200", True), (48, "s1200", False), (48, "dr31", True), (80, "dr31", False)):
        bal = _balloon(H, x0, t.tz_localize(None) - pd.Timedelta(hours=age))
        on, ii = api._global_climate_set(site, t, 20, 5, balloon=bal, balloon_form=form)
        fl = [q for q in ii["quality"] if q.startswith(ld.FLAG)]
        assert len(fl) == 1 and (("not-applied" in fl[0]) != applied), (age, form, fl)
        assert [q for q in ii["quality"] if not q.startswith(ld.FLAG)] == io["quality"]
        for k in ("RH", "sp", "rh2m"):
            assert np.array_equal(on[k], off[k])
        if applied:
            assert not np.array_equal(on["u"], off["u"]) and np.isfinite(on["p"]).all() and np.isfinite(on["rho"]).all()
            assert on["u"].shape == off["u"].shape
            # members move toward the balloon's departure
            assert abs(on["u"].mean(0) - x0[0]).mean() < abs(off["u"].mean(0) - x0[0]).mean()
        else:
            for k in ("u", "v", "T", "t2m", "p", "rho"):
                assert np.array_equal(on[k], off[k])
    far = _balloon(H, x0, t.tz_localize(None) - pd.Timedelta(hours=12), lat=-20.0)
    on, ii = api._global_climate_set(site, t, 20, 5, balloon=far)
    assert np.array_equal(on["u"], off["u"]) and any("not-own-station" in q for q in ii["quality"])


def test_missing_bank_is_flagged(bank, monkeypatch, tmp_path):
    api = bank
    monkeypatch.setattr(api, "LAUNCH_DAY_BANK", str(tmp_path / "none"))
    ld.load.cache_clear()
    site = api.LaunchSite("t", -23.0, 133.0, 300.0)
    t = pd.Timestamp("2022-07-01 12:00", tz="UTC")
    off, _ = api._global_climate_set(site, t, 10, 5)
    bal = _balloon(api._core.HEIGHTS, np.stack([off[v][0] for v in ("u", "v", "T")]), "2022-07-01 00:00")
    on, ii = api._global_climate_set(site, t, 10, 5, balloon=bal)
    assert np.array_equal(on["u"], off["u"]) and any("unavailable" in q for q in ii["quality"])
    with pytest.raises(ValueError):
        api._global_climate_set(site, t, 10, 5, balloon=[bal])


def test_nonfinite_storm_coef_is_flagged(bank, tmp_path):
    # t23_v2: a NaN storm row (v1 fit, 24 h belt 0) must not reach the members; the bank is refused and the output stays off
    api = bank
    co = np.zeros((3, 5, 6)); co[0, 3] = np.nan
    np.savez(tmp_path / "storm_coef.npz", co_12=np.zeros((3, 5, 6)), co_24=co)
    ld.load.cache_clear()
    with pytest.raises(ValueError, match="non-finite"):
        ld.load(str(tmp_path))
    ld.load.cache_clear()
    site = api.LaunchSite("t", -3.0, 133.0, 300.0)
    t = pd.Timestamp("2022-07-01 12:00", tz="UTC")
    off, _ = api._global_climate_set(site, t, 10, 5)
    bal = _balloon(api._core.HEIGHTS, np.stack([off[v][0] for v in ("u", "v", "T")]), "2022-06-30 12:00", lat=-3.0)
    on, ii = api._global_climate_set(site, t, 10, 5, balloon=bal)
    assert np.array_equal(on["T"], off["T"]) and any("unavailable:ValueError" in q for q in ii["quality"])


def test_carry_fresh_optin(bank):
    # s1.200 v3: carry= / fresh= None is the served form bit for bit; factors 1 give the same; factors act below 5 km only
    api = bank
    import sys
    sys.path[:0] = ["scripts/global"]
    import v3_s1200_fit_carry as FC
    M = ld.load(api.LAUNCH_DAY_BANK)
    H = np.asarray(api._core.HEIGHTS, float)
    rng = np.random.default_rng(3)
    x = rng.normal(0, 3, (12, 3, len(H))) + np.array([5.0, 1.0, 270.0])[:, None]
    m0 = x.mean(0) + 0.5
    y = m0 + rng.normal(0, 2, m0.shape)
    for arm in ("storm", "pattern", "uniform"):
        a0 = ld.update_s1200(x, m0, y, 12.0, -23.0, M, arm=arm)
        assert np.array_equal(a0, ld.update_s1200(x, m0, y, 12.0, -23.0, M, arm=arm, carry=None, fresh=None))
        assert np.allclose(a0, ld.update_s1200(x, m0, y, 12.0, -23.0, M, arm=arm, carry=np.ones((3, len(H))), fresh=np.ones((3, len(H)))))
    nb = len(M["E"])
    C = {f"{k}_{l}": np.full((nb, 3, 2), 0.5) for k in ("ca", "fs") for l in ld.LAGS}
    ca, fs = ld.carry_factors(C, 12, 0, H)
    assert ca.shape == (3, len(H)) and (ca[:, H <= 5000] == 0.5).all() and (ca[:, H > 5000] == 1).all()
    a0 = ld.update_s1200(x, m0, y, 12.0, -23.0, M)
    a1 = ld.update_s1200(x, m0, y, 12.0, -23.0, M, carry=ca, fresh=fs)
    assert np.array_equal(a0[:, :, H > 5000], a1[:, :, H > 5000]) and not np.allclose(a0[:, :, H <= 5000], a1[:, :, H <= 5000])
    # fit: d = .4 c exactly -> carry .4, residual 0 -> fresh at its .3 floor
    c = rng.normal(0, 1, (3, len(H)))
    ca_, fs_ = FC.factors(FC.sums(c, 0.4 * c, rng.normal(0, 1, (5, 3, len(H)))))
    assert np.allclose(ca_, 0.4) and np.allclose(fs_, 0.3)
