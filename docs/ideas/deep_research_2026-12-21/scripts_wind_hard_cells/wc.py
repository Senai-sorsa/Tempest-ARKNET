"""Shared helpers: benchmark loader (years masked first), fair CRPS, station climatology pools, paired station bootstrap."""
import os, sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import earthgram_global as EG
S = os.environ["WHC_SCRATCH"] + "/"; B = "data/kit/rebuild/"
H = EG.heights(); J = np.flatnonzero((H >= 1000) & (H < 12000)); h = H[J];
BD = {"1-5": np.array([EG.BANDS[1][1] <= a < EG.BANDS[1][2] for a in h]), "5-12": np.array([EG.BANDS[2][1] <= a < EG.BANDS[2][2] for a in h])}
STACK = ["lr4nf4k_msw3%s_lqm70s50_sshigh_uv" % q for q in "abc"]


def cases(tag):
    c = pd.read_csv(B + tag + "_cases.csv"); k = c.year.isin([2022, 2023] if tag == "dev" else [2019, 2020, 2021]).to_numpy(); return c, k


def bench(tag, name, k):
    """(n, M, 2, 23) for members or (n, 2, 23) for truth, masked rows only."""
    with np.load(B + name + ".npz") as z:
        c = pd.read_csv(B + tag + "_cases.csv"); assert list(z["case"]) == c.case.astype(str).tolist(), name
        return np.stack([z[v][k][..., J].astype(np.float32) for v in "uv"], -2)


def bname(tag, n): return n if tag == "dev" else "b5_" + n


def fair(e, y):
    """e (n, M, ...) y (n, ...) -> fair CRPS, NaN aware."""
    e = np.sort(e, 1); k = np.isfinite(e).sum(1); i = np.arange(1, e.shape[1] + 1).reshape((1, -1) + (1,) * (e.ndim - 2)); kk = np.maximum(k, 2)
    w = np.where(i <= k[:, None], 2 * i - k[:, None] - 1, 0)
    o = np.nansum(np.abs(e - y[:, None]), 1) / kk - (w * np.nan_to_num(e)).sum(1) / (kk * (kk - 1.0)); return np.where(np.isfinite(y) & (k >= 10), o, np.nan)


def band(a): return {f"{v} {b}": np.nanmean(a[:, i][:, j], 1) for i, v in enumerate("uv") for b, j in BD.items()}


class Boot:
    def __init__(s, g, n=2000):
        s.u, s.g = np.unique(g, return_inverse=True); s.R = np.random.default_rng(0).integers(0, len(s.u), (n, len(s.u)))

    def rel(s, a, b, shift=0.0):
        """100 (mean a / mean b - 1) + shift, 95 % station-block interval"""
        k = np.isfinite(a) & np.isfinite(b); A, C = (np.bincount(s.g[k], q[k], len(s.u)) for q in (a, b)); z = 100 * (A[s.R].sum(1) / C[s.R].sum(1) - 1) + shift
        return 100 * (A.sum() / C.sum() - 1) + shift, *np.nanpercentile(z, [2.5, 97.5])

    def txt(s, a, b, shift=0.0): return "%+.2f [%+.2f,%+.2f]" % s.rel(a, b, shift)


class Clim:
    """station pools from st44.npz"""
    def __init__(s):
        z = np.load(S + "st44.npz"); s.x, s.t, s.s = z["x"], z["t"], z["s"]; s.names = list(z["names"]); t = pd.DatetimeIndex(s.t)
        s.y, s.d, s.hr = t.year.to_numpy(), t.dayofyear.to_numpy(), t.hour.to_numpy(); s.ix = [np.flatnonzero(s.s == i) for i in range(len(s.names))]

    def pool(s, st, doy, hour, last, win, hr=2, first=1991, excl=None):
        i = s.ix[st]; a = np.abs(s.d[i] - doy); a = np.minimum(a, 365.25 - a); q = (a <= win) & (s.y[i] <= last) & (s.y[i] >= first)
        if hr is not None:
            b = np.abs(s.hr[i] - hour); b = np.minimum(b, 24 - b); q2 = q & (b <= hr); q = q2 if q2.sum() >= 60 else q
        return i[q]


def harm(d, hr, n=3):
    w = 2 * np.pi * d / 365.25; g = 2 * np.pi * hr / 24
    F = [np.ones(len(d))] + [f(k * w) for k in range(1, n + 1) for f in (np.cos, np.sin)]; D = [np.cos(g), np.sin(g)]
    return np.stack(F + D + [a * b for a in D for b in F[1:3]], 1)


def hmean(x, A, lam=5.0):
    """ridge harmonic mean per column with NaN: x (n, p), A (n, q) -> coef (q, p)"""
    f = np.isfinite(x); G = np.einsum("ni,nj,np->pij", A, A, f, optimize=True); b = np.einsum("ni,np->pi", A, np.where(f, x, 0), optimize=True)
    return np.linalg.solve(G + lam * np.diag([0.] + [1.] * (A.shape[1] - 1)) + 1e-6 * np.eye(A.shape[1]), b[..., None])[..., 0].T
