"""frame_departure (iss.45): a balloon profile that equals ERA5 in height above sea level gets a departure of 0 in the grid frame."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import frame_departure as F  # noqa: E402

H = np.asarray(F.B.HEIGHTS, float)


def test_removes_the_lapse_offset_and_keeps_a_real_one():
    grid = np.array([800.0, 800.0, 100.0]); site = np.array([100.0, 100.0, 100.0]); real = np.array([0.0, 0.5, 0.5])
    air = lambda z: 300 - 0.0065 * z                                      # noqa: E731
    era = air(grid[:, None] + H); bal = air(site[:, None] + H) + real[:, None]
    assert np.allclose((bal - era)[0], 4.55)                              # the double shift, as at Tenerife
    new = F.to_grid(era, bal, site - grid, 15.0)
    inner = H <= H.max() - 800
    assert np.allclose((new - era)[:, inner], real[:, None], atol=1e-3)
    assert np.array_equal(new[2], bal[2])                                 # dz = 0: unchanged


def test_levels_above_the_balloon_top_stay_era5():
    era = np.tile(300 - 0.0065 * H, (1, 1)); bal = era.copy(); low = H <= 5000; bal[:, low] += 1.0
    new = F.to_grid(era, bal, np.array([-300.0]), 15.0)
    assert np.allclose(new[0, H > 7500], era[0, H > 7500], atol=1e-4)
