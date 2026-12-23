"""V3 s1.93a/b (2026-12-19, Gemini 48h plan 2.8): seed ensembles without the over-dispersion of plain pooling (0tp / 0uc FAIL).
  recal A B C [..] OUT [--global]   pool the K seed benches (all members), shrink every member around the pooled mean by gamma
        (per variable x band 0-1 / 1-5 / 5-12 / 12-18 km, or one per variable with --global), gamma fitted on the b5 set (2019-21)
        by grid search on fair CRPS; then 100 members are drawn (near-equal per seed, fixed rng). Writes OUT and b5_OUT.
  meanswap A B C [..] OUT           members = K-seed ensemble mean + seed A's deviations from its own mean (no fitted numbers).
        Writes OUT and b5_OUT (so v3_lapse_map.py can run on OUT).
  --test                            self-check only.
Never overwrites (new names only). Usage (repo root): python scripts/global/v3_pool_recal.py recal gxs_lr4nf_s100 gxs_lr4nf_s200 gxs_lr4nf_s300 lr4nf_prc3"""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

KIT = os.path.join(ROOT, "data", "kit", "rebuild")
VARS = ("u", "v", "T")
BANDS = ((0.0, 1000.0), (1000.0, 5000.0), (5000.0, 12000.0), (12000.0, 18000.0))
GRID = np.round(np.arange(0.50, 1.101, 0.025), 3)


def load(n):
    z = np.load(os.path.join(KIT, n + ".npz")); return {k: z[k] for k in z.files}


def band_of(H):
    """height (L,) -> band index 0..3, upper edges inclusive (1000 / 5000 / 12000 m go to the lower band; the score, EG.BANDS, puts them in the upper one: kept for reproducibility of the parked recal runs)."""
    b = np.zeros(len(H), int)
    for j, (lo, hi) in enumerate(BANDS[1:], 1):
        b[H > lo] = j
    return b


def fair_crps(x, y):
    """members (..., M), obs (...) -> fair CRPS (...) via sorted members; NaN obs -> NaN."""
    M = x.shape[-1]; xs = np.sort(x, -1)
    e1 = np.mean(np.abs(xs - y[..., None]), -1)
    i = np.arange(1, M + 1)
    e2 = 2 * np.sum((2 * i - M - 1) * xs, -1) / (M * (M - 1))   # E|X - X'| over distinct pairs
    return e1 - 0.5 * e2


def shrink(x, mu, g):
    return mu + g * (x - mu)


def draw_idx(K, n_tot, n_out, rng):
    """K blocks of n_tot // K members each -> indices (into the concatenation) of n_out members, near-equal per block."""
    per = n_tot // K; k = [n_out // K + (j < n_out % K) for j in range(K)]
    return np.concatenate([j * per + np.sort(rng.choice(per, kj, replace=False)) for j, kj in enumerate(k)])


def fit_gamma(xb, yb, bnd, glob):
    """b5 pooled members (n, M, L), truth (n, L), band (L,) -> gamma (L,) for one variable."""
    mu = xb.mean(1, keepdims=True)
    groups = [np.arange(len(bnd))] if glob else [l for l in (np.flatnonzero(bnd == j) for j in range(len(BANDS))) if len(l)]
    g = np.ones(len(bnd)); rep = []
    for l in groups:
        xl, yl, ml = xb[..., l], yb[:, l], mu[..., l]
        sc = [np.nanmean(fair_crps(np.moveaxis(shrink(xl, ml, a), 1, -1), yl)) for a in GRID]
        a = GRID[int(np.nanargmin(sc))]; g[l] = a
        rep.append((a, sc[int(np.flatnonzero(GRID == 1.0)[0])], min(sc)))
    return g, rep


def recal(names, out, glob):
    import earthgram_global as EG, pandas as pd, rebuild_bench as RB
    fo, fb = os.path.join(KIT, out + ".npz"), os.path.join(KIT, "b5_" + out + ".npz")
    assert not os.path.exists(fo) and not os.path.exists(fb), f"{out} exists (new name needed)"
    assert pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv")).year.max() <= 2021
    H = EG.heights(); bnd = band_of(H)
    S = [load(n) for n in names]; B = [load("b5_" + n) for n in names]; yb = load("b5_truth")
    assert all(list(s["case"]) == list(S[0]["case"]) for s in S) and all(list(b["case"]) == list(yb["case"]) for b in B)
    M = S[0]["u"].shape[1]; K = len(names)
    ix = draw_idx(K, K * M, M, np.random.default_rng(0))
    res, resb = {}, {}
    for v in VARS:
        xb = np.concatenate([b[v].astype(float) for b in B], 1)
        g, rep = fit_gamma(xb, yb[v].astype(float), bnd, glob)
        print(f"{v}: gamma " + " ".join(f"{a:.3f} (b5 crps {c1:.4f} -> {c2:.4f})" for a, c1, c2 in rep))
        x = np.concatenate([s[v].astype(float) for s in S], 1)
        res[v] = shrink(x, x.mean(1, keepdims=True), g)[:, ix].astype(S[0][v].dtype)
        resb[v] = shrink(xb, xb.mean(1, keepdims=True), g)[:, ix].astype(B[0][v].dtype)
    np.savez_compressed(fo, case=S[0]["case"], **res); np.savez_compressed(fb, case=B[0]["case"], **resb)
    print(f"wrote {fo} and b5_{out}: {K} seeds pooled, gamma {'global' if glob else 'per band'}, {M} members")


def meanswap(names, out):
    fo, fb = os.path.join(KIT, out + ".npz"), os.path.join(KIT, "b5_" + out + ".npz")
    assert not os.path.exists(fo) and not os.path.exists(fb), f"{out} exists (new name needed)"
    for pre, f in (("", fo), ("b5_", fb)):
        S = [load(pre + n) for n in names]
        assert all(list(s["case"]) == list(S[0]["case"]) for s in S)
        r = {}
        for v in VARS:
            mu = np.mean([s[v].astype(float).mean(1) for s in S], 0)
            a = S[0][v].astype(float)
            r[v] = (mu[:, None] + a - a.mean(1, keepdims=True)).astype(S[0][v].dtype)
        np.savez_compressed(f, case=S[0]["case"], **r)
    print(f"wrote {fo} and b5_{out}: {len(names)}-seed mean + {names[0]} deviations")


def test():
    rng = np.random.default_rng(0)
    # fair CRPS: one member -> |x - y| is not defined (M >= 2); two members {0, 2}, y = 0 -> E|X-y| = 1, E|X-X'| = 2 -> 0
    assert np.isclose(fair_crps(np.array([[0.0, 2.0]]), np.array([0.0]))[0], 0.0)
    x = rng.normal(0, 1, (4000, 50)); y = rng.normal(0, 1, 4000)
    assert abs(np.mean(fair_crps(x, y)) - 1 / np.sqrt(np.pi)) < 0.02   # CRPS of N(0,1) forecast for N(0,1) obs = 1/sqrt(pi)
    assert band_of(np.array([10, 1000, 1250, 5000, 5500, 12000, 12500, 18000.])).tolist() == [0, 0, 1, 1, 2, 2, 3, 3]
    ix = draw_idx(3, 300, 100, np.random.default_rng(0))
    assert len(ix) == len(set(ix)) == 100 and [((ix >= 100 * j) & (ix < 100 * (j + 1))).sum() for j in range(3)] == [34, 33, 33]
    # over-dispersed pool (spread 1.5x truth error) -> fitted gamma near 1 / 1.5
    n, M, L = 3000, 40, 2
    mu = rng.normal(0, 1, (n, 1, L)); yb = (mu[:, 0] + rng.normal(0, 1, (n, L)))
    xb = mu + 1.5 * rng.normal(0, 1, (n, M, L))
    g, _ = fit_gamma(xb, yb, np.array([0, 3]), glob=False)
    assert np.all(np.abs(g - 1 / 1.5) < 0.08), g
    g2, rep = fit_gamma(xb, yb, np.array([0, 3]), glob=True); assert len(rep) == 1 and g2[0] == g2[1]
    # mean swap keeps seed A's deviations exactly
    a = rng.normal(0, 1, (5, 4)); b = rng.normal(3, 1, (5, 4)); m = (a.mean(1) + b.mean(1)) / 2
    s = m[:, None] + a - a.mean(1, keepdims=True)
    assert np.allclose(s.mean(1), m) and np.allclose(s.std(1), a.std(1))
    print("v3_pool_recal selftest ok")


if __name__ == "__main__":
    test()
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if a and a[0] in ("recal", "meanswap"):
        from tempest import runinfo
        with runinfo.record("post_" + a[0], os.path.join(KIT, a[-1] + ".npz"),
                            inputs=[os.path.join(KIT, n + ".npz") for n in a[1:-1]], seeds=a[1:-1], out_name=a[-1]):
            if a[0] == "recal":
                recal(a[1:-1], a[-1], "--global" in sys.argv)
            else:
                meanswap(a[1:-1], a[-1])
