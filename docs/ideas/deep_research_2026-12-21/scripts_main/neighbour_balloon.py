"""How far does a balloon help? The saved V3 draws at a bench station are updated on ONE balloon flown at another station (or its own), L hours earlier. Own code, independent of sounding_update.py.
Fit: cases 2019-21, judged station's fold left out. Judge: DEV 2022-23 (looked at, never fitted). Neighbours: igra_heights stations that are not in the locked holdout (mask by coordinates before a file is opened); times >= 2024 dropped.
Neighbour input = its anomaly from its own <= 2018 seasonal mean, in its own standard deviations. Update: m + s (z K + r e), r = cross-validated residual size.
RULE set before the run: "useful away from the balloon" = at 300-600 km, mean of the 9 cells above 1 km <= -3 % at 24 h and <= -10 % at 0 h, no cell of 12 worse (CI > 0), cover90 0.86-0.94.
Null check: own balloon 364 days earlier must give about 0 (else leakage of site climate counts as weather)."""
import sys, os, time, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); sys.path[:0] = [".", "scripts/global"]
import earthgram_global as EG
from tempest.geo import global_store as gs
from tempest.geo.holdout import locked_mask
t0 = time.time(); B = "data/kit/rebuild/"; H = np.asarray(EG.heights(), float); NH = len(H); BD = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
CL = {v + b: k * NH + np.flatnonzero((H >= lo) & (H < hi)) for k, v in enumerate("uvT") for b, (lo, hi) in BD.items()}; UP = [c for c in CL if not c.endswith("0-1")]
BINS = {"own": (-1, 1), "<300": (20, 300), "300-600": (300, 600), "600-1000": (600, 1000), "1000-1500": (1000, 1500), "1500-2500": (1500, 2500)}; LAG = (0, 12, 24, 48)
def cases(f, ys): c = pd.read_csv(B + f + "_cases.csv"); k = c.year.isin(ys).to_numpy(); return c[k].reset_index(drop=True), k
def bench(f, k):
    with np.load(B + f + ".npz") as z: return np.concatenate([z[v][k].astype(np.float32) for v in "uvT"], -1)
cf, kf = cases("b5", [2019, 2020, 2021]); cj, kj = cases("dev", [2022, 2023]); C = pd.concat([cf, cj], ignore_index=True); isj = np.arange(len(C)) >= len(cf)
Y = np.concatenate([bench("b5_truth", kf), bench("dev_truth", kj)]); X = np.concatenate([bench("b5_lr4nf4k_msw3a", kf), bench("lr4nf4k_msw3a", kj)]); X = np.where(np.isfinite(X), X, np.nanmean(X, 1)[:, None])
m, s = X.mean(1), X.std(1, ddof=1) + 1e-3; E = (X - m[:, None]) / s[:, None]; cl = lambda a: np.clip(a, -6, 6); T = cl((Y - m) / s); T0 = pd.DatetimeIndex(C.time_utc).to_numpy().astype("datetime64[h]"); assert T0.max() < np.datetime64("2024-01-01")
p = gs.points(); ig = np.asarray(p["igra"]).astype(str); la, lo = (np.asarray(p[k], float) for k in ("lat", "lon")); lock = locked_mask(la, lo)
cs = C.station.to_numpy(); cla, clo = C.lat.to_numpy(float), C.lon.to_numpy(float)
def dist(a, b, c, d): a, b, c, d = map(np.radians, (a, b, c, d)); return 6371 * np.arccos(np.clip(np.sin(a) * np.sin(c) + np.cos(a) * np.cos(c) * np.cos(b - d), -1, 1))
has = np.array([len(i) > 5 and os.path.exists(f"data/igra_heights/{i}.npz") for i in ig]); near = np.zeros(len(ig), bool)
D = np.stack([np.where(ig == n, 0, dist(a, o, la, lo)) for n, a, o in zip(cs, cla, clo)]); near = (D < 2500).any(0) & has & ~lock; idx = np.flatnonzero(near); _, u = np.unique(ig[idx], return_index=True); idx = idx[u]
print("stations usable", len(idx), "| locked and skipped", int((lock & has).sum()), "| bench stations among locked", len(set(cs) & set(ig[lock])), round(time.time() - t0), "s", flush=True)
def harm(d, h):
    w = 2 * np.pi * np.asarray(d) / 365.25; g = 2 * np.pi * np.asarray(h) / 24; return np.stack([np.ones(len(w))] + [f(k * w) for k in (1, 2) for f in (np.cos, np.sin)] + [np.cos(g), np.sin(g)], 1)
KEY = {(L): T0 - np.timedelta64(L, "h") for L in LAG + (8736,)}; want = np.unique(np.concatenate(list(KEY.values()))); A = {}          # station -> (times, standardised anomalies)
for q in idx:
    with np.load(f"data/igra_heights/{ig[q]}.npz") as d:
        t = d["time"].astype("datetime64[h]"); k = t < np.datetime64("2024-01-01"); t = t[k]; W = np.concatenate([d[v][:, :NH][k] for v in "uvT"], 1)
    x = np.where(W == -32768, np.nan, W / 10.).astype(np.float32); ti = pd.DatetimeIndex(t); f = np.flatnonzero((ti.year <= 2018) & (ti.year >= 1996)); 
    if len(f) < 500: continue
    F = harm(ti.dayofyear, ti.hour); g = np.isfinite(x[f]); G = np.einsum("ni,nj,np->pij", F[f], F[f], g, optimize=True) + np.diag([.01] + [5.] * 6); co = np.linalg.solve(G, np.einsum("ni,np->pi", F[f], np.where(g, x[f], 0), optimize=True)[..., None])[..., 0]
    r = np.flatnonzero(np.isin(t, want) & (np.isfinite(x).mean(1) > .3)); z = x - F @ co.T; sd = np.nanstd(z[f], 0); sd = np.where((g.sum(0) > 200) & (sd > .1), sd, np.nan); A[q] = (t[r], cl(z[r] / sd))
print("records read", len(A), round(time.time() - t0), "s", flush=True); Q = np.array(sorted(A))
def pick(b, L):
    a, z = BINS[b]; P = np.full((len(C), 3 * NH), np.nan, np.float32); dd = np.full(len(C), np.nan)
    for n in range(len(C)):
        for q in Q[np.argsort(D[n, Q])]:
            if D[n, q] < a: continue
            if D[n, q] >= z: break
            if a > 0 and ig[q] == cs[n]: continue
            t, v = A[q]; j = np.searchsorted(t, KEY[L][n])
            if j < len(t) and t[j] == KEY[L][n]: P[n], dd[n] = v[j], D[n, q]; break
    return P, dd
W = 2 * np.arange(1, X.shape[1] + 1) - X.shape[1] - 1
def crps(x, y): M = x.shape[1]; return np.abs(x - y[:, None]).mean(1) - (np.sort(x, 1) * W[None, :, None]).sum(1) / (M * (M - 1.))
def boot(a, b, g, n=2000):
    u, i = np.unique(g, return_inverse=True); r = np.random.default_rng(0).integers(0, len(u), (n, len(u))); a, b = (np.bincount(i, np.nan_to_num(v), len(u)) for v in (a, b)); return 100 * (a.sum() / b.sum() - 1), *np.percentile(100 * (a[r].sum(1) / b[r].sum(1) - 1), [2.5, 97.5])
fold = pd.Series(C.station).map({n: i % 4 for i, n in enumerate(np.random.default_rng(1).permutation(np.unique(cs)))}).to_numpy(); ref = crps(X, Y)
def fit(P, i):
    Z, o = np.nan_to_num(P[i]), np.isfinite(T[i]); y = np.where(o, T[i], 0); bk = np.unique(cs[i], return_inverse=True)[1] % 5; best = None
    for l in (.03, .1, .3, 1., 3., 10., 100.):
        e = np.empty_like(y)
        for b in range(5): h = bk != b; e[~h] = y[~h] - Z[~h] @ np.linalg.solve(Z[h].T @ Z[h] + l * h.sum() * np.eye(Z.shape[1]), Z[h].T @ y[h])
        v = (e ** 2 * o).sum()
        if best is None or v < best[0]: best = (v, l, np.sqrt((e ** 2 * o).sum(0) / o.sum(0)))
    l = best[1]; return np.linalg.solve(Z.T @ Z + l * len(Z) * np.eye(Z.shape[1]), Z.T @ y), best[2], l
print("cells", " ".join(CL), "| change % [CI] cover90")
def run(lab, P, dd):
    ok = np.isfinite(P).any(1); j = ok & isj; new = np.full(X[j].shape, np.nan, np.float32); jj = np.flatnonzero(j); ls = []
    if j.sum() < 100: print(f"{lab:16s} only {j.sum()} cases"); return
    for f in range(4): K, r, l = fit(P, ok & ~isj & (fold != f)); w = fold[jj] == f; n = jj[w]; new[w] = m[n][:, None] + s[n][:, None] * ((np.nan_to_num(P[n]) @ K)[:, None] + r * E[n]); ls.append(l)
    c, y = crps(new, Y[j]), Y[j]; lo_, hi_ = np.percentile(new, [5, 95], 1); cv = np.where(np.isfinite(y), (y >= lo_) & (y <= hi_), np.nan); o, q = [], {}
    rr = np.where(np.isfinite(c), ref[j], np.nan)
    for k, i in CL.items(): b = boot(np.nanmean(c[:, i], 1), np.nanmean(rr[:, i], 1), cs[j]); q[k] = b[0]; o.append("%+.1f[%+.1f,%+.1f]%.2f" % (*b, np.nanmean(cv[:, i])))
    print(f"{lab:16s} n {j.sum():4d} st {len(np.unique(cs[j])):2d} km {np.nanmedian(dd[j]):5.0f} lam {ls} mean9 {np.mean([q[k] for k in UP]):+.1f} | " + " ".join(o), flush=True)
run("own 364 d (null)", *pick("own", 8736))
for L in LAG:
    for b in BINS:
        if not (b == "own" and L == 0): run(f"{b} {L} h", *pick(b, L))
print(round(time.time() - t0), "s")
