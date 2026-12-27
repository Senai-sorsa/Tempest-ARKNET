"""V3 opt-ins: s1.221 upper="served", s1.223 low_rows=True, s1.224 / mr.12 the gust column. Off = the old output bit for bit."""
from unittest import mock

import numpy as np
import pandas as pd
import pytest

import tempest_arknet as ta
from tempest_arknet import api, export
from tempest_arknet import rocketry as rk
from tempest_arknet.tests.test_rocketry import SITE, WHEN, fake_atm
from tempest_arknet.tests.test_tempest_arknet import with_fake

COLS = ("u", "v", "temp", "rh", "p", "rho")


def _mc(n=4, low_rows=None, **kw):
    kw.update({} if low_rows is None else dict(low_rows=low_rows))
    return with_fake(lambda: ta.monte_carlo(SITE, WHEN, "UTC", n=n, **kw), n=n)[0]


def _gmc(n=4, **kw):
    atm, _ = fake_atm(n=n, seed=0)
    x = np.column_stack([atm["u"], atm["v"], atm["T"], atm["RH"], atm["t2m"], atm["sp"], atm["rh2m"]])
    with mock.patch.object(api, "global_atmosphere", lambda *a, **k: (pd.DataFrame(x), dict(ground_m=SITE.elev_m, quality=[]))):
        return rk.global_monte_carlo(SITE.lat, SITE.lon, WHEN, "UTC", n=n, name=SITE.name, elevation=SITE.elev_m, **kw)


# ---- s1.223
def test_altitudes_low_rows():
    e = SITE.elev_m
    a, b = api._altitudes(SITE, 5000, 250), api._altitudes(SITE, 5000, 250, low_rows=True)
    assert np.array_equal(b[np.isin(b, a)], a) and np.allclose(b[:7] - e, [0, 10, 50, 100, 150, 200, 250])
    assert np.allclose(api._altitudes(SITE, e + 120, 50, low_rows=True) - e, [0, 10, 50, 100])   # no doubles, none above the top


@pytest.mark.parametrize("kw", [dict(top_m=9000), dict(top_m=60_000), dict(top_m=9000, few=3), dict(top_m=9000, subgrid=True, subgrid_t=False)])
def test_low_rows_monte_carlo(kw):
    off, no, on = _mc(**kw), _mc(low_rows=False, **kw), _mc(low_rows=True, **kw)
    assert off.runs.equals(no.runs) and off.mean.equals(no.mean)
    z, z0 = on.mean["alt_m"].to_numpy(), off.mean["alt_m"].to_numpy()
    keep = np.isin(z, z0)
    assert keep.sum() == len(z0) and len(z) == len(z0) + 5
    if "subgrid" in kw:                                   # its texture is one draw over the whole grid: finite, same size only
        assert all(np.isfinite(on.values(c)).all() for c in COLS)
        return
    for c in COLS:
        assert np.array_equal(on.values(c)[:, keep], off.values(c)), c
    if "few" not in kw and kw["top_m"] == 9000:
        fine = _mc(step_m=10, top_m=SITE.elev_m + 250)
        m = np.isin(np.round(fine.mean["alt_m"] - SITE.elev_m, 6), api.LOW_ROWS_M)
        for c in COLS:
            np.testing.assert_allclose(on.values(c)[:, ~keep], fine.values(c)[:, m], rtol=1e-3, err_msg=c)


def test_low_rows_global_and_subgrid_t_refused():
    off, on = _gmc(top_m=8000), _gmc(top_m=8000, low_rows=True)
    keep = np.isin(on.mean["alt_m"], off.mean["alt_m"])
    assert (~keep).sum() == 5
    for c in COLS:
        assert np.array_equal(on.values(c)[:, keep], off.values(c)), c
    with pytest.raises(ValueError, match="low_rows"):
        _mc(top_m=9000, low_rows=True, subgrid="raw", subgrid_t=True)


# ---- s1.221
def test_upper_served():
    n, top = 60, 80_000
    off, no, on = _gmc(n, top_m=30_000), _gmc(n, top_m=30_000, upper=None), _gmc(n, top_m=top, upper="served")
    assert off.runs.equals(no.runs) and off.info["quality"] == no.info["quality"]
    ref = _mc(n, top_m=top, realism="tables", seed=0)   # global_monte_carlo's default seed
    z = on.mean["alt_m"].to_numpy()
    assert np.array_equal(z, ref.mean["alt_m"].to_numpy())
    low = z <= SITE.elev_m + api.TOP_AGL_M
    z30 = off.mean["alt_m"].to_numpy()
    for c in COLS:
        assert np.array_equal(on.values(c)[:, low], off.values(c)[:, z30 <= SITE.elev_m + api.TOP_AGL_M]), c
    hi = z >= 20_000
    for c in ("u", "v", "temp", "rho"):
        a, b = on.values(c)[:, hi], ref.values(c)[:, hi]
        np.testing.assert_allclose(a.std(0), b.std(0), rtol=.01, err_msg=c)
        assert (np.abs(a.mean(0) - b.mean(0)) <= .01 * np.maximum(np.abs(b.mean(0)), b.std(0))).all(), c
    assert not any("standard-atmosphere" in q for q in on.info["quality"])
    with pytest.raises(ValueError, match="served"):
        _gmc(upper="msis")


# ---- s1.224 / mr.12
def test_gust_column(tmp_path):
    from tempest.gust.turbulence import profile_scales
    mc = _mc(top_m=9000)
    r = mc.run_profile(1)
    old, dflt = ta.openrocket_wind_csv(mc.mean, tmp_path / "a.csv"), ta.openrocket_wind_csv(mc.mean, tmp_path / "b.csv", stddev="spread")
    assert old.read_bytes() == dflt.read_bytes()
    z = r["alt_m"].to_numpy() - SITE.elev_m
    z[0] = 10.0                                           # the ground row carries the 10 m wind
    for day in (True, False):
        g = pd.read_csv(ta.openrocket_wind_csv(r, tmp_path / "g.csv", stddev="gust", day=day))
        want = profile_scales(z, *(r[c].to_numpy()[None] for c in ("u", "v", "temp")), day=day)["sigma_u"][0]
        np.testing.assert_allclose(export.gust_sigma(r, day), want, rtol=0, atol=1e-6)
        np.testing.assert_allclose(g["stddev"], want, rtol=0, atol=5.1e-4)   # the file keeps 3 decimals, like every column
        assert (g["stddev"] >= 0).all() and (not day or g["stddev"].iloc[0] > 0)   # the fake night is so stable that the module gives 0
    low = _mc(top_m=9000, low_rows=True).run_profile(1)
    s = export.gust_sigma(low, True)
    assert len(s) == len(low) and s[0] == s[1]
    for bad in (dict(stddev="gust"), dict(stddev="x")):
        with pytest.raises(ValueError):
            ta.openrocket_wind_csv(r, tmp_path / "c.csv", **bad)
    with pytest.raises(ValueError, match="temp"):
        ta.openrocket_wind_csv(r.drop(columns="temp"), tmp_path / "c.csv", stddev="gust", day=True)
