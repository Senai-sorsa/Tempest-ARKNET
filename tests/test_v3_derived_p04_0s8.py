"""V3 0s8 (blueprint P0-4): opt-in derived extras k_therm, knudsen / knudsen_slip, freezing_level_m, a_moist."""
import numpy as np
import pandas as pd

from tempest.profiles import thermo
from tempest_arknet import rocketry as rk
from tempest_arknet.tests.test_rocketry import SITE, mc_fake


def _frame(T, rh, z):
    p = 101325.0 * np.exp(-np.asarray(z, float) / 7400.0)
    return pd.DataFrame(dict(alt_m=z, temp=T, p=p, rho=p / (thermo.RD * np.asarray(T, float)), rh=rh))


def test_defaults_off_and_bit_for_bit():
    m = mc_fake().mean
    base = rk.derived(m, SITE.lat)
    assert rk.DERIVED_EXTRA is False and not {"a_moist", "k_therm", "knudsen"} & set(base.columns)
    d = rk.derived(m, SITE.lat, extra=True)
    assert d[base.columns].equals(base)


def test_values():
    z = np.array([0.0, 1000.0, 2000.0, 3000.0])
    T = np.array([288.15, 281.65, 275.15, 268.65])
    d = rk.derived(_frame(T, np.zeros(4), z), 30.0, extra=True)
    # dry air: a_moist = sqrt(cp/cv Rd T) ~ sqrt(1.4 Rd T)
    assert np.allclose(d["a_moist"], np.sqrt(1.4 * thermo.RD * T), rtol=2e-4)
    assert abs(d["k_therm"].iloc[0] - 0.025326) < 2e-5                    # US76 table, sea level
    assert abs(d["freezing_level_m"].iloc[0] - (2000 + 1000 * 2.0 / 6.5)) < 1e-6
    assert d["freezing_level_m"].nunique() == 1
    assert np.allclose(d["knudsen"], d["mean_free_path_m"] / rk.KN_L_CHAR_M) and not d["knudsen_slip"].any()
    wet = rk.derived(_frame(T, np.full(4, 100.0), z), 30.0, extra=True)
    assert (wet["a_moist"] > d["a_moist"]).all()                            # vapour raises a (~0.1-0.3 % at saturation)
    assert (wet["a_moist"] / d["a_moist"] - 1).max() < 0.01


def test_knudsen_slip_high(monkeypatch):
    z = np.array([78000.0, 82000.0, 86000.0])
    T = np.array([200.0, 192.0, 187.0])
    f = pd.DataFrame(dict(alt_m=z, temp=T, p=np.array([1.7, 0.85, 0.37]), rho=np.array([1.7, 0.85, 0.37]) / (thermo.RD * T)))
    d = rk.derived(f, 30.0, extra=True)
    assert "a_moist" not in d and np.isnan(d["freezing_level_m"].iloc[0])
    assert 0.005 < d["knudsen"].iloc[-1] < 0.02 and d["knudsen"].is_monotonic_increasing   # 1 m body: Kn ~ 0.01 at 86 km
    monkeypatch.setattr(rk, "KN_L_CHAR_M", 0.5)
    d2 = rk.derived(f, 30.0, extra=True)
    assert d2["knudsen_slip"].iloc[-1] and np.allclose(d2["knudsen"], 2 * d["knudsen"])
