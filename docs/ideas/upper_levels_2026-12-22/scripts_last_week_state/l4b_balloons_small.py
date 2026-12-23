"""Idea 4a: wind and T at 19-34 km against real balloons on the real 18-34 km step (net copy <= 2014, balloon's own 16-18 km as input, so a perfect top).
Usage: env S34=<folder of s34_rows.npz>; l4_balloons.py <cache dir>
Arms, per variable, 15 deg band (tropics |lat| < 15 together), season terms, spread by band and season: own = bias + net change + same-day 16-18 km values; B{L} = own + ERA5
anomaly and chain error L days old for the same variable (zonal mean, waves 1, 2 with free shift, rest). Old state is 5-daily, so real ages are L-1 .. L+3.
ERA5 has seen balloons, but 4+ days before the launch, never the balloon that judges it.
RULE (before the run): fit 2001-14, judge 2015-21 (comparison stations included, holdout is not in the cache). PASS for wind: u AND v CRPS at 27-34 km at least 5 % below own at 5 days,
95 % range below 0, 40-day control under 2 %. KILL: under 2 %."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); W = os.path.abspath(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(ROOT)
sys.path[:0] = [HERE, "docs/ideas/upper_levels_2026-12-22/scripts_strat_18_34"]
from lib import *
from l2_feat_h import H as SH, A0
NET = StratExt(W + "/strat_le2014"); r0 = np.random.default_rng(0); base_ok = (M["grp"] != 3) & (M["yr"] >= 2001) & (M["yr"] <= 2021)
a, b = np.flatnonzero(base_ok & (M["yr"] <= 2014)), np.flatnonzero(base_ok & (M["yr"] >= 2015)); ii = np.sort(np.r_[r0.choice(a, 55000, False), r0.choice(b, 35000, False)])
X, Yy = xy(ii); mu, sd = NET.predict(X); topv = np.stack([get(v, ii, IC)[:, 2] for v in VARS], 1); n = len(ii); lat, lon, st, yr = M["lat"][ii], M["lon"][ii] % 360, M["st"][ii], M["yr"][ii]
import lib; lib._C.clear()
day = M["time"][ii].astype("M8[D]").astype(int); mon = M["time"][ii].astype("M8[M]").astype(int); hh = SH(day); cs, sn = hh[:, 1:2], hh[:, 2:3]; hr = (M["time"][ii].astype("M8[s]") - M["time"][ii].astype("M8[D]")).astype("m8[s]").astype(int) / 3600; lt = 2 * np.pi * (hr + lon / 15) / 24
cl = np.load(W + "/clim.npz"); cE, cC = cl["E"], cl["C"]; KM = np.arange(18, 36, 2); LS = (5, 10, 20, 40); VI = {"u": 1, "v": 2, "T": 0}
A = np.clip((84 - lat) / 6, 0, 27.999); B = lon / 10; i, j = A.astype(int), B.astype(int) % 36; A, B = (A - i)[:, None, None, None], (B - B.astype(int))[:, None, None, None]
dts = {y: A0(np.load(f"{W}/g_{y}.npz")["date"]) for y in range(2000, 2022)}; dates = np.concatenate(list(dts.values())); yd = np.repeat(list(dts), [len(v) for v in dts.values()]); fst = {y: np.flatnonzero(yd == y)[0] for y in dts}
FE = {L: np.full((n, 12, 3, 9), np.nan, "f2") for L in LS}; cache = {}
def year(y):
    if y not in cache:
        for k in [k for k in cache if k < y - 1]: cache.pop(k)
        g = np.load(f"{W}/g_{y}.npz"); h = SH(A0(g["date"])).astype("f4"); E = g["E"][..., :9].astype("f4") - np.tensordot(h, cE[..., :9], (1, 0)); C = g["C"][..., :9].astype("f4") - np.tensordot(h, cC[..., :9], (1, 0)); cache[y] = (E, E - C)
    return cache[y]
def split(f):
    F = np.fft.rfft(f, axis=1); o = [np.broadcast_to(f.mean(1, keepdims=True), f.shape)]
    for k in (1, 2):
        for ph in (1, 1j): G = np.zeros_like(F); G[:, k] = F[:, k] * ph; o.append(np.fft.irfft(G, 36, axis=1))
    G = F.copy(); G[:, :3] = 0; return o + [np.fft.irfft(G, 36, axis=1)]
for d in np.unique(day):
    r = np.flatnonzero(day == d); j2 = (j[r] + 1) % 36
    for L in LS:
        c = np.flatnonzero((d - dates >= L - 1) & (d - dates <= L + 3))
        if not len(c): continue
        q = c[abs(d - dates[c] - L).argmin()]; E, D = year(yd[q]); m = q - fst[yd[q]]; g = np.stack(split(E[m]) + split(D[m]), 2)
        FE[L][r] = (g[i[r], j[r]] * (1 - B[r]) + g[i[r], j2] * B[r]) * (1 - A[r]) + (g[i[r] + 1, j[r]] * (1 - B[r]) + g[i[r] + 1, j2] * B[r]) * A[r]
print("rows", n, "fit", (yr <= 2014).sum(), flush=True)
sea = lambda f: np.concatenate([f, f * cs, f * sn], 1); band = np.clip((lat + 90) // 15, 0, 11).astype(int); band[band == 5] = 6; FITm = yr <= 2014; bim = (M["mo"][ii] % 12) // 2
C0 = np.c_[sea(np.ones((n, 1))), np.cos(lt), np.sin(lt), np.cos(2 * lt), np.sin(2 * lt)]; own = sea(topv); arms = ["own"] + [f"B{L}" for L in LS]; R = {(v, s): np.full((n, E_ := len(EXT_M)), np.nan, "f4") for v in VARS for s in arms}; hit = {k: a.copy() for k, a in R.items()}
def solve(x, y, m, l):
    a = x[m]; f = np.arange(a.shape[1]) >= 7; mu_ = a.mean(0) * f; p = l * len(a) * a.var(0) * f + 1e-3; a = a - mu_; return (x - mu_) @ np.linalg.solve(a.T @ a + np.diag(p), a.T @ y[m])
for vi, v in enumerate(VARS):
    for k in range(E_):
        c = vi * E_ + k; y = Yy[:, c] - mu[:, c]; hgt = np.clip((EXT_M[k] + M["elev"][ii]) / 1e3, 18, 33.999); q = ((hgt - 18) // 2).astype(int); w = ((hgt - 18) / 2 - q)[:, None]; t = np.arange(n)
        for s in arms:
            x = np.c_[C0, own, mu[:, c]]
            if s != "own": f = FE[int(s[1:])][:, :, VI[v]].astype("f4"); x = np.c_[x, sea(f[t, :, q] * (1 - w) + f[t, :, q + 1] * w)]
            ok = np.isfinite(y) & np.isfinite(x).all(1)
            for bb in np.unique(band):
                g = np.flatnonzero((band == bb) & ok); m = FITm[g]
                if m.sum() < 400: continue
                xx, yy, fo = x[g], y[g], (yr[g] - 2001) // 4; best = None
                for l in (.01, .1, .5, 2.):
                    p = np.zeros(len(g))
                    for z in range(4): p[fo == z] = solve(xx, yy, m & (fo != z), l)[fo == z]
                    er = ((yy - p)[m] ** 2).mean()
                    if best is None or er < best[0]: best = (er, l, yy - p)
                e = yy - solve(xx, yy, m, best[1]); sdd = np.empty(len(g))
                for z in range(6): h = m & np.isin(bim[g], (z, (z + 1) % 6, (z - 1) % 6)); sdd[bim[g] == z] = best[2][h].std() if h.sum() > 60 else best[2][m].std()
                R[v, s][g, k] = crps_g(e, 0, sdd); hit[v, s][g, k] = abs(e) < 1.645 * sdd
J = yr >= 2015; rng = np.random.default_rng(1)
def line(a, b):
    g = np.isfinite(a) & np.isfinite(b); a, b = np.where(g, a, 0).sum(1), np.where(g, b, 0).sum(1); u, k = np.unique(mon[J], return_inverse=True); P, Q = np.bincount(k, a), np.bincount(k, b); w = rng.integers(0, len(u), (1000, len(u))); q = np.percentile(100 * (P[w].sum(1) / Q[w].sum(1) - 1), [2.5, 97.5])
    s, k = np.unique(st[J], return_inverse=True); P2, Q2, N = np.bincount(k, a), np.bincount(k, b), np.bincount(k); big = N >= 60; return f"{100*(P.sum()/Q.sum()-1):+5.1f} [{q[0]:+.1f},{q[1]:+.1f}] st {(P2 < Q2)[big].sum()}/{big.sum()}"
for zn, zm in (("all", abs(lat) < 99), ("|lat|<15", abs(lat) < 15), ("15-50", (abs(lat) >= 15) & (abs(lat) < 50)), (">50", abs(lat) >= 50)):
    for v in VARS:
        for bn, (z0, z1) in (("19-26", (19000, 26000)), ("27-34", (27000, 34000))):
            ks = (EXT_M >= z0) & (EXT_M <= z1); R_ = {s: np.where(zm[J][:, None], R[v, s][J][:, ks], np.nan) for s in arms}
            print(f"{zn:9s}{v} {bn} km own {np.nanmean(R_['own']):.2f} | " + " | ".join(f"{s} {line(R_[s], R_['own'])}" for s in arms[1:]) + f" | cov90 own {np.nanmean(np.where(zm[J][:, None], hit[v, 'own'][J][:, ks], np.nan)):.3f} B5 {np.nanmean(np.where(zm[J][:, None], hit[v, 'B5'][J][:, ks], np.nan)):.3f}", flush=True)
