"""V3 0s4 (blueprint P0-2 for subgrid.add_t): T' below 10 km -> p re-integrated hydrostatically (default T_HYDROSTATIC)."""
import numpy as np

from tempest_arknet import rocketry as rk, subgrid as sg

RD = rk.RD
TH = rk.thermo


def _vf(t, p, rh):
    return 1.0 + (TH.RV / RD - 1.0) * TH.mixing_q(t, rh, p)


def _cols(n=4, seed=0):
    r = np.random.default_rng(seed); z = np.arange(0.0, 12001.0, 20.0)
    t = np.tile(288.0 - 0.0065 * np.minimum(z, 11000.0), (n, 1)); rh = np.tile(np.where(z < 8000, 60.0, 5.0), (n, 1))
    p = np.empty_like(t); p[:, 0] = 101325.0
    for k in range(1, z.size):                                                     # hydrostatic in Tv (two passes for q(p))
        for it in range(2):
            pk = p[:, k - 1] if it == 0 else p[:, k]
            tv0, tv1 = t[:, k - 1] * _vf(t[:, k - 1], p[:, k - 1], rh[:, k - 1]), t[:, k] * _vf(t[:, k], pk, rh[:, k])
            a = 0.5 * (TH.gravity(z[k - 1]) / tv0 + TH.gravity(z[k]) / tv1) / RD
            p[:, k] = p[:, k - 1] * np.exp(-a * (z[k] - z[k - 1]))
    tv = t * _vf(t, p, rh)
    u = 5.0 + z / 1000.0 + np.cumsum(r.normal(0, 0.3, (n, z.size)), 1) / 10
    v = np.cumsum(r.normal(0, 0.3, (n, z.size)), 1) / 10
    return z, dict(u=u, v=v, temp=t, rh=rh, p=p, rho=p / (RD * tv))


def _res(z, c):
    a = TH.gravity(z)[None, :] * c["rho"] / c["p"]
    return np.abs(np.diff(np.log(c["p"]), axis=1) / np.diff(z)[None, :] + 0.5 * (a[:, 1:] + a[:, :-1])).max() * 8000.0


def test_add_t_hydrostatic_default():
    assert sg.T_HYDROSTATIC is True
    z, c = _cols(); keep = {k: x.copy() for k, x in c.items()}
    new, old = sg.add_t(c, z, 7), sg.add_t(c, z, 7, hydrostatic=False)
    assert all(np.array_equal(c[k], keep[k]) for k in c)                                       # input untouched
    assert np.array_equal(new["temp"], old["temp"]) and np.array_equal(old["p"], c["p"])       # same T'; old keeps p
    assert np.abs(new["temp"] - c["temp"]).max() > 0.05                                        # T' really applied
    r_in, r_new, r_old = _res(z, c), _res(z, new), _res(z, old)
    assert r_new < 1.5 * r_in + 1e-6 and r_old > 2 * r_new, (r_in, r_new, r_old)               # stays hydrostatic
    assert np.array_equal(new["p"][:, 0], c["p"][:, 0])                                        # lowest level p kept
    np.testing.assert_allclose(new["p"], c["p"], rtol=2e-3)                                    # small correction
    assert np.array_equal(sg.add_t({k: c[k] for k in ("u", "v", "temp", "rho")}, z, 7)["rho"],  # no p -> old shortcut
                          old["rho"])
