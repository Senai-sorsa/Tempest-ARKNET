"""scripts/global/bufr_to_heights.py: nominal hour and the sounding -> 0-2 km grid step (no BUFR file needed)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
import bufr_to_heights as B  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS  # noqa: E402


def test_nominal_hour():
    t = np.array(["2021-06-01T03:46", "2021-05-31T23:15", "2021-06-01T11:00", "2021-06-01T00:10"], "datetime64[m]")
    assert list(B.nominal(t).astype(str)) == ["2021-06-01T06", "2021-06-01T00", "2021-06-01T12", "2021-06-01T00"]


def test_to_profile_below_ground_descent_and_wind():
    gph = np.r_[161.0, np.arange(760.0, 3800.0, 10.0), 1000.0]       # a below-ground standard level, the ascent, one descent level
    n = len(gph)
    p = 1e5 * np.exp(-(gph - 760.0) / 8000.0)
    tk = 300.0 - 0.0065 * (gph - 760.0)
    tk[-1] = 200.0                                                   # descent level: must not enter
    wdir, wspd = np.full(n, 270.0), np.full(n, 10.0)                 # from the west: u = +10, v = 0
    wdir[5] = 2147483647
    prof, lnp, sfc = B.to_profile(p, gph, tk, tk - 2.0, B._f(wdir), wspd, 760.0, np.asarray(HEIGHTS, float))
    h = np.asarray(HEIGHTS)
    low = h <= 2000
    assert np.allclose(prof[0, low], 10.0, atol=1e-4) and np.allclose(prof[1, low], 0.0, atol=1e-4)
    assert np.isnan(prof[:, ~low]).all() and np.isfinite(lnp[low]).all()
    assert abs(prof[2, h == 1000][0] - (300.0 - 0.0065 * 1000)) < 0.05   # ~geometric 1000 m above the ground, not the 1000 gpm descent level
    assert abs(sfc[0] - 300.0) < 1e-6 and abs(sfc[1] - 1e5) < 1e-6
    assert B.to_profile(p, gph, tk, tk, wdir, wspd, np.nan, h) is None


def test_bufr_pairs_substitute_and_nearest():
    import bufr_pairs as P
    h = np.asarray(HEIGHTS)
    obs = np.zeros((2, 4, len(h)), np.float32)
    b = np.full_like(obs, np.nan)
    b[0] = 5.0
    b[0, 0, 0] = np.nan
    out = P.substitute(obs, b)
    assert (out[0][:, h <= 2000][1:] == 5).all() and out[0, 0, 0] == 0 and (out[0][:, h > 2000] == 0).all() and (out[1] == 0).all()
    t = np.array(["2021-06-01T00", "2021-06-01T12"], "datetime64[h]")
    assert list(P.nearest(np.array(["2021-06-01T12", "2021-06-01T06"], "datetime64[h]"), t, 0)) == [1, -1]
