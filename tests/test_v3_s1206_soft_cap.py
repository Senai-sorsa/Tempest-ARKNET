"""V3 s1.206 soft lapse limit (tempest.output.soft_cap): calm members unchanged, own seeded stream, marginals kept by the hand-back,
no layer above 1 km steeper than 9.8 K/km after the last fit, non-finite rows untouched, step listed in the post-stack runtime."""
import os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.output import soft_cap as SC

H = np.r_[0, 10, 50, 100, 200, 300, 500, 750, np.arange(1000, 18001, 500), 20000, 25000].astype(float)


def _bank(n=400, seed=0):
    rng = np.random.default_rng(seed); T = 288 - 6.5e-3 * H + rng.normal(0, 1.2, (n, len(H)))
    return dict(obs=np.stack([np.zeros_like(T), np.zeros_like(T), T], 1), lat=rng.uniform(-80, 80, n), year=rng.integers(2005, 2022, n))


def _members(n=6, M=20, seed=1):
    rng = np.random.default_rng(seed)
    return 288 - 8e-3 * H + rng.normal(0, 1.5, (n, M, len(H))), rng.uniform(-70, 70, n)


def test_calm_members_unchanged():
    T = np.broadcast_to(250. + np.zeros(len(H)), (3, 10, len(H))).copy() + np.arange(10)[None, :, None] * .1
    out = SC.apply(T, np.array([0., 30., 60.]), H, _bank())
    assert np.array_equal(out, T)


def test_own_seeded_stream_and_deterministic():
    T, lat = _members(); B = _bank()
    np.random.seed(1); a = SC.apply(T, lat, H, B)
    np.random.seed(99); _ = np.random.random(5); b = SC.apply(T, lat, H, B)
    assert np.array_equal(a, b)
    c = SC.apply(T, lat, H, B, seed=12)
    assert not np.array_equal(a, c)


def test_hand_back_keeps_marginals_and_final_fit_limits():
    T, lat = _members(); B = _bank()
    kb = SC.apply(T, lat, H, B, keep=3, final=False)
    assert np.allclose(np.sort(kb, 1), np.sort(T, 1))
    out = SC.apply(T, lat, H, B)
    g = SC.lapse(out, H)[..., H[:-1] >= 1000]
    assert g.max() <= 9.8 + 1e-6
    assert SC.lapse(T, H)[..., H[:-1] >= 1000].max() > 9.8   # the test members did have steep layers


def test_nonfinite_rows_untouched():
    T, lat = _members(); T[2, 3, 7] = np.nan
    out = SC.apply(T, lat, H, _bank())
    assert np.array_equal(out[2], T[2], equal_nan=True)
    assert not np.array_equal(out[0], T[0])


def test_step_listed_in_runtime():
    src = open(os.path.join(ROOT, "scripts", "global", "v3_post_stack_snap.py"), encoding="utf8").read()
    assert 'elif s == "lim":' in src and "SC.apply(" in src
    ps = open(os.path.join(ROOT, "scripts", "global", "v3_post_stack.py"), encoding="utf8").read()
    assert '"lim"' not in ps   # the default runtime is unchanged
