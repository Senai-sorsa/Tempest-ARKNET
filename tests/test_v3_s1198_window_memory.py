"""V3 s1.198: opt-in memory per height pattern for launch windows (tempest.output.window_memory, corridor.WINDOW_MEMORY)."""
import os

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEM = os.path.join(ROOT, "data/kit/v3/s1198")
HAVE_MEM = all(os.path.exists(os.path.join(MEM, f)) for f in ("m1_memory.npz", "m3_law.npz", "m5_matrix.npz"))
HAVE_BUNDLE = os.path.isdir(os.path.join(ROOT, "models/global/bundle_v3"))


def test_flag_off_by_default():
    from tempest_arknet import corridor
    assert corridor.WINDOW_MEMORY is None


def _cols(n, seed):
    g = np.random.default_rng(seed)
    base = np.linspace(0, 1, 44)
    return np.stack([5 + 3 * g.standard_normal((n, 44)) + 10 * base, 2 * g.standard_normal((n, 44)), 280 - 60 * base + g.standard_normal((n, 44))], 1)


@pytest.mark.skipif(not HAVE_MEM, reason="s1198 memory files missing")
@pytest.mark.parametrize("lag,how", [(3.0, "law"), (9.0, "law"), (12.0, "matrix"), (24.0, "matrix"), (13.0, "law"), (60.0, "law")])
def test_order_keeps_each_height_set(lag, how):
    from tempest.output import window_memory as wm
    M = wm.load(MEM)
    z0, z1, fr = _cols(50, 0), _cols(50, 1), _cols(50, 2)
    idx, h = wm.order(z0, z1, fr, 40.0, lag, M)
    assert h == how
    assert idx.shape == z1.shape
    assert all(np.array_equal(np.sort(idx[:, v, k]), np.arange(50)) for v in range(3) for k in range(44))   # a permutation per height
    new = np.take_along_axis(z1, idx, 0)
    assert np.array_equal(np.sort(new, 0), np.sort(z1, 0))


@pytest.mark.skipif(not HAVE_MEM, reason="s1198 memory files missing")
def test_zero_lag_follows_previous_order_and_belts():
    from tempest.output import window_memory as wm
    M = wm.load(MEM)
    z0, z1 = _cols(40, 3), _cols(40, 4)
    idx, _ = wm.order(z0, z1, _cols(40, 5), 10.0, 0.0, M)
    new = np.take_along_axis(z1, idx, 0)
    r0 = z0.argsort(0).argsort(0)
    agree = (new.argsort(0).argsort(0) == r0).mean()
    assert agree > 0.3                                       # memory 1 at lag 0: the previous hour's order, up to the patterns kept
    assert [wm.belt(M, x) for x in (0.0, -22.9, 23.0, 49.9, -50.0, 90.0)] == [0, 0, 1, 1, 2, 2]


@pytest.mark.skipif(not HAVE_MEM, reason="s1198 memory files missing")
def test_redeal_moves_rh_with_t_and_keeps_sets():
    from tempest.output import window_memory as wm
    g = np.random.default_rng(7)
    n = 20
    atm = dict(u=g.standard_normal((n, 44)), v=g.standard_normal((n, 44)), T=250 + g.standard_normal((n, 44)), RH=g.uniform(0, 100, (n, 44)),
               t2m=g.normal(290, 3, n), sp=g.normal(1e5, 500, n), rh2m=g.uniform(0, 100, n), p=None)
    idx = np.stack([np.stack([g.permutation(n) for _ in range(44)], 1) for _ in range(3)], 1)
    new = wm.redeal(atm, idx)
    for k in ("u", "v", "T", "RH"):
        assert np.array_equal(np.sort(new[k], 0), np.sort(atm[k], 0))
    assert np.array_equal(new["RH"], np.take_along_axis(atm["RH"], idx[:, 2], 0))
    assert np.array_equal(new["t2m"], atm["t2m"][idx[:, 2, 0]]) and np.array_equal(new["sp"], atm["sp"][idx[:, 2, 0]])


@pytest.fixture(scope="module")
def runtime():
    if not (HAVE_BUNDLE and HAVE_MEM):
        pytest.skip("no global bundle / s1198 memory files")
    cwd = os.getcwd()
    os.chdir(ROOT)
    from tempest_arknet.api import _global_runtime
    yield _global_runtime("models/global/bundle_v3")
    os.chdir(cwd)


def test_corridor_on_off(runtime, monkeypatch):
    from tempest_arknet import corridor
    from tempest_arknet.corridor import Corridor
    H = np.array([10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000] + list(range(2500, 18001, 500)), float)
    args = (np.full(44, 40.0), np.full(44, -105.0), 1600.0 + H, np.zeros(44), "2023-03-04 12:00")
    kw = dict(tz="UTC", n=24, seed=2, runtime=runtime, launch_s=[0.0, 12 * 3600.0, 15 * 3600.0])
    off, off2 = Corridor(*args, **kw), Corridor(*args, **kw)
    assert np.array_equal(off.wcols, off2.wcols)
    assert not hasattr(off, "window_memory") and not any("window-memory" in q for q in off.info["quality"])
    monkeypatch.setattr(corridor, "WINDOW_MEMORY", MEM)
    on = Corridor(*args, **kw)
    assert np.array_equal(on.wcols[0], off.wcols[0])                          # first launch hour: the tool's own
    assert not np.allclose(on.wcols[1], off.wcols[1])
    assert np.isfinite(on.wcols).all()
    assert [r["how"] for r in on.window_memory] == ["matrix", "law"]
    assert all(r["set_gap"] == 0.0 for r in on.window_memory)
    assert any(q.startswith("window-memory-s1198-per-pattern") for q in on.info["quality"])
    w = on.sample_window()
    assert w["u"].shape == (3, 24, 44)
    monkeypatch.setattr(corridor, "WINDOW_MEMORY", os.path.join(ROOT, "no_such_folder_s1198"))
    miss = Corridor(*args, **kw)
    assert np.array_equal(miss.wcols, off.wcols) and "window-memory-unavailable-one-clock" in miss.info["quality"]
    monkeypatch.setattr(corridor, "WINDOW_MEMORY", MEM)
    one = Corridor(*args[:4], args[4], **dict(kw, launch_s=[0.0]))            # one launch hour: nothing to re-deal
    monkeypatch.setattr(corridor, "WINDOW_MEMORY", None)
    one_off = Corridor(*args[:4], args[4], **dict(kw, launch_s=[0.0]))
    assert np.array_equal(one.wcols, one_off.wcols)
