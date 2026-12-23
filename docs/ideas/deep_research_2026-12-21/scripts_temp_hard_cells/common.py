"""Shared loader: T at 5-12 km (14 levels) or any level set, bench years masked before use; fair CRPS; paired station bootstrap."""
import os, sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import earthgram_global as EG
B = "data/kit/rebuild/"; H = np.asarray(EG.heights(), float); J = np.flatnonzero((H >= 5000) & (H < 12000))
SC = os.environ["THC_CACHE"]   # folder of the h0_cache.py output
def cases(tag):
    c = pd.read_csv(B + tag + "_cases.csv"); k = (c.year <= (2021 if tag == "b5" else 2023)).to_numpy(); return c, k
def load(tag, bench, v="T", lev=J):
    c, k = cases(tag)
    with np.load(B + bench + ".npz") as z:
        assert list(z["case"]) == c.case.astype(str).tolist(); return z[v][k][..., lev].astype(np.float32)
def frame(tag):
    c, k = cases(tag); c = c[k].reset_index(drop=True); t = pd.to_datetime(c.time_utc); c["doy"], c["hour"], c["mon"] = t.dt.dayofyear, t.dt.hour, t.dt.month; return c
def fair(x, y):
    """x (n, M, L) finite members, y (n, L) -> unbiased CRPS (n, L), NaN where y is."""
    m = x.shape[1]; e = np.sort(x.astype(float), 1); w = (2 * np.arange(1, m + 1) - m - 1)[None, :, None]
    return np.abs(e - y[:, None]).mean(1) - (e * w).sum(1) / (m * (m - 1.0))
def raw(x, y):
    m = x.shape[1]; e = np.sort(x.astype(float), 1); w = (2 * np.arange(1, m + 1) - m - 1)[None, :, None]
    return np.abs(e - y[:, None]).mean(1) - (e * w).sum(1) / m ** 2
def ch(a, b, st, nb=2000):
    """100 (sum a / sum b - 1) over per-case values, paired station bootstrap."""
    k = np.isfinite(a) & np.isfinite(b); u, g = np.unique(st[k], return_inverse=True); A, C = (np.bincount(g, q[k], len(u)) for q in (a, b))
    r = np.random.default_rng(0).integers(0, len(u), (nb, len(u))); z = 100 * (A[r].sum(1) / C[r].sum(1) - 1)
    return "%+.2f [%+.2f,%+.2f]" % (100 * (A.sum() / C.sum() - 1), *np.percentile(z, [2.5, 97.5]))
def cm(a, j=slice(None)): return np.nanmean(a[:, j], 1)
def zone(lat): return np.digitize(np.abs(lat), [30, 60])
ZN = ["tropics<30", "mid30-60", "polar>60"]
