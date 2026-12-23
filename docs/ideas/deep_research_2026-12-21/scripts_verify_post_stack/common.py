"""Shared loader and post steps, re-written from scripts_main/seesaw_reorder.py with the fit choices as arguments (self-check against it in stability.py)."""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE, earthgram_global as EG
from scipy.optimize import isotonic_regression
B = "data/kit/rebuild/"; H = np.asarray(RE.H, float)
def load(cases, truth, bench, last):
    c = pd.read_csv(B + cases); k = (c.year <= last).to_numpy(); t, m = np.load(B + truth), np.load(B + bench)
    assert list(t["case"]) == c.case.astype(str).tolist() == list(m["case"])
    return c[k].reset_index(drop=True), {v: t[v][k].astype(float) for v in RE.V}, {v: m[v][k].astype(float) for v in RE.V}
G = np.stack([j / j.sum() for j in RE.BAND.values()], 1).astype(float)
std = lambda x: (x - x.mean(1, keepdims=True)) / x.std(1, ddof=1, keepdims=True)
root = lambda S, p: (lambda v, Q: (Q * np.clip(v, 1e-8, None) ** p) @ Q.T)(*np.linalg.eigh(S))
W = np.clip((H - 11000) / 3000, 0, 1)
def fit(ef, rf, w):
    """ef (n, M, L) std members, rf (n, L) std residuals, w (n,) case weights -> (L, L) map d = e @ map. w 0/1 gives the original's fit."""
    k = w > 0; ef, rf, w = ef[k], rf[k], w[k]; n, M = ef.shape[:2]
    g = (ef @ G).reshape(-1, 4); wm = np.repeat(w, M); S0 = np.cov(g.T, aweights=wm); s = np.sqrt(np.diag(S0))
    ok = np.isfinite(rf).all(1); C = np.cov((rf[ok] @ G).T, aweights=w[ok]); d = np.sqrt(np.diag(C)); S1 = C / d / d[:, None] * s * s[:, None]
    h, hi = root(S0, .5), root(S0, -.5); A = hi @ root(h @ S1 @ h, .5) @ hi
    return G @ (A - np.eye(4)) @ np.linalg.solve(S0, (g * wm[:, None]).T @ ef.reshape(-1, len(H)) / wm.sum())
def apply(x, d): return np.take_along_axis(np.sort(x, 1), (std(x) + d).argsort(1).argsort(1), 1)
def rk(x): return x.argsort(1).argsort(1)
def blend(x, base, w=.5): return {v: x[v] + w * W * (np.take_along_axis(base[v], rk(x[v]), 1) - x[v]) for v in RE.V}
k0 = H >= 1000; zk = H[k0]; wk = np.gradient(zk)
def adjust(t):
    s = t[..., k0] + .0098 * zk; out = t.copy()
    for i, m in zip(*np.where((np.diff(s, axis=-1) < 0).any(-1))): s[i, m] = isotonic_regression(s[i, m], weights=wk).x
    out[..., k0] = s - .0098 * zk; return out
def lay(t, z0, z1): j = (H >= z0) & (H <= z1); return np.exp(-9.80665 / 287.05 * np.trapezoid(1 / t[..., j], H[j], axis=-1))
def cr(t, o): m = t.shape[1]; return np.where(np.isfinite(o), np.abs(t - o[:, None]).mean(1) - (np.sort(t, 1) * (2 * np.arange(1, m + 1) - m - 1)).sum(1) / m ** 2, np.nan)
def boots(st):
    us, gi = np.unique(st, return_inverse=True); R = np.random.default_rng(0).integers(0, len(us), (2000, len(us)))
    def ch(a, b):
        m = np.isfinite(a) & np.isfinite(b)
        if not m.any(): return "n/a"
        A, C = (np.bincount(gi[m], q[m], len(us)) for q in (a, b)); z = 100 * (A[R].sum(1) / C[R].sum(1) - 1); return "%+.2f [%+.2f,%+.2f]" % (100 * (A.sum() / C.sum() - 1), *np.nanpercentile(z, [2.5, 97.5]))
    return ch
