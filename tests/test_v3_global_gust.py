"""V3-16f (row 0p7b) / V3-16i (row 0pc): the global gust law (M1H = M1c + latitude knots) served by default in the
global forecast / climate sets."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tempest.gust import model as gm
from tempest_arknet import api

T = pd.Timestamp("2023-07-15 14:00", tz="UTC")


def test_params_match_the_fitted_file():
    f = Path("data/kit/v3/v3_16i_gust_params.npz")
    if not f.exists():
        pytest.skip("fit output not on this machine")
    d = np.load(f)
    assert str(d["chosen"]) == "M1H"
    assert np.allclose(d["M1H_theta"], api.GLOBAL_GUST["theta"], atol=1e-6)
    assert np.allclose(d["M1H_phi"], api.GLOBAL_GUST["phi"], atol=1e-6)
    assert np.allclose(d["knots"], api.GLOBAL_GUST_LAT_KNOTS)
    f0 = Path("data/kit/v3/v3_16f_gust_params.npz")
    if f0.exists():                                                    # base block = M1c (0p7b) unchanged
        d0 = np.load(f0)
        assert np.allclose(d0["M1c_theta"], api.GLOBAL_GUST["theta"][:7], atol=1e-6)
        assert np.allclose(d0["M1c_phi"], api.GLOBAL_GUST["phi"][:7], atol=1e-6)


def test_lat_weights():
    for lat, w in ((0.0, (1, 0, 0)), (-11.75, (1, 0, 0)), (34.25, (0, 1, 0)), (89.0, (0, 0, 1))):
        assert np.allclose(api._gust_lat_w(lat), w)
    w = api._gust_lat_w(23.0)
    assert w.sum() == pytest.approx(1.0) and 0 < w[0] < 1 and w[2] == 0


def test_latband_shifts_tropics_down_high_up_and_switch(monkeypatch):
    u, v = np.array([10.0]), np.array([0.0])
    on = {la: api._global_gust(la, 0.0, T, u, v) for la in (5.0, 70.0)}
    monkeypatch.setattr(api, "GLOBAL_GUST_LATBAND", False)
    off = {la: api._global_gust(la, 0.0, T, u, v) for la in (5.0, 70.0)}
    assert on[5.0][0][0] < off[5.0][0][0] and on[5.0][1][0] < off[5.0][1][0]      # tropics: lower, tighter
    assert on[70.0][0][0] > off[70.0][0][0] and on[70.0][1][0] > off[70.0][1][0]  # high lat: higher, wider
    X = gm.design(u, np.array([196.0]), np.array([14.0]))
    assert off[5.0][0][0] == pytest.approx(float((X @ api.GLOBAL_GUST["theta"][:7])[0]))   # off = M1c exactly


def test_law_shape_and_cap():
    u = np.array([0.0, 3.0, 8.0, 15.0, 20.0, 30.0]); v = np.zeros_like(u)
    mu, beta = api._global_gust(40.0, 10.0, T, u, v)
    assert mu.shape == beta.shape == (6,) and np.isfinite(mu).all() and (beta > 0).all()
    assert (np.diff(mu) > 0).all()                                     # stronger wind, stronger gust
    med = mu - beta * np.log(np.log(2.0))
    assert 1.0 < med[4] / 20.0 < 1.5                                   # gust factor at the cap
    assert med[5] / 30.0 == pytest.approx(med[4] / 20.0)               # held above the cap
    X = gm.design(np.array([8.0]), np.array([196.0]), np.array([(14 + 10 / 15) % 24]))
    X = np.hstack([X, api._gust_lat_w(40.0)[None]])
    assert mu[2] == pytest.approx(float((X @ api.GLOBAL_GUST["theta"])[0]))


def test_hemisphere_and_local_hour():
    u, v = np.array([10.0]), np.array([0.0])
    north = api._global_gust(40.0, 0.0, T, u, v)[0]
    south_jan = api._global_gust(-40.0, 0.0, pd.Timestamp("2023-01-13 14:00", tz="UTC"), u, v)[0]
    assert north[0] == pytest.approx(south_jan[0], abs=0.05)           # same season once shifted (~182.6 d)
    east = api._global_gust(40.0, 90.0, pd.Timestamp("2023-07-15 08:00", tz="UTC"), u, v)[0]
    assert east[0] == pytest.approx(api._global_gust(40.0, 0.0, pd.Timestamp("2023-07-15 14:00", tz="UTC"), u, v)[0][0], abs=0.02)


def test_off_switch(monkeypatch):
    monkeypatch.setattr(api, "GLOBAL_GUST_ON", False)
    assert api._global_gust(40.0, 0.0, T, np.ones(3), np.ones(3)) == (None, None)
