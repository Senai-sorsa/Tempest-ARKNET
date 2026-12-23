"""Shared pieces: rows, ridge fits per 15 deg band with season terms, spread by band and season, block bootstrap over calendar months, tables."""
import sys, numpy as np
from scipy.special import erf
W = sys.argv[1]; z = np.load(W + "/rows.npz"); Z = np.arange(18, 77, 2); day, lat, kind = z["day"], z["lat"], z["kind"]; Y = z["Y"]; n = len(day)
D_ = day.astype("M8[D]"); yr = D_.astype("M8[Y]").astype(int) + 1970; mon = D_.astype("M8[M]").astype(int); ph = 2 * np.pi * (D_ - D_.astype("M8[Y]").astype("M8[D]")).astype(int) / 365.25; cs, sn = np.cos(ph).astype("f4")[:, None], np.sin(ph).astype("f4")[:, None]
band = np.clip((lat + 90) // 15, 0, 11).astype(int); bim = (mon % 12) // 2; hr = (z["t"] - z["t"].astype("M8[D]")).astype("m8[s]").astype(int) / 3600; lt = 2 * np.pi * (hr + z["lon"] / 15) / 24
FIT, JUD, DEV = yr <= 2014, (yr >= 2015) & (yr <= 2021), yr >= 2022
sea = lambda f: np.concatenate([f, f * cs, f * sn], 1).astype("f4")
C0 = np.concatenate([sea(np.stack([np.ones(n), kind], 1)), np.stack([np.cos(lt), np.sin(lt), np.cos(2 * lt), np.sin(2 * lt)], 1)], 1).astype("f4"); top = z["top"][:, [0, 2, 5, 8]].astype("f4"); cT = z["cT"]
fe = {}
def F(L):
    if L not in fe: fe[L] = np.load(f"{W}/f_{L}.npy", mmap_mode="r")
    return fe[L]
crps = lambda e, s: s * (e / s * erf(e / s / 2 ** .5) + 2 * np.exp(-(e / s) ** 2 / 2) / (2 * np.pi) ** .5 - np.pi ** -.5)
LAM = (.01, .1, .5, 2.)
def fit_many(X, y, arms, bnd=band, free=10):
    """X: all columns; arms: name -> column list (the first `free` columns, bias and tide, are always in and never shrunk). One Gram matrix per block of years, so many arms are cheap.
    -> name -> (mean, sd). Ridge picked per band by leaving out blocks of years inside 2004-2014; sd from those left-out years, by band and two-month season"""
    P = {a: (np.full(n, np.nan, "f4"), np.full(n, np.nan, "f4")) for a in arms}; ok = np.isfinite(y) & np.isfinite(X).all(1)
    for b in np.unique(bnd):
        i = np.flatnonzero((bnd == b) & ok); m = FIT[i]
        if m.sum() < 600: continue
        x, t = X[i].astype("f8"), y[i].astype("f8"); mu, sc = x[m].mean(0), x[m].std(0) + 1e-6; mu[:free] = 0; sc[:free] = 1; x = (x - mu) / sc; fo = (yr[i] - 2004) // 3
        G = [x[m & (fo == f)].T @ x[m & (fo == f)] for f in range(4)]; g = [x[m & (fo == f)].T @ t[m & (fo == f)] for f in range(4)]; N = [(m & (fo == f)).sum() for f in range(4)]; GA, gA = sum(G), sum(g)
        near = [m & np.isin(bim[i], (q, (q + 1) % 6, (q - 1) % 6)) for q in range(6)]
        for a, c in arms.items():
            c = np.r_[np.arange(free), np.asarray(c, int)]; pen = np.diag(np.where(c < free, 1e-6, 1.)); I = np.ix_(c, c); best = None
            for l in LAM if len(c) > free else LAM[:1]:
                r = np.zeros(len(i))
                for f in range(4): h = fo == f; r[h] = t[h] - x[h][:, c] @ np.linalg.solve((GA - G[f])[I] + l * (m.sum() - N[f]) * pen, (gA - g[f])[c])
                e = (r[m] ** 2).mean()
                if best is None or e < best[0]: best = (e, l, r)
            P[a][0][i] = x[:, c] @ np.linalg.solve(GA[I] + best[1] * m.sum() * pen, gA[c])
            for q in range(6):
                h = bim[i] == q; h2 = m & h; P[a][1][i[h]] = best[2][h2 if h2.sum() > 150 else near[q]].std()
    return P
rng = np.random.default_rng(0)
def ratio(a, b, m, ks):
    """100*(mean a / mean b - 1) and month-block 95 % range, plus number of years below 0"""
    a, b = a[m][:, ks].astype("f4"), b[m][:, ks].astype("f4"); g = np.isfinite(a) & np.isfinite(b); a, b = np.where(g, a, 0).sum(1), np.where(g, b, 0).sum(1); u, k = np.unique(mon[m], return_inverse=True); A, B = np.bincount(k, a), np.bincount(k, b); w = rng.integers(0, len(u), (1000, len(u)))
    q = np.percentile(100 * (A[w].sum(1) / B[w].sum(1) - 1), [2.5, 97.5]); yy = u // 12; g = [A[yy == t].sum() < B[yy == t].sum() for t in np.unique(yy)]; return f"{100*(A.sum()/B.sum()-1):+5.1f} [{q[0]:+.1f},{q[1]:+.1f}] {sum(g)}/{len(g)}"
LAY = {"18-34": (Z >= 18) & (Z < 34), "34-50": (Z >= 34) & (Z < 50), "50-65": (Z >= 50) & (Z < 65), "65-76": Z >= 65}
def run(cols, arms, base=None):
    """cols(k) -> dict of named column blocks at level k; arms: name -> list of block names. Returns CRPS (f2) and hits of the 90 % range (int8, -1 = none)"""
    R, V = {a: np.full((n, 30), np.nan, "f2") for a in arms}, {a: np.full((n, 30), -1, "i1") for a in arms}
    for k in range(30):
        b0 = z_mB[:, k] if base is None else base[:, k]; B = cols(k); X = [C0]; pos = {}; w = 10
        for q, v in B.items(): pos[q] = np.arange(w, w + v.shape[1]); w += v.shape[1]; X.append(v)
        P = fit_many(np.concatenate(X, 1).astype("f4"), Y[:, k] - b0, {a: np.concatenate([pos[q] for q in l]) if l else [] for a, l in arms.items()})
        for a, (p, s) in P.items(): e = Y[:, k] - b0 - p; R[a][:, k] = crps(e, s); V[a][:, k] = np.where(np.isfinite(e), abs(e) < 1.645 * s, -1)
    return R, V
cov = lambda v, m, ks: (lambda x: (x == 1).sum() / (x >= 0).sum())(v[m][:, ks])
z_mB = z["mB"][:, 0]
own = lambda k: sea(np.c_[z_mB[:, k] - cT[:, k], top])
