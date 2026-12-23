"""Add the SABER-minus-MLS wind pattern to the served u above 36 km and score on rockets (1969-88). Usage: du.py <zm.npz> <rocket_served2.npz>
Pattern: gradient wind stepped up from 10 hPa by month and 5-deg latitude, once with SABER zonal T and once with MLS T, same start wind; the difference (0 at 10 hPa) is added with weight g.
Nothing is fitted on rockets: main arm g = 1; g = .5 and the fixed-year-mean pattern are shown for reading only.
RULE (before the run): u CRPS, 36-70 km, |lat| 15-62, base = 0.5 balance + 0.5 F1a (the served blend): g = 1 at least 2 % better, station bootstrap 95 % range below 0,
at least 2/3 of stations with >= 100 launches better, and no 10 km band worse by more than 1 %. One repair allowed. Same spread in both arms (rms of base error by zone, season half, level)."""
import sys, numpy as np
from scipy.special import erf
z = np.load(sys.argv[1]); G, LAT = z["G"], z["LAT"]; d = np.load(sys.argv[2]); la, mo, st = d["lat"].astype(float), d["month"].astype(int), d["st"]; mo = mo - mo.min(); H = np.arange(36, 77, 2.)
Y = d["Y"][:, 0].astype(float); B = {"balance only": d["u"][0].astype(float), "half F1a": .5 * (d["u"][0] + d["u"][1]).astype(float)}; g0 = np.argmin(abs(G - np.log(10.))); g = G[g0:]; A, RD = 6.371e6, 287.05
base = B["half F1a"]; D = np.full((12, len(LAT), len(H)), np.nan)
for m in range(12):
    for j, l0 in enumerate(LAT):
        w = abs(LAT - l0) <= 12.5
        if abs(l0) < 12 or abs(l0) > 65: continue
        q = (mo == m) & (abs(la - l0) < 6); u0 = np.nanmean(base[q, 0]) if q.sum() > 20 else 0.
        W = []
        for ins in ("mls", "saber"):
            T = z[ins][m][w][:, g0:]; x = np.radians(LAT[w] - l0); ok = np.isfinite(T).all(1)
            if ok.sum() < 4: break
            dT = np.linalg.lstsq(np.stack([np.ones(ok.sum()), x[ok], x[ok] ** 2], 1), T[ok], rcond=None)[0][1]; f = 2 * 7.292e-5 * np.sin(np.radians(l0)); tn = np.tan(np.radians(l0)); u = np.empty(len(g)); u[0] = u0
            for k in range(1, len(g)): u[k] = u[k-1] + RD / A * .5 * (dT[k] + dT[k-1]) / (f + 2 * u[k-1] * tn / A) * (g[k] - g[k-1])
            W.append(u)
        if len(W) < 2: continue
        Tm = np.nanmean(z["mls"][m][w][:, g0:], 0); h = 31. + np.r_[0, np.cumsum(-RD / 9.6 * .5 * (Tm[1:] + Tm[:-1]) * np.diff(g))] / 1e3; D[m, j] = np.interp(H, h, W[1] - W[0], right=np.nan)
print("pattern SABER-MLS, m/s, year rms by latitude (rows) at 40 50 60 70 km"); ih = [2, 7, 12, 17]
for j in range(len(LAT)):
    if np.isfinite(D[:, j]).any(): print(f"  {LAT[j]:6.1f}", np.sqrt(np.nanmean(D[:, j][:, ih] ** 2, 0)).round(1), "Jan", D[0, j, ih].round(1), "Jul", D[6, j, ih].round(1))
def at(D):
    P = np.full(Y.shape, np.nan)
    for m in range(12):
        i = np.where(mo == m)[0]
        for k in range(len(H)):
            ok = np.isfinite(D[m, :, k])
            if ok.sum() > 3: P[i, k] = np.interp(la[i], LAT[ok], D[m, ok, k], left=np.nan, right=np.nan)
    P[(abs(la) < 15) | (abs(la) > 62)] = np.nan; return P
cr = lambda e, s: s * (e / s * erf(e / s / 2 ** .5) + 2 * np.exp(-(e / s) ** 2 / 2) / (2 * np.pi) ** .5 - np.pi ** -.5)
P, Q = at(D), at(np.where(np.isfinite(D), np.nanmean(D, 0), np.nan)); zn = np.digitize(abs(la), [30, 45]); hf = np.isin((mo + 6 * (la < 0)) % 12, [10, 11, 0, 1, 2, 3]); rng = np.random.default_rng(0); us = np.unique(st)
for nm, b in B.items():
    sd = np.full(Y.shape, np.nan)
    for a in range(3):
        for c in (0, 1): q = (zn == a) & (hf == c); sd[q] = np.sqrt(np.nanmean(np.where(np.isfinite(P[q]), Y[q] - b[q], np.nan) ** 2, 0))
    print("\nbase:", nm)
    for an, X in (("g=1", P), ("g=.5", .5 * P), ("year mean", Q)):
        c0, c1 = cr(Y - b, sd), cr(Y - b - X, sd); ok = np.isfinite(c0 + c1)
        def r(k):
            o = ok[:, k]; a = np.array([np.where(o, c1[:, k], 0)[st == s].sum() for s in us]); e = np.array([np.where(o, c0[:, k], 0)[st == s].sum() for s in us]); i = rng.integers(0, len(us), (2000, len(us))); return 100 * (a.sum() / e.sum() - 1), *np.nanpercentile(100 * (a[i].sum(1) / e[i].sum(1) - 1), [2.5, 97.5])
        al = H <= 70; big = [s for s in us if (ok[st == s].any(1)).sum() >= 100]; ps = {s: 100 * (c1[st == s][:, al][ok[st == s][:, al]].sum() / c0[st == s][:, al][ok[st == s][:, al]].sum() - 1) for s in big}
        print(f" {an:10s} 36-70 km {r(al)[0]:+.1f} [{r(al)[1]:+.1f}, {r(al)[2]:+.1f}] | bands", " ".join(f"{lo}-{hi}: {r((H >= lo) & (H < hi))[0]:+.1f}" for lo, hi in ((36, 46), (46, 56), (56, 66), (66, 77))), f"| stations better {sum(v < 0 for v in ps.values())}/{len(ps)}")
        if an == "g=1": print("   ", " ".join(f"{s}({la[st == s][0]:.0f}):{v:+.1f}" for s, v in ps.items()))
    for a, t in enumerate(("15-30", "30-45", "45-62")):
        q = zn == a; e = np.where(np.isfinite(P), Y - b, np.nan)[q]
        for c in (1, 0): h = hf[q] == c; print(f"  |lat| {t} {'winter' if c else 'summer'} mean obs-base at 40 50 60 70:", np.nanmean(e[h], 0)[ih].round(1), "pattern", np.nanmean(P[q][h], 0)[ih].round(1))
