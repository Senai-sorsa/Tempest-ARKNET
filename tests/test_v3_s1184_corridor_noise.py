"""V3 s1.184: opt-in corridor noise above 18 km (tempest.output.corridor_noise, corridor.STRAT_NOISE)."""
import os

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KERN = os.path.join(ROOT, "docs/ideas/upper_levels_2026-12-22/scripts_along_track/kernels4.npz")
HAVE_BUNDLE = os.path.isdir(os.path.join(ROOT, "models/global/bundle_v3"))
HAVE_STRAT = os.path.isdir(os.path.join(ROOT, "models/global/strat_v1"))


def test_flag_off_by_default():
    from tempest_arknet import corridor
    assert corridor.STRAT_NOISE is None


@pytest.mark.skipif(not (os.path.exists(KERN) and HAVE_STRAT), reason="kernels4.npz or strat bundle missing")
def test_low_high_rows():
    from tempest.output import corridor_noise as cn
    from tempest.output.strat_ext import StratExt
    k, L = cn.load(KERN), StratExt(os.path.join(ROOT, "models/global/strat_v1")).L
    A, n = 5, 3000
    la, lo = np.linspace(28, 40, A), np.linspace(-80, -60, A)
    hr = np.r_[0, 0, 6, 12, 24.]
    doy = np.full(A, 120.)
    lsd = np.tile(k["mu"][7:], (A, 1))
    e = cn.low(k, L, la, lo, hr, doy, lsd, n, 7)
    assert e.shape == (A, n, 42) and np.array_equal(e[0], np.random.default_rng(7).standard_normal((n, 42)))
    assert np.abs(e.mean(1)).max() < .1 and np.abs(e.std(1) - 1).max() < .08          # every anchor stays N(0, 1)
    r = np.corrcoef(e[0, :, 5], e[1, :, 5])[0, 1]
    assert 0 < r < .99                                                                   # near anchors linked, not equal
    one = cn.low(k, L, la[:1], lo[:1], hr[:1], doy[:1], lsd[:1], 50, 3)
    assert np.array_equal(one[0], np.random.default_rng(3).standard_normal((50, 42)))
    h, C = cn.high([7, 34], (n, 21), la, lo, hr)
    assert np.array_equal(h[0], np.random.default_rng([7, 34]).standard_normal((n, 21)))
    assert np.allclose(np.diag(C), 1) and np.abs(np.corrcoef(h[:, :, 3]) - C).max() < .07


@pytest.mark.skipif(not HAVE_STRAT, reason="strat bundle missing")
def test_strat_sample_e_is_the_seed_draw():
    from tempest.output.strat_ext import StratExt
    ext = StratExt(os.path.join(ROOT, "models/global/strat_v1"))
    rng = np.random.default_rng(0)
    top = {c: np.stack([rng.normal(m, 2, 30) for m in mm], 1) for c, mm in (("u", (5, 6, 7)), ("v", (0, 0, 1)), ("T", (215, 214, 213)))}
    q = np.zeros((30, 2))
    a = ext.sample(35., -100., np.datetime64("2022-06-01T12"), 1000., top, q, seed=5)
    b = ext.sample(35., -100., np.datetime64("2022-06-01T12"), 1000., top, q, seed=5,
                   e=np.random.default_rng(5).standard_normal((30, 42)))
    c = ext.sample(35., -100., np.datetime64("2022-06-01T12"), 1000., top, q, seed=5, e=np.zeros((30, 42)))
    assert all(np.array_equal(a[v], b[v]) for v in a) and not np.array_equal(a["T"], c["T"])


def test_f1a_eps_is_the_seed_draw():
    from tempest.output import upper_f1a as uf
    n, nz = 8, uf.Z[uf.OUT_K].size
    assert np.array_equal(uf.corr_eps(n, 3), uf.corr_eps(n, 3, e=np.random.default_rng([3, 34]).standard_normal((n, nz))))
    assert np.array_equal(uf._eps(None, 35, 3, (n, nz)), np.random.default_rng([3, 35]).standard_normal((n, nz)))
    z = np.zeros((n, nz))
    assert np.array_equal(uf._eps({35: z}, 35, 3, (n, nz)), z)
    assert np.array_equal(uf._eps({35: z}, 36, 3, (n, nz)), np.random.default_rng([3, 36]).standard_normal((n, nz)))
    mt, st = np.full((n, nz), 250.), np.full((n, nz), 3.)
    assert np.array_equal(uf._t_draw(mt, st, n, 3, 40., 5, None), uf._t_draw(mt, st, n, 3, 40., 5, None, {34: np.random.default_rng([3, 34]).standard_normal((n, nz))}))


@pytest.fixture(scope="module")
def runtime():
    if not (HAVE_BUNDLE and HAVE_STRAT and os.path.exists(KERN)):
        pytest.skip("no global bundle / strat bundle / kernels")
    cwd = os.getcwd()
    os.chdir(ROOT)
    from tempest_arknet.api import _global_runtime
    yield _global_runtime("models/global/bundle_v3")
    os.chdir(cwd)


def test_corridor_on_off(runtime, monkeypatch):
    from tempest_arknet import corridor
    from tempest_arknet.corridor import Corridor
    args = (np.linspace(28.5, 31.5, 9), np.linspace(-80.6, -76.0, 9), np.linspace(10., 60000., 9), np.linspace(0., 600., 9),
            "2022-05-01 14:00")
    kw = dict(tz="UTC", n=24, seed=4, anchor_km=250.0, runtime=runtime, step_m=500.0, launch_s=[0.0, 6 * 3600.0])
    off = Corridor(*args, **kw)
    off2 = Corridor(*args, **kw)
    assert np.array_equal(off.wcols, off2.wcols)
    monkeypatch.setattr(corridor, "STRAT_NOISE", KERN)
    on = Corridor(*args, **kw)
    assert any("s1184" in q for q in on.info["quality"]) and not any("s1184" in q for q in off.info["quality"])
    assert np.array_equal(on.wcols[0, 0], off.wcols[0, 0])                    # first anchor, first launch hour: bit-for-bit
    lo = on.Z < on.ground.min() + 18000.0 - 1.0
    assert np.array_equal(on.wcols[:, :, :, :, lo], off.wcols[:, :, :, :, lo])  # model levels untouched
    hi = on.Z > on.ground.max() + 20000.0
    assert not np.allclose(on.wcols[0, 1][:, :, hi], off.wcols[0, 1][:, :, hi])
    assert not np.allclose(on.wcols[1, 0][:, :, hi], off.wcols[1, 0][:, :, hi])
    assert np.isfinite(on.wcols).all()
