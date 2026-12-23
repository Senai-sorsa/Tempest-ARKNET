"""V3 s1.191 member snap: maths checks on synthetic data, and the post-stack copy is bit for bit without the step."""
import os, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.output import member_snap as MS  # noqa: E402

H = np.r_[10., 60., 150., 300., 500., np.arange(1000., 18001., 1000.)]


def _bank(n=3000, seed=0):
    r = np.random.default_rng(seed)
    T = 290 - .0065 * H + np.cumsum(r.normal(0, .4, (n, len(H))), 1)
    obs = np.stack([r.normal(size=(n, len(H))), r.normal(size=(n, len(H))), T], 1).astype(np.float32)
    return {"obs": obs, "lat": r.uniform(-60, 60, n), "lon": r.uniform(0, 360, n), "year": r.integers(1995, 2022, n),
            "doy": r.integers(1, 366, n), "lst": r.uniform(0, 24, n)}


def test_candidates_rules():
    B = _bank(); k, flip = MS.candidates(B, 40., 10., 100, 12., need=10)
    far = np.hypot(B["lat"][k] - 40, MS._cyc(B["lon"][k], 10, 360) * np.cos(np.radians(40))) > 1.8
    assert far.all() and (B["year"][k] <= 2021).all() and np.array_equal(flip, B["lat"][k] < 0)
    k2, _ = MS.candidates(B, 40., 10., 100, 12., lim=2000, need=10); assert (B["year"][k2] <= 2000).all()


def test_snap_keeps_mean_and_large_scale_and_uv():
    B = _bank(); r = np.random.default_rng(3); n, M = 3, 20
    T = (290 - .0065 * H + r.normal(0, .5, (n, M, len(H))))
    u, v = r.normal(size=T.shape), r.normal(size=T.shape)
    lat, lon, doy, lst = np.array([40., -30, 10]), np.array([10., 200, 90]), np.array([100, 200, 300]), np.array([12., 0, 6])
    out, done = MS.snap(T, u, v, lat, lon, doy, lst, H, B)
    assert done.all() and out.shape == T.shape and np.isfinite(out).all()
    lap = -1000 * np.diff(out[..., H >= 300], axis=-1) / np.diff(H[H >= 300]); assert lap.max() <= 10.5 + 1e-6   # cap applied last
    # before the cap the member mean is the ensemble mean (fine departures re-centred)
    k, flip = MS.candidates(B, lat[0], lon[0], doy[0], lst[0])
    Z = MS.snap_case(np.stack([u[0], v[0], T[0]], 1), B["obs"][k], flip, H, np.random.default_rng([1, 0]))
    assert np.allclose(Z[:, H > 500].mean(0), T[0][:, H > 500].mean(0), atol=1e-6)
    out2, _ = MS.snap(T, u, v, lat, lon, doy, lst, H, B); assert np.array_equal(out, out2)   # deterministic


def test_snap_skips_nonfinite_and_unchosen_rows():
    B = _bank(); r = np.random.default_rng(4); T = 290 - .0065 * H + r.normal(0, .5, (2, 10, len(H))); u = v = np.zeros_like(T)
    T[1, 0, 5] = np.nan
    out, done = MS.snap(T, u, v, np.array([40., 40]), np.array([10., 10]), np.array([100, 100]), np.array([12., 12]), H, B)
    assert done.tolist() == [True, False] and np.array_equal(out[1], T[1], equal_nan=True)
    out, done = MS.snap(T, u, v, np.array([40., 40]), np.array([10., 10]), np.array([100, 100]), np.array([12., 12]), H, B, rows=[])
    assert not done.any() and np.array_equal(out, T, equal_nan=True)


def test_cap_copy_matches_post_stack():
    import v3_post_stack as PS
    r = np.random.default_rng(5); h = np.arange(0, 18001, 500, dtype=float)
    T = 290 - .0065 * h + r.normal(0, .8, (4, 30, len(h))); T[0, 0, 3] -= 8
    assert np.array_equal(MS.cap_T(T, h), PS.cap_T(T, h))


@pytest.mark.skipif(not os.path.exists("data/kit/rebuild/lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap.npz"), reason="DEV bench not on disk")
def test_post_stack_copy_bit_for_bit_without_snap(tmp_path, monkeypatch):
    import v3_post_stack as PS, v3_post_stack_snap as PSS
    monkeypatch.chdir(ROOT); tag = f"_pytest_s1191_{os.getpid()}"; out = PS.B + tag + ".npz"
    try:
        PSS.make("a", ["cap"], "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap", tag)
        with np.load(PS.B + "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap.npz") as a, np.load(out) as b:
            z0, z1 = {k: a[k] for k in ("u", "v", "T")}, {k: b[k] for k in ("u", "v", "T")}
        h = PS._H(); assert np.array_equal(z1["u"], z0["u"]) and np.array_equal(z1["v"], z0["v"])
        assert np.array_equal(z1["T"], PS.cap_T(z0["T"].astype(float), h).astype(np.float32))
    finally:
        if os.path.exists(out):
            os.replace(out, str(tmp_path / "moved.npz"))
