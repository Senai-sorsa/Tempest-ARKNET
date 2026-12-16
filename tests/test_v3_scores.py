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
