"""s1.220 (peer P9): rocketry.global_monte_carlo without elevation= must not crash when global_atmosphere reports
info["elevation_m"] = None; it falls through to the grid ground. A real elevation_m or a given elevation is unchanged."""
from unittest import mock

import numpy as np
import pandas as pd

from tempest_arknet import api
from tempest_arknet import rocketry as rk
from tempest_arknet.tests.test_rocketry import SITE, WHEN, fake_atm


def _run(info, **kw):
    atm, _ = fake_atm(n=4, seed=2)
    x = np.column_stack([atm["u"], atm["v"], atm["T"], atm["RH"], atm["t2m"], atm["sp"], atm["rh2m"]])
    with mock.patch.object(api, "global_atmosphere", lambda *a, **k: (pd.DataFrame(x), dict(info))):
        return rk.global_monte_carlo(SITE.lat, SITE.lon, WHEN, "UTC", n=4, top_m=6000, **kw)


def test_none_elevation_falls_back_to_ground():
    g = _run(dict(ground_m=SITE.elev_m, elevation_m=None, quality=[]))
    ref = _run(dict(ground_m=SITE.elev_m, quality=[]))
    assert g.site.elev_m == SITE.elev_m
    for c in ("temp", "u", "p", "rho"):
        assert np.array_equal(g.values(c), ref.values(c)), c


def test_real_elevation_m_and_given_elevation_unchanged():
    assert _run(dict(ground_m=SITE.elev_m, elevation_m=SITE.elev_m + 50.0, quality=[])).site.elev_m == SITE.elev_m + 50.0
    assert _run(dict(ground_m=SITE.elev_m, elevation_m=None, quality=[]), elevation=SITE.elev_m + 20.0).site.elev_m \
        == SITE.elev_m + 20.0


def test_no_ground_at_all_is_zero():
    assert _run(dict(elevation_m=None, ground_m=None, quality=[])).site.elev_m == 0.0
