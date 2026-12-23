"""V3 s1.208 ground inversions (tempest.output.inversion_stretch): c = 0 is no change, tropics and non-finite rows untouched,
the rise grows by c max(g - g0, 0) with nothing moved from 300 m up, step listed in the post-stack runtime only."""
import os, sys, json
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.output import inversion_stretch as IS

H = np.r_[10, 50, 100, 150, 200, 300, 500, 750, np.arange(1000, 5001, 500)].astype(float)


def _members(n=6, M=10, seed=1):
    rng = np.random.default_rng(seed)
    return 285 - 6e-3 * H + rng.normal(0, 2, (n, M, len(H))), np.array([0., 10., 30., -40., 60., -75.])


def test_zero_is_no_change():
    T, lat = _members()
    assert np.array_equal(IS.apply(T, lat, H, 0., -2.), T)


def test_tropics_nonfinite_and_upper_levels_untouched():
    T, lat = _members(); T[3, 2, 1] = np.nan
    out = IS.apply(T, lat, H, .4, -2.)
    assert np.array_equal(out[:2], T[:2]) and np.array_equal(out[3], T[3], equal_nan=True)
    i3 = int(np.argmin(abs(H - 300)))
    assert np.array_equal(out[..., i3:], T[..., i3:])
    assert not np.array_equal(out[4], T[4])


def test_rise_stretched_as_written():
    T, lat = _members(); c, g0 = .4, -2.; out = IS.apply(T, lat, H, c, g0); i3 = int(np.argmin(abs(H - 300)))
    g, g2 = T[..., i3] - T[..., 0], out[..., i3] - out[..., 0]
    want = g + c * np.maximum(g - g0, 0)
    assert np.allclose(g2[abs(lat) >= 23.5], want[abs(lat) >= 23.5])
    assert np.all(out <= T + 1e-12)   # only cooling


def test_load_reads_coef(tmp_path):
    p = tmp_path / "coef.json"; p.write_text(json.dumps({"c": .3, "g0": -2.5}), encoding="utf8")
    assert IS.load(str(p)) == (.3, -2.5)


def test_step_listed_in_runtime_only():
    src = open(os.path.join(ROOT, "scripts", "global", "v3_post_stack_snap.py"), encoding="utf8").read()
    assert 'elif s == "inv":' in src and "IS.apply(" in src
    ps = open(os.path.join(ROOT, "scripts", "global", "v3_post_stack.py"), encoding="utf8").read()
    assert '"inv"' not in ps
