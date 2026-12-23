"""V3 s1.207 turbulence-true columns (tempest.output.turb_pair): soft_cap.apply(extra=None) bit for bit, pairing keeps whole
columns (a permutation of the case's wind columns, T untouched), own seeded stream, the Ri limit only lowers the lapse limit,
non-finite rows untouched, step listed in the post-stack runtime only."""
import os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.output import soft_cap as SC, turb_pair as TP

H = np.r_[10, 50, 100, 150, 200, 300, 500, 750, np.arange(1000, 18001, 500)].astype(float)


def _bank(n=400, seed=0):
    rng = np.random.default_rng(seed); T = 288 - 6.5e-3 * H + rng.normal(0, 1.2, (n, len(H)))
    u = 5 + 2e-3 * H + rng.normal(0, 3, (n, len(H))); v = rng.normal(0, 3, (n, len(H)))
    return dict(obs=np.stack([u, v, T], 1), lat=rng.uniform(-80, 80, n), year=rng.integers(2005, 2022, n))


def _members(n=5, M=12, seed=1):
    rng = np.random.default_rng(seed); L = len(H)
    T = 288 - 8e-3 * H + rng.normal(0, 1.5, (n, M, L)); u = 5 + 2e-3 * H + rng.normal(0, 3, (n, M, L)); v = rng.normal(0, 3, (n, M, L))
    return np.stack([u, v, T], 2), rng.uniform(-70, 70, n)


def test_soft_cap_extra_none_bit_for_bit():
    X, lat = _members(); B = _bank()
    a = SC.apply(X[:, :, 2], lat, H, B); b = SC.apply(X[:, :, 2], lat, H, B, extra=None)
    assert np.array_equal(a, b)
    big = SC.apply(X[:, :, 2], lat, H, B, extra=np.full((*X.shape[:2], len(H) - 1), 99.))   # a limit never reached = as before
    assert np.array_equal(a, big)


def test_pair_keeps_whole_columns():
    X, lat = _members(); Z = TP.pair(X, lat, H)
    assert np.array_equal(Z[:, :, 2], X[:, :, 2])
    for i in range(len(X)):
        a = sorted(map(bytes, X[i, :, :2].reshape(X.shape[1], -1).copy()))
        b = sorted(map(bytes, Z[i, :, :2].reshape(X.shape[1], -1).copy()))
        assert a == b   # the same wind columns, u and v kept together
    assert not np.array_equal(Z, X)   # the test members were paired anew somewhere


def test_own_seeded_stream_and_deterministic():
    X, lat = _members(); B = _bank()
    np.random.seed(1); a = TP.apply(X, lat, H, B)
    np.random.seed(99); _ = np.random.random(5); b = TP.apply(X, lat, H, B)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, TP.apply(X, lat, H, B, seed=12))


def test_ri_limit_only_lowers():
    X, lat = _members(); B = _bank(); Z = TP.pair(X, lat, H)
    tb = TP.balloon_ri_tables(B, H); Lr = TP.ri_limits(Z, lat, H, tb)
    assert Lr.shape == (*X.shape[:2], len(H) - 1) and np.all(Lr[..., H[:-1] < 1000] == 99.)
    out = TP.apply(X, lat, H, B); g = SC.lapse(out[:, :, 2], H)[..., H[:-1] >= 1000]
    assert g.max() <= 9.8 + 1e-6


def test_nonfinite_rows_untouched():
    X, lat = _members(); X[2, 3, 1, 7] = np.nan
    out = TP.apply(X, lat, H, _bank())
    assert np.array_equal(out[2], X[2], equal_nan=True)
    assert not np.array_equal(out[0], X[0])


def test_step_listed_in_runtime_only():
    src = open(os.path.join(ROOT, "scripts", "global", "v3_post_stack_snap.py"), encoding="utf8").read()
    assert 'elif s == "pair":' in src and "TP.apply(" in src
    ps = open(os.path.join(ROOT, "scripts", "global", "v3_post_stack.py"), encoding="utf8").read()
    assert '"pair"' not in ps   # the default runtime is unchanged
