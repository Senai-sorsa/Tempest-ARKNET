"""V3-22: tempest_arknet.certify - pointwise FrozenMap, q-alpha response, iCE tail probability."""
import os

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAVE_BUNDLE = os.path.isdir(os.path.join(ROOT, "models/global/bundle_v3"))


def _profile(n, wind=0.0):
    from tempest.scoring.score import HEIGHTS
    nh = len(HEIGHTS)
    x = np.zeros((n, 179))
    x[:, 2 * nh:3 * nh] = 288.0 - 0.0065 * np.minimum(HEIGHTS, 11000)
    x[:, 4 * nh], x[:, 4 * nh + 1] = 288.0, 101325.0
    x[:, :nh] = wind
    return x


def test_qalpha_physics():
    from tempest_arknet.certify import H_MAXQ, V_MAXQ, qalpha
    q0, _ = qalpha(_profile(1))
    assert q0[0] == 0
    q, h = qalpha(_profile(3, np.array([[10.0], [20.0], [40.0]])))
    assert np.all(np.diff(q) > 0) and np.all((h >= 2000) & (h <= 18000))
    # the density from the hydrostatic integration is close to the standard atmosphere at H_MAXQ (0.31 kg/m3 at 12 km)
    from tempest.scoring.score import HEIGHTS
    k = int(np.argmin(np.abs(HEIGHTS - H_MAXQ)))
    x = _profile(1, 20.0)
    qq = 0.5 * 0.31 * V_MAXQ ** 2 * np.degrees(np.arctan(20.0 / V_MAXQ)) / 1000
    from tempest_arknet import certify
    one, _ = certify.qalpha(x, band=(HEIGHTS[k], HEIGHTS[k]))
    assert abs(one[0] / qq - 1) < 0.06


@pytest.fixture(scope="module")
def fm():
    if not HAVE_BUNDLE:
        pytest.skip("no global bundle")
    cwd = os.getcwd()
    os.chdir(ROOT)
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest_arknet.certify import FrozenMap
    yield FrozenMap(GlobalAtmosphere(threads=4), 28.5, -80.6, "2023-02-10 12:00")
    os.chdir(cwd)


def test_frozen_map_reproduces_reference_block(fm):
    assert fm.monotone == 1.0                       # u, v, T, t2m, sp: calibration is rank-preserving per column
    x = fm(fm.u0)
    ok = ~fm.rh_cols
    assert np.allclose(x[:, ok], fm.ref[:, ok].astype(np.float64), rtol=1e-5, atol=0.05)   # float32 ties in the transfer: <= 0.04 K seen
    with pytest.raises(ValueError):
        fm(np.zeros((2, fm.d + 1)))


def test_frozen_map_n_ref_pools_blocks(fm):
    """V3-23b opt-in: n_ref > 1 pools reference blocks; the default (1) keeps the single-block transfer bit for bit."""
    from tempest_arknet.certify import FrozenMap
    one = FrozenMap(fm.atm, 28.5, -80.6, "2023-02-10 12:00", n_ref=1)
    assert np.array_equal(one.xs, fm.xs) and np.array_equal(one.ys, fm.ys)
    five = FrozenMap(fm.atm, 28.5, -80.6, "2023-02-10 12:00", n_ref=3)
    assert five.xs.shape == (3 * fm.xs.shape[0], fm.xs.shape[1]) and np.all(np.diff(five.xs, axis=0) >= 0)
    u = np.random.default_rng(7).standard_normal((400, fm.d))
    a, b = fm(u), five(u)
    ok = ~fm.rh_cols
    assert np.isfinite(b).all() and np.corrcoef(a[:, ok].ravel(), b[:, ok].ravel())[0, 1] > 0.99


def test_frozen_map_matches_sample_bulk(fm):
    from scipy.stats import chi2, norm
    from tempest_arknet.certify import qalpha
    u = np.random.default_rng(5).standard_normal((995, fm.d))
    e, c = fm._noise(u, chi2, norm)
    xs, _ = fm.atm.sample(28.5, -80.6, "2023-02-10 12:00", 995, 0, noise=(e, c))
    qs, qm = qalpha(xs.astype(np.float64))[0], qalpha(fm(u))[0]
    assert np.corrcoef(qs, qm)[0, 1] > 0.95
    assert abs(np.median(qm) / np.median(qs) - 1) < 0.05


def test_subspace_is_gaussian_tail():
    from scipy.stats import norm
    from tempest_arknet.certify import subspace_is
    rng = np.random.default_rng(0)
    w = rng.standard_normal(20)
    w /= np.linalg.norm(w)
    fn = lambda u: np.column_stack([u @ w, -(u @ w)])        # two "heads", tails on opposite sides  # noqa: E731
    pfs = [subspace_is(fn, 20, 3.0, n_pilot=1000, n=3000, seed=s)[0] for s in range(5)]
    assert abs(np.mean(pfs) / norm.sf(3.0) - 1) < 0.15
    pf, info = subspace_is(fn, 20, 3.0, n_pilot=1000, n=3000, seed=9)
    assert info["samples"] == 4000 and min(info["r2"]) > 0.99


def test_tail_prob_runs(fm):
    from tempest_arknet.certify import qalpha, subspace_is
    fn = lambda u: qalpha(fm.heads(u).reshape(-1, 179))[0].reshape(len(u), -1)  # noqa: E731
    q = fn(np.random.default_rng(2).standard_normal((1000, fm.d)))
    thr = float(np.quantile(q, 0.99))
    pf, info = subspace_is(fn, fm.d, thr, n_pilot=1000, n=2000, seed=0)
    assert 0.002 < pf < 0.05 and info["samples"] == 3000 and len(info["pf_head"]) == q.shape[1]
