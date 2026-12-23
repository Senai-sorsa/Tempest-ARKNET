"""Self-check for tempest/ingest/era5_ml.py on a synthetic isothermal atmosphere (no GRIB needed)."""
import numpy as np
import pytest

from tempest.ingest import era5_ml as E


def _atm(T=250.0, nt=2, nlat=3, nlon=4):
    # 138 half levels: top 0 Pa, geometric 1..12000 Pa over half levels 1-62, then linear to 1000 hPa; b = 0
    a = np.concatenate([[0.0], np.geomspace(1.0, 12000.0, 62), np.linspace(12500.0, 1.0e5, 75)])
    b = np.zeros(138)
    levels = np.arange(1, 63)                                  # the pulled block, levels 1-62
    ps = np.full((nt, nlat, nlon), 1.0e5)
    ph = E.half_pressure(a, b, ps, levels)
    t = np.full((nt, len(levels), nlat, nlon), T)
    return a, b, levels, ps, ph, t


def test_half_pressure_shape_and_order():
    a, b, levels, ps, ph, t = _atm()
    assert ph.shape == (2, 3, 4, 63)
    assert ph[..., 0].max() == 0.0 and np.all(np.diff(ph, axis=-1) > 0)
    with pytest.raises(ValueError):
        E.half_pressure(a, b, ps, np.array([1, 2, 4]))


def test_isothermal_hypsometric_and_anchor():
    T = 250.0
    a, b, levels, ps, ph, t = _atm(T)
    phi = E.full_geopotential(t, ph)
    assert phi.shape == t.shape
    assert np.all(np.diff(phi, axis=1) < 0)                    # geopotential falls with level index (downward)
    phi_a = np.full(ps.shape, 16000.0 * E.G0)
    phi = E.anchor(phi, ph, phi_a, 10000.0)
    pf = np.moveaxis(E.full_pressure(ph), -1, 1)               # (nt, nl, nlat, nlon)
    # analytic isothermal: phi(p) = phi_a + RD T ln(1e4 / p); check every full level below the top one
    want = phi_a[:, None] + E.RD * T * np.log(1.0e4 / pf)
    rel = np.abs(phi[:, 1:] - want[:, 1:]) / np.abs(want[:, 1:])
    assert rel.max() < 0.005, rel.max()
    # 10 hPa: delta from the anchor within 0.5 % of RD T ln 10
    k = np.argmin(np.abs(pf[0, :, 0, 0] - 1000.0))
    d = phi[0, k, 0, 0] - phi_a[0, 0, 0]
    assert abs(d / (E.RD * T * np.log(1.0e4 / pf[0, k, 0, 0])) - 1) < 0.005
    with pytest.raises(ValueError):
        E.anchor(phi, ph, phi_a, 50000.0)                      # 500 hPa is below the pulled block


def test_geometric_height_and_on_heights():
    assert E.geometric_height(0.0) == 0.0
    h = 50e3
    zg = E.geometric_height(h * E.G0)
    assert zg > h and abs(zg - E.RE * h / (E.RE - h)) < 1e-6
    a, b, levels, ps, ph, t = _atm()
    phi = E.anchor(E.full_geopotential(t, ph), ph, 16000.0 * E.G0, 10000.0)
    z = E.geometric_height(phi)
    x = z / 1000.0                                             # a field linear in z
    zt = np.array([20e3, 30e3, 45e3, 500e3])
    out = E.on_heights(z, x, zt)
    assert out.shape == (2, 4, 3, 4)
    assert np.allclose(out[:, :3], zt[:3, None, None] / 1000.0)
    assert np.all(np.isnan(out[:, 3]))                         # above the top level -> NaN
