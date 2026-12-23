"""V3-08 variogram score (eval toolkit)."""
import numpy as np

from tempest.forecast import modeF_global_eval as ev


def _ar1(D, rho):
    k = np.arange(D)
    return rho ** np.abs(k[:, None] - k[None, :])


def test_v3_08_variogram_proper_prefers_true_dependence():
    rng = np.random.default_rng(0)
    D, n, M = 12, 400, 50
    C = _ar1(D, 0.9)
    L = np.linalg.cholesky(C)
    y = rng.standard_normal((n, D)) @ L.T
    good = rng.standard_normal((n, M, D)) @ L.T                 # true model
    bad = rng.standard_normal((n, M, D))                        # same marginals, no correlation
    vg, vb = ev.variogram_ens(good, y), ev.variogram_ens(bad, y)
    assert vg.shape == (n,) and np.isfinite(vg).all()
    assert vg.mean() < 0.8 * vb.mean()
    # CRPS cannot tell them apart (same marginals): the reason for the score
    cg, cb = ev.crps_ens(good, y).mean(), ev.crps_ens(bad, y).mean()
    assert abs(cg - cb) / cg < 0.03
    # chunking does not change the result; a perfect point forecast at y scores 0
    assert np.allclose(ev.variogram_ens(good, y, chunk=7), vg)
    assert np.allclose(ev.variogram_ens(y[:, None, :].repeat(3, 1), y), 0)


def test_v3_09_vp_kriging_midpoint_variance():
    from tempest.profiles import vp_kriging as vk
    rng = np.random.default_rng(1)
    n, D = 20000, 6
    z = lambda r: (r - r.mean(0)) / r.std(0)                          # exactly unit-variance fields
    A, B = z(rng.standard_normal((n, D))) + 3.0, z(rng.standard_normal((n, D))) - 1.0
    w = vk.kriging_weights([[0, 0], [100, 0]], [50, 0])
    assert np.allclose(w, 0.5)                                         # symmetric midpoint
    lin = w[0] * A + w[1] * B
    vp = vk.vp_blend(np.stack([A, B]), w)
    assert lin.var(0).max() < 0.6                                      # linear shrinks the spread
    assert np.all(np.abs(vp.var(0) - 1.0) < 0.01)                       # VP keeps it
    assert np.allclose(vp.mean(0), 1.0, atol=1e-9)                      # mean = weighted mean of means
    assert np.allclose(vk.kriging_weights([[0, 0], [100, 0], [0, 80]], [0, 0]), [1, 0, 0], atol=1e-9)   # exact at a column
    same = vk.vp_blend(np.stack([A, A]), w)                             # identical columns: unchanged
    assert np.allclose(same, A)


def test_v3_13_ice_vmfn_gaussian_tail():
    from scipy import stats
    from tempest.calibrate import ice_vmfn as iv
    exact = stats.norm.sf(3.0)
    for d, seed in ((2, 0), (10, 1)):
        e = np.ones(d) / np.sqrt(d)
        pf, info = iv.ice_vmfn(lambda u: 3.0 - u @ e, d, n=1000, seed=seed)
        assert info["converged"] and abs(pf / exact - 1) < 0.10, (d, pf, info["levels"])
    errs = [iv.ice_vmfn(lambda u: 3.0 - u[:, 0], 4, n=1000, seed=s)[0] / exact - 1 for s in range(5)]
    assert abs(np.mean(errs)) < 0.10                                    # no bias across seeds


def test_v3_14_engmf_bimodal_and_limits():
    """V3-14: on a two-cluster prior (observed x, hidden h = 2.5 x) a reading near one cluster gives the EnGMF (small beta)
    a hidden posterior near that cluster with a tighter spread than the Gaussian EnKF; an infinite obs error leaves the EnKF
    members unchanged; NaN members stay NaN in the EnKF; output shapes match."""
    import numpy as np
    from tempest.calibrate.engmf import enkf_update, engmf_update
    rng = np.random.default_rng(0)
    M = 400
    s = np.where(np.arange(M) < M // 2, -2.0, 2.0)
    x = s + 0.3 * rng.standard_normal(M)
    h = 2.5 * s + 0.3 * rng.standard_normal(M)
    X = np.stack([x, h], 1)
    y, r = [2.0], [0.3]
    Ek = enkf_update(X, [0], y, r, np.random.default_rng(1))
    Eg, ess = engmf_update(X, [0], y, r, 0.01, np.random.default_rng(1), return_ess=True)
    assert Ek.shape == Eg.shape == X.shape and 1 <= ess <= M
    assert abs(Eg[:, 1].mean() - 5.0) < 0.3 and abs(Ek[:, 1].mean() - 5.0) < 0.6
    assert Eg[:, 1].std() < 0.6 * Ek[:, 1].std()               # the mixture keeps the cluster; the Gaussian smears it
    assert np.allclose(enkf_update(X, [0], y, [1e9], np.random.default_rng(2)), X, atol=1e-6)
    Xn = X.copy(); Xn[3, 1] = np.nan
    assert np.isnan(enkf_update(Xn, [0], y, r, np.random.default_rng(3))[3, 1])


def test_v3_14_hybrid_equals_enkf_aloft():
    """0p1 localised EnGMF: where the blend weight is 0 the members equal enkf_update with the same seed exactly; where it is
    1 they are the EnGMF draw's departures about its mean; shapes kept."""
    import numpy as np
    from tempest.calibrate.engmf import enkf_update, hybrid_update
    rng = np.random.default_rng(4)
    X = rng.standard_normal((50, 6)) @ rng.standard_normal((6, 6))
    a = np.array([1, 1, 0.5, 0, 0, 0.0])
    Hy = hybrid_update(X, [0], [0.3], [0.5], 0.5, np.random.default_rng(9), a)
    Ek = enkf_update(X, [0], [0.3], [0.5], np.random.default_rng(9))
    assert Hy.shape == X.shape and np.array_equal(Hy[:, 3:], Ek[:, 3:])
    assert np.isfinite(Hy).all()
