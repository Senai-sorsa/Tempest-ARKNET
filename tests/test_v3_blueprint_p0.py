"""V3 blueprint Phase 0 (rows 0s0-0s2): P0-2 hydrostatic spread_scale is tested in tempest_arknet/tests/test_rocketry.py;
here P0-3 (mixing_q finite and >= 0 over the whole 0-80 km T/p range) and P0-4 (opt-in derived extra columns)."""
import numpy as np

from tempest.profiles import thermo
from tempest_arknet import rocketry as rk
from tempest_arknet.tests.test_rocketry import SITE, mc_fake


def test_mixing_q_whole_range():
    t = np.linspace(130.0, 350.0, 221)[:, None]
    for p in (1.0, 100.0, 1e5):
        for rh in (0.0, 50.0, 100.0, 150.0):
            q = thermo.mixing_q(t, rh, p)
            assert np.all(np.isfinite(q)) and np.all(q >= 0) and np.all(q < 1), (p, rh)


def test_derived_extra_opt_in():
    m = mc_fake().mean
    base = rk.derived(m, SITE.lat)
    assert rk.DERIVED_EXTRA is False and "mean_free_path_m" not in base
    d = rk.derived(m, SITE.lat, extra=True)
    assert d[base.columns].equals(base)                                   # existing columns bit-for-bit
    assert 5e-8 < d["mean_free_path_m"].iloc[0] < 9e-8                    # ~66 nm near sea level
    assert (np.diff(d["mean_free_path_m"]) > 0).all()
    if "rh" in m:
        assert {"wet_bulb_k", "saturated"} <= set(d.columns)


def test_wet_bulb_stull():
    assert abs(rk.wet_bulb_stull(293.15, 50.0) - 273.15 - 13.7) < 0.1        # Stull 2011 worked example
    assert abs(rk.wet_bulb_stull(303.15, 99.0) - 303.15) < 0.3                # near saturation Tw ~ T
    assert np.isnan(rk.wet_bulb_stull(240.0, 50.0)) and np.isnan(rk.wet_bulb_stull(293.15, 2.0))
