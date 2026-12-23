"""V3 s1.199: opt-in joint draw per height pattern along corridors and launch windows (tempest.output.corridor_pattern,
corridor.CORRIDOR_PATTERN)."""
import os

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAW = os.path.join(ROOT, "data/kit/v3/s1199")
HAVE_LAW = all(os.path.exists(os.path.join(LAW, f)) for f in ("n1_law.npz", "m3_law.npz"))
HAVE_BUNDLE = os.path.isdir(os.path.join(ROOT, "models/global/bundle_v3"))
MEM = os.path.join(ROOT, "data/kit/v3/s1198")
HAVE_MEM = all(os.path.exists(os.path.join(MEM, f)) for f in ("m1_memory.npz", "m3_law.npz", "m5_matrix.npz"))


def test_flag_off_by_default():
    from tempest_arknet import corridor
    assert corridor.CORRIDOR_PATTERN is None


def _cols(A, n, seed):
    g = np.random.default_rng(seed)
    base = np.linspace(0, 1, 44)
    return np.stack([5 + 3 * g.standard_normal((A, n, 44)) + 10 * base, 2 * g.standard_normal((A, n, 44)),
                     280 - 60 * base + g.standard_normal((A, n, 44))], 2)


@pytest.mark.skipif(not HAVE_LAW, reason="s1199 law files missing")
def test_load_and_belts():
    from tempest.output import corridor_pattern as cp
    M = cp.load(LAW)
    assert M["E"].shape[1:] == (3, 44, 44) and M["L"].shape[1:] == (3, 44) and M["tau"].shape == M["L"].shape
    assert [cp.belt(M, x) for x in (0.0, -22.9, 23.0, 49.9, -50.0, 90.0)] == [0, 0, 1, 1, 2, 2]
    R = cp.likeness(np.zeros((2, 2)), np.zeros((2, 2)), 1, M)
    assert R.shape == (3, 44, 2, 2) and np.allclose(R, 1.0)          # same place, same hour: likeness 1


@pytest.mark.skipif(not HAVE_LAW, reason="s1199 law files missing")
def test_joint_order_keeps_each_item_set():
    from tempest.output import corridor_pattern as cp
    M = cp.load(LAW)
    A, n = 4, 30
    X, W = _cols(A, n, 0), _cols(A, n, 1)
    D = np.abs(np.subtract.outer(np.arange(A), np.arange(A))) * 200.0
    idx = cp.joint_order(X, W, D, np.zeros((A, A)), 1, M)
    assert idx.shape == X.shape
    for a in range(A):
        assert all(np.array_equal(np.sort(idx[a, :, v, k]), np.arange(n)) for v in range(3) for k in range(44))
        new = np.take_along_axis(X[a], idx[a], 0)
        assert np.array_equal(np.sort(new, 0), np.sort(X[a], 0))     # each anchor keeps its own values per height


@pytest.mark.skipif(not HAVE_LAW, reason="s1199 law files missing")
def test_halfway_zero_at_the_anchors_and_taper():
    from tempest.output import corridor_pattern as cp
    M = cp.load(LAW)
    Xa, Xb = _cols(1, 40, 2)[0], _cols(1, 40, 3)[0]
    for w1 in (0.0, 1.0):
        assert np.abs(cp.halfway(Xa, Xb, w1, 1, M)).max() < 1e-8   # at an anchor the blend is that anchor
    assert np.abs(cp.halfway(Xa, Xb, 0.5, 1, M)).max() > 0
    z44 = np.linspace(100, 18000, 44)
    corr = np.ones((2, 3, 44))
    out = cp.to_heights(corr, z44, np.array([0.0, 100.0, 9000.0, 18000.0, 19000.0, 20000.0, 30000.0]))
    assert out.shape == (2, 3, 7)
    assert np.allclose(out[..., :4], 1.0) and np.allclose(out[..., 4], 0.5) and np.allclose(out[..., 5:], 0.0)


@pytest.fixture(scope="module")
def runtime():
    if not (HAVE_BUNDLE and HAVE_LAW):
        pytest.skip("no global bundle / s1199 law files")
    cwd = os.getcwd()
    os.chdir(ROOT)
    from tempest_arknet.api import _global_runtime
    yield _global_runtime("models/global/bundle_v3")
    os.chdir(cwd)


def _track(K=4, la=40.0, lo=-100.0, step_km=200.0):
    return np.full(K, la), lo + np.arange(K) * step_km / (111.19 * np.cos(np.radians(la))), np.full(K, 8000.0), np.zeros(K)


def test_corridor_on_off(runtime, monkeypatch):
    from tempest_arknet import corridor
    from tempest_arknet.corridor import Corridor
    lat, lon, alt, t = _track()
    args = (lat, lon, alt, t, "2023-03-04 12:00")
    kw = dict(tz="UTC", n=24, seed=2, runtime=runtime, top_m=20000.0, launch_s=[0.0, 6 * 3600.0])
    off, off2 = Corridor(*args, **kw), Corridor(*args, **kw)
    assert np.array_equal(off.wcols, off2.wcols)
    assert not hasattr(off, "corridor_pattern") and not any("corridor-pattern" in q for q in off.info["quality"])
    s_off = off.sample()
    monkeypatch.setattr(corridor, "CORRIDOR_PATTERN", LAW)
    on = Corridor(*args, **kw)
    assert np.isfinite(on.wcols).all() and not np.allclose(on.wcols, off.wcols)
    assert all(r["set_gap"] == 0.0 for r in on.corridor_pattern)
    assert any(q.startswith("corridor-pattern-s1199") for q in on.info["quality"])
    s_on = on.sample()
    assert all(np.isfinite(v).all() for v in s_on.values()) and set(s_on) == set(s_off)
    monkeypatch.setattr(corridor, "CORRIDOR_PATTERN", os.path.join(ROOT, "no_such_folder_s1199"))
    miss = Corridor(*args, **kw)
    assert np.array_equal(miss.wcols, off.wcols) and "corridor-pattern-unavailable-one-kernel" in miss.info["quality"]
    one_args = tuple(a[:1] for a in (lat, lon, alt, t)) + (args[4],)
    monkeypatch.setattr(corridor, "CORRIDOR_PATTERN", LAW)
    one = Corridor(*one_args, **dict(kw, launch_s=[0.0]))                     # one anchor, one launch hour: nothing joint
    monkeypatch.setattr(corridor, "CORRIDOR_PATTERN", None)
    one_off = Corridor(*one_args, **dict(kw, launch_s=[0.0]))
    assert np.array_equal(one.wcols, one_off.wcols)


@pytest.mark.skipif(not HAVE_MEM, reason="s1198 memory files missing")
def test_supersedes_window_memory(runtime, monkeypatch):
    from tempest_arknet import corridor
    from tempest_arknet.corridor import Corridor
    lat, lon, alt, t = _track(K=3)
    args = (lat, lon, alt, t, "2023-03-04 12:00")
    kw = dict(tz="UTC", n=16, seed=4, runtime=runtime, top_m=20000.0, launch_s=[0.0, 6 * 3600.0])
    monkeypatch.setattr(corridor, "CORRIDOR_PATTERN", LAW)
    only = Corridor(*args, **kw)
    monkeypatch.setattr(corridor, "WINDOW_MEMORY", MEM)
    both = Corridor(*args, **kw)
    assert "window-memory-superseded-by-s1199-corridor-pattern" in both.info["quality"]
    assert np.array_equal(both.wcols, only.wcols)
