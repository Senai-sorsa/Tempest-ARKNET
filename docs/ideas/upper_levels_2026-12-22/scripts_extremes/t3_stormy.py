"""Repair for t1/t2: 19-34 km winds leave the drawn ranges too often. Is it (a) plain spread too small, (b) heavy tails, and if (b) are they shared by the whole column (calm and stormy days)?
Shared part: c_ij = E[zi2 zj2] - 1 - 2 r_ij^2 for unit-size z (0 for Gaussian; = var of the common squared scale if one scale rules both).
Repair: member = mean + sd * a(var, height, belt) * m * N, m = exp(tau g - tau^2) one g per member and column (E m^2 = 1), a and tau (per belt, winds / T) from 2012-2019.
RULE (written before the run; test years 2020-21, true 16-18 km given, belts <25 / 25-50 / >50 x u, v, T x 20, 24, 28, 30, 34 km = 45 cells):
 share beyond the 98 % range within 1.5-2.6 % and beyond the 99.8 % range within .10-.35 % in at least 40 of 45 cells each, AND mean CRPS over all cells not worse than served by more than .2 %.
Arms: served, a only, a + tau. DEV 2022-23 printed, not used.   (cwd = repo root)"""
import os, sys, numpy as np
from scipy.special import ndtr, ndtri
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd())
s = open(os.path.join(P, "scripts_along_track", "c2_balloon_pairs.py"), encoding="utf8").read(); s = s[:s.index("A = rows(2016")].replace('"models/global/strat_v2_fit2021"', '"models/global/strat_v2_fit2021_sd3"').replace(".clip(-8, 8)", ""); exec(compile(s, "c2", "exec"))
BE = (("<25", 0, 25), ("25-50", 25, 50), (">50", 50, 91)); HK = (20, 24, 28, 30, 34)
def belts(R): al = np.abs(R["lat"]); return [(al >= a) & (al < b) for _, a, b in BE]
FT, TE, DV = rows(2012, 2019, 9), rows(2020, 2021, 9), rows(2022, 2023, 9); W = {}
gg, wg = np.polynomial.hermite_e.hermegauss(15); wg = wg / wg.sum()
def cdf(x, tau): return sum(w * ndtr(x / np.exp(tau * g - tau**2)) for g, w in zip(gg, wg))
def cut(p, tau):
    lo, hi = 0., 12.
    for _ in range(50): q = (lo + hi) / 2; lo, hi = (q, hi) if cdf(q, tau) < 1 - p / 2 else (lo, q)
    return lo
rg = np.random.default_rng(5); NM = 400
def crps(z, a, tau):
    m = np.sort(a * np.exp(tau * rg.standard_normal((40, NM)) - tau**2) * rg.standard_normal((40, NM)), 1).ravel(); m = np.sort(m); n = len(m); z = z[:20000]
    c = np.concatenate([[0], np.cumsum(m)]); k = np.searchsorted(m, z); e1 = (z * k - c[k] + (c[-1] - c[k]) - z * (n - k)) / n; e2 = 2 * np.sum((2 * np.arange(n) - n + 1) * m) / n**2 / 2
    return np.mean(e1 - e2)
A, TA = np.ones((3, 42)), np.zeros((3, 42))
for b, g in enumerate(belts(FT)):
    z = np.clip(FT["z"][g], -9, 9); m = np.nanmean(z, 0); A[b] = np.sqrt(np.nanmean(z**2, 0)); x = (z - m) / np.nanstd(z, 0); ok = np.isfinite(x).all(1); x = x[ok]; r = np.corrcoef(x.T); c = (x**2).T @ (x**2) / len(x) - 1 - 2 * r**2
    B = lambda i, j: c[i * ne:(i + 1) * ne, j * ne:(j + 1) * ne]; far = np.abs(E[:, None] - E[None]) >= 6000
    print(f"{BE[b][0]:6s} columns {len(x)}: excess on the diagonal /3: u {np.diag(B(0,0)).mean()/3:.2f} v {np.diag(B(1,1)).mean()/3:.2f} T {np.diag(B(2,2)).mean()/3:.2f} | shared, >= 6 km apart: u-u {B(0,0)[far].mean():.2f} v-v {B(1,1)[far].mean():.2f} T-T {B(2,2)[far].mean():.2f} | u-v {B(0,1).mean():.2f} u-T {B(0,2).mean():.2f} v-T {B(1,2).mean():.2f}")
    for i, vv in enumerate(((0, 1), (0, 1), (2,))):
        k4 = np.mean([np.diag(B(q, q)).mean() / 3 for q in vv]); TA[b, i * ne:(i + 1) * ne] = np.sqrt(max(np.log1p(max(k4, 0)) / 4, 0))   # E m^4 = exp(4 tau^2)
    print("       tau winds %.3f T %.3f" % (TA[b, 0], TA[b, -1]), "| a u", A[b, :ne].round(2), "v", A[b, ne:2*ne].round(2), "T", A[b, 2*ne:].round(2))
for nm, R in (("TEST 2020-21", TE), ("DEV 2022-23", DV)):
    res = {k: [] for k in ("served", "a", "a+tau")}
    for b, g in enumerate(belts(R)):
        for i in range(3):
            for h in HK:
                j = i * ne + int(np.flatnonzero(E == h * 1000)[0]); z = R["z"][g][:, j]; z = z[np.isfinite(z) & (np.abs(z) < 12)]
                if len(z) < 500: continue
                for k, a, t in (("served", 1., 0.), ("a", A[b, j], 0.), ("a+tau", A[b, j], TA[b, j])): q = np.abs(z) / a; res[k].append((100 * np.mean(q > cut(.02, t)), 100 * np.mean(q > cut(.002, t)), crps(z, a, t), i, b))
    base = np.array(res["served"])
    for k, x in res.items():
        x = np.array(x); print(f"{nm} {k:7s} cells {len(x)} | 98 %: in 1.5-2.6 {int(np.sum((x[:,0]>=1.5)&(x[:,0]<=2.6)))}, mean {x[:,0].mean():.2f}, range {x[:,0].min():.2f}-{x[:,0].max():.2f} | 99.8 %: in .10-.35 {int(np.sum((x[:,1]>=.1)&(x[:,1]<=.35)))}, mean {x[:,1].mean():.2f}, range {x[:,1].min():.2f}-{x[:,1].max():.2f} | CRPS vs served {100*(x[:,2].mean()/base[:,2].mean()-1):+.2f} % | 99.8 by var u {x[x[:,3]==0,1].mean():.2f} v {x[x[:,3]==1,1].mean():.2f} T {x[x[:,3]==2,1].mean():.2f}")
