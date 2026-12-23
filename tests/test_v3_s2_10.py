"""V3 s2.10: opt-in moist / WGS84 / converged hydrostatic re-integration (thermo.column, certify.qalpha, rocketry)."""
import numpy as np
import pytest

from tempest.profiles import thermo

Z = np.array([10.0, 50, 100, 200, 500, 1000, 2000, 3000, 5000, 8000, 12000, 18000])


def _col(t0=305.0, rh=90.0):
    return t0 - 0.0065 * np.minimum(Z, 11000), np.full(len(Z), rh)


def test_column_converges_moist_and_dry_unchanged():
    T, rh = _col()
    base = thermo.column(Z, T, rh, 1e5)
    conv = thermo.column(Z, T, rh, 1e5, tol=1e-6)
    assert thermo.column.passes <= 8                               # 305 K, 90 % RH: converged in 8 passes or fewer
    assert np.allclose(conv["p"], base["p"], rtol=1e-4) and not np.array_equal(conv["p"], base["p"])
    again = thermo.column(Z, T, rh, 1e5, tol=1e-6, max_pass=50)
    assert np.abs(again["p"] - conv["p"]).max() < 1e-5
    Td, rd = _col(rh=0.0)                                           # dry: Tv = T, the default result exactly
    assert np.allclose(thermo.column(Z, Td, rd, 1e5, tol=1e-6)["p"], thermo.column(Z, Td, rd, 1e5)["p"], rtol=0, atol=1e-9)
    with pytest.raises(RuntimeError):
        thermo.column(Z, T, rh, 1e5, tol=1e-30, max_pass=2)


def test_column_wgs84_gravity():
    T, rh = _col()
    a, b = thermo.column(Z, T, rh, 1e5)["p"], thermo.column(Z, T, rh, 1e5, lat=45.0)["p"]
    assert np.all(np.abs(b / a - 1) < 5e-3) and not np.allclose(a, b, rtol=1e-6)
    eq, pole = (thermo.column(Z, T, rh, 1e5, lat=x)["p"][-1] for x in (0.0, 90.0))
    assert pole < eq                                                # stronger gravity at the pole -> faster pressure fall


def test_qalpha_moist_opt_in():
    from tempest.scoring.score import HEIGHTS
    from tempest_arknet.certify import qalpha
    nh = len(HEIGHTS)
    x = np.zeros((2, 179))
    x[:, 2 * nh:3 * nh] = 300.0 - 0.0065 * np.minimum(HEIGHTS, 11000)
    x[:, 4 * nh], x[:, 4 * nh + 1] = 300.0, 101325.0
    x[:, :nh] = 30.0
    x[1, 3 * nh:4 * nh], x[1, 4 * nh + 2] = 90.0, 90.0             # row 1 humid, row 0 dry
    dry, wet = qalpha(x)[0], qalpha(x, moist=True)[0]
    assert dry[0] == dry[1]                                         # default ignores RH
    assert abs(wet[0] / dry[0] - 1) < 5e-3                          # dry row: only g(z) differs
    assert wet[1] > wet[0] and wet[1] / wet[0] < 1.01               # humid lower air: slower p fall, so denser at Max-Q height (q ~ 0 there)


def test_reintegrate_p_converged():
    from tempest_arknet.rocketry import _reintegrate_p
    T, rh = _col()
    c = thermo.column(Z, T, rh, 1e5)
    p, rho = c["p"][None], c["rho"][None]
    p0, r0 = _reintegrate_p(Z, p, rho, T[None], rh[None], T[None], rh[None], tol=1e-6)
    assert np.allclose(p0, p, rtol=0, atol=1e-6)                    # nothing changed -> p kept
    t2, h2 = T[None] + 3.0, np.clip(rh[None] + 5.0, 0, 100)
    one, _ = _reintegrate_p(Z, p, rho, T[None], rh[None], t2, h2)
    conv, _ = _reintegrate_p(Z, p, rho, T[None], rh[None], t2, h2, tol=1e-6)
    assert np.allclose(one, conv, rtol=1e-4) and np.isfinite(conv).all()
    w, _ = _reintegrate_p(Z, p, rho, T[None], rh[None], t2, h2, tol=1e-6, lat=60.0)
    assert np.allclose(w, conv, rtol=5e-3)
