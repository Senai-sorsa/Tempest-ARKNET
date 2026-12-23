"""V3 0r6: opt-in boundary-layer knobs in tempest_arknet/gram_output.py (BL_SEA_NEUTRAL, BL_H_MAX_M, C_STABLE,
BL_H_MIN_M). 0r7 PASS (seeds 2+3) -> C_NEUTRAL 0.15, C_STABLE 0.8, BL_H_MAX_M 1500, BL_H_MIN_M 50. 0r6 PASS vs ERA5 blh (seed 0 + seed 1) -> defaults BL_SEA_NEUTRAL True, BL_H_MAX_M 2000, C_NEUTRAL 0.20;
the old 0p8 scheme is the explicit sea=False, c_neutral=0.25, h_max=None call. Synthetic profile, no data needed."""
import numpy as np
import pytest

from tempest_arknet import gram_output as go

Z = np.arange(0.0, 6001.0, 100.0)
THETA = 300.0 + 0.004 * Z          # stable-ish column; parcel top where theta > theta0 + 0.5 -> 125 m


def _bl(**kw):
    return go.boundary_layer(5.0, kw.pop("elev", 50.0), kw.pop("lat", 28.5), Z, THETA, **kw)[0]


def test_defaults():
    assert go.BL_SEA_NEUTRAL is True and go.BL_H_MAX_M == 1500.0                       # 0r7 PASS seeds 2+3
    assert go.C_STABLE == 0.8 and go.BL_H_MIN_M == 50.0 and go.C_NEUTRAL == 0.15
    assert _bl() == _bl(sea=False, c_neutral=0.15, c_stable=0.8, h_max=1500.0, h_min=50.0)


def test_sea_is_neutral():
    day, night = _bl(sea=True), _bl(sea=True, elev=-10.0)
    assert day["Stability"] == night["Stability"] == 4
    assert day["BoundaryLayerDepth_m"] == pytest.approx(night["BoundaryLayerDepth_m"])
    assert day["BoundaryLayerDepth_m"] == pytest.approx(day["NeutralBoundaryLayerDepth_m"])


def test_cap_floor_stable():
    eq = _bl(sea=True, lat=1.0, c_neutral=0.25, h_max=float("inf"))   # old scheme: f floored at 5 deg -> deep layer
    assert eq["BoundaryLayerDepth_m"] > 3000.0
    assert _bl(sea=True, lat=1.0, h_max=3000.0)["BoundaryLayerDepth_m"] == 3000.0
    night = _bl(elev=-10.0)
    assert night["InverseLength_m"] > 0
    shallower = _bl(elev=-10.0, c_stable=0.4)
    assert shallower["BoundaryLayerDepth_m"] <= night["BoundaryLayerDepth_m"]
    assert _bl(elev=-10.0, h_min=5000.0)["BoundaryLayerDepth_m"] == 5000.0


def test_zi_override_not_capped():
    b = go.boundary_layer(5.0, 50.0, 28.5, Z, THETA, zi=4500.0, h_max=3000.0)[0]
    assert b["BoundaryLayerDepth_m"] == 4500.0


def test_module_knob_reaches_gram_output(monkeypatch):
    from tests.test_gram_output import _mc
    mc = _mc(lat=0.0, lon=-30.0)                     # mid-Atlantic: sea
    monkeypatch.setattr(go, "BL_SEA_NEUTRAL", False)
    base = go.gram_output(mc)
    monkeypatch.setattr(go, "BL_SEA_NEUTRAL", True)
    sea = go.gram_output(mc)
    assert sea.Stability.iloc[0] == 4
    assert base.Stability.iloc[0] != 4                # daytime land scheme there: unstable class
