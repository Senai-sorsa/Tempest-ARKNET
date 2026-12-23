"""V3 s1.135 / dr.01 (opt-in post step, CPU): quantile blend of a stack bench with a base bench above a height,
weight w ramped linearly over [z0, z1] (default 0.5 over 11-14 km, 0 below 11 km). Each member keeps its rank: member
of rank r moves w * W(z) toward the base's rank-r value, per case, variable and height (as seesaw_reorder.py, dr.01).

  python scripts/global/v3_base_blend.py make STACK BASE OUT [--w 0.5 --z0 11000 --z1 14000]   (names in data/kit/rebuild, no .npz)
  python scripts/global/v3_base_blend.py b5 STACK BASE [same flags]   (fit-years check: crps change per band, b5 2019-21, station bootstrap)
  python scripts/global/v3_base_blend.py selftest
"""
import argparse, os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

B = "data/kit/rebuild/"


def blend(x, b, h, w=0.5, z0=11000.0, z1=14000.0):
    """x, b (n, M, L) members, h (L,) heights in m -> blended x; below z0 bit-identical to x."""
    W = w * np.clip((np.asarray(h, float) - z0) / (z1 - z0), 0, 1)
    rank = x.argsort(1).argsort(1)
    bq = np.take_along_axis(np.sort(b, 1), rank, 1)
    out = x + W * (bq - x)
    out[..., W == 0] = x[..., W == 0]
    return out.astype(x.dtype)


def _load(name):
    z = np.load(B + name + ".npz")
    return {k: z[k] for k in z.files}


def make(a):
    import rebuild_exp as RE
    x, b = _load(a.stack), _load(a.base)
    assert list(x["case"]) == list(b["case"]), "case lists differ"
    out = B + a.out + ".npz"
    assert not os.path.exists(out), f"{out} exists (never overwrite; use a new tag)"
    o = {"case": x["case"], **{v: blend(x[v], b[v], RE.H, a.w, a.z0, a.z1) for v in RE.V}}
    np.savez_compressed(out, **o)
    print("wrote", out, "w", a.w, "ramp", a.z0, a.z1)


def b5(a):
    import pandas as pd, rebuild_exp as RE, earthgram_global as EG
    c = pd.read_csv(B + "b5_cases.csv"); k = (c.year <= 2021).to_numpy()
    t = np.load(B + "b5_truth.npz"); assert list(t["case"]) == c.case.astype(str).tolist()
    x, b = _load(a.stack), _load(a.base)
    assert list(x["case"]) == list(b["case"]) == c.case.astype(str).tolist()
    Y = {v: t[v][k].astype(np.float32) for v in RE.V}
    X = {v: x[v][k] for v in RE.V}
    Z = {v: blend(X[v], b[v][k], RE.H, a.w, a.z0, a.z1) for v in RE.V}

    def sc(m):
        o = {}
        for s in range(0, k.sum(), 128):
            for kk, q in RE.scores(m, Y, np.arange(s, min(k.sum(), s + 128))).items():
                o.setdefault(kk, []).append(q)
        return {kk: np.concatenate(q) for kk, q in o.items()}
    s0, s1 = sc(X), sc(Z)
    st = c.station.to_numpy()[k]; rng = np.random.default_rng(3)
    print(f"b5 2019-21 fit-years check: {a.stack} blended with {a.base} (w {a.w}, ramp {a.z0:.0f}-{a.z1:.0f} m), n {k.sum()}")
    for met in s0:
        if not met.startswith("crps"):
            continue
        mu, lo, hi = EG.boot(s1[met] - s0[met], st, rng)
        d = 1 / np.nanmean(s0[met])
        print(f"  {met:20s} {mu * d:+.2%} [{lo * d:+.2%}, {hi * d:+.2%}]")


def selftest():
    rng = np.random.default_rng(0)
    h = np.array([0, 5000, 11000, 12500, 14000, 18000], float)
    x = rng.normal(size=(3, 50, 6)).astype(np.float32); b = rng.normal(2, 1, size=(3, 50, 6)).astype(np.float32)
    z = blend(x, b, h)
    assert np.array_equal(z[..., :3], x[..., :3])                       # at and below 11 km unchanged
    assert np.array_equal(z.argsort(1), x.argsort(1))                   # member order kept
    assert np.allclose(z[..., 5], 0.5 * x[..., 5] + 0.5 * np.take_along_axis(np.sort(b[..., 5], 1), x[..., 5].argsort(1).argsort(1), 1), atol=1e-6)
    assert np.allclose(z[..., 3], x[..., 3] + 0.25 * (np.take_along_axis(np.sort(b[..., 3], 1), x[..., 3].argsort(1).argsort(1), 1) - x[..., 3]), atol=1e-6)
    assert np.array_equal(blend(x, b, h, w=0.0), x)
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest(); sys.exit()
    p = argparse.ArgumentParser(); p.add_argument("cmd", choices=["make", "b5"]); p.add_argument("stack"); p.add_argument("base")
    p.add_argument("out", nargs="?"); p.add_argument("--w", type=float, default=0.5)
    p.add_argument("--z0", type=float, default=11000.0); p.add_argument("--z1", type=float, default=14000.0)
    a = p.parse_args()
    make(a) if a.cmd == "make" else b5(a)
