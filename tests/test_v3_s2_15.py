"""V3 s2.15: profile-coupled Dryden / von Karman scales (tempest/gust/turbulence.py)."""
import numpy as np

from tempest.gust import turbulence as tb

FT, KT = 0.3048, 0.514444


def test_mil_low_altitude_reference():
    # MIL-F-8785C at h = 500 ft, W20 = 30 kt, worked by hand: k = 0.177 + 0.000823*500 = 0.5885
    s = tb.mil_scales(500 * FT, 30 * KT)
    assert np.isclose(s["sigma_w"] / KT, 3.0)
    assert np.isclose(s["sigma_u"] / KT, 3.0 / 0.5885 ** 0.4, rtol=1e-12)
    assert np.isclose(s["sigma_u"] / KT, 3.7088, atol=1e-3)
    assert np.isclose(s["L_w"] / FT, 500.0)
    assert np.isclose(s["L_u"] / FT, 944.6, atol=0.5)
    assert np.allclose(s["sigma_v"], s["sigma_u"]) and np.allclose(s["L_v"], s["L_u"])


def test_mil_high_altitude_and_blend():
    hi = tb.mil_scales(3000 * FT, 10.0)
    assert np.isclose(hi["L_u"] / FT, 1750) and np.isclose(hi["L_w"] / FT, 1750)
    assert np.isclose(tb.mil_scales(3000 * FT, 10.0, form="vonkarman")["L_u"] / FT, 2500)
    at1000 = tb.mil_scales(1000 * FT, 10.0)                            # k = 1 at 1000 ft: all scales meet
    assert np.isclose(at1000["L_u"] / FT, 1000) and np.isclose(at1000["sigma_u"], at1000["sigma_w"])
    mid = tb.mil_scales(1500 * FT, 10.0)
    assert np.isclose(mid["L_w"] / FT, 0.5 * (1000 + 1750))


def _profile(z, lapse, shear):
    T = 300.0 - lapse * z
    return shear * z / 1000 + 5.0, np.zeros_like(z), T


def test_neutral_profile_reproduces_mil():
    z = np.array([10, 50, 100, 200, 300, 500, 1000, 2000.0])
    u, v, T = _profile(z, tb.G / tb.CP, 2.0)                           # dry adiabat: N^2 = 0, Ri = 0
    out = tb.profile_scales(z, u[None], v[None], T[None], day=False, blh=np.array([500.0]))
    w20 = 5.02 * np.log(6 / 0.03) / np.log(10 / 0.03)
    ref = tb.mil_scales(z, w20)
    for c in ("sigma_u", "sigma_w", "L_u", "L_w"):
        assert np.allclose(out[c][0], ref[c], rtol=1e-12), c


def test_day_cbl_above_night_inversion_and_collapse():
    z = np.array([10, 50, 100, 200, 300, 500, 1000, 2000.0])
    ud, vd, Td = _profile(z, 0.0098, 1.0)
    un, vn, Tn = _profile(z, -0.02, 1.0)                               # strong inversion
    d = tb.profile_scales(z, ud[None], vd[None], Td[None], day=True, blh=np.array([1500.0]))
    n = tb.profile_scales(z, un[None], vn[None], Tn[None], day=False)
    low = z < 1000
    assert (d["sigma_w"][0, low] > n["sigma_w"][0, low]).all()
    assert d["w_star"][0] > 1.0 and n["w_star"][0] == 0.0
    assert np.isclose(tb.ri_factor(0.25), 1.5) and tb.ri_factor(2.0) < 0.01 and tb.ri_factor(-1.0) == 1.0
    assert (n["L_w"][0] <= tb.mil_scales(z, 1.0)["L_w"] + 1e-9).all()  # buoyancy length caps L in the inversion


def test_bulk_blh():
    z = np.array([10, 100, 500, 1000, 1500, 2000, 3000.0])
    T = np.where(z < 1000, 300 - tb.G / tb.CP * z, 300 - tb.G / tb.CP * 1000 + 0.005 * (z - 1000))
    assert tb.bulk_blh(z, np.full_like(z, 5.0)[None], np.zeros_like(z)[None], T[None])[0] in (1500.0, 2000.0)
