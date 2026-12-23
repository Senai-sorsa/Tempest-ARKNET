"""T5 (repair of idea 3, late analysis, above 50 km): does the REAL air at 34-74 km remember what it did 5 or 10 days ago? Rocketsondes only, no reanalysis.
Base = station climatology (season harmonics) + the same day's 23-26 km wind and temperature. Arm = base + the anomaly the same station measured L days earlier
at the same height and 6 km above and below. Lags 4-6, 8-12, 35-45, 355-375 days (the last two are controls: slow drift, instruments, years).
PASS RULE (before the first run): fit 1969-78, judge 1979-88, u and T. Pass if the 4-6 or 8-12 day arm has CRPS at least 5 % below the base (same launches) at 50-65 km
for u or T, 95 % interval over station-years below 0, AND beats the 35-45 day arm there by at least 2 points. KILL for above 50 km: under 2 %.
34-50 km is reported too. No repair is planned: this IS the repair."""
import sys, numpy as np
from scipy.special import erf
z = np.load(sys.argv[1]); Z = z["Z"]; st, t = z["station"], z["t"]; o = np.lexsort((t, st)); st, t = st[o], t[o]; lat = z["lat"][o]
D = t.astype("datetime64[D]").astype(int); yr = t.astype("datetime64[Y]").astype(int) + 1970; doy = D - t.astype("datetime64[Y]").astype("datetime64[D]").astype(int)
X = np.stack([z[v][o] for v in "UVT"], 1)                                   # n, 3, 71
tr, te = yr <= 1978, (yr >= 1979) & (yr <= 1988); n = len(st)
hz = np.arange(28, 81, 2); low = np.isin(Z, (23, 24, 25, 26))
with np.errstate(all="ignore"):
    import warnings; warnings.simplefilter("ignore")
    B = np.stack([np.nanmean(X[:, :, abs(Z - h) <= 1], 2) for h in hz] + [np.nanmean(X[:, :, low], 2)], 2)   # n, 3, len(hz)+1 (last = 23-26 km)
H = np.column_stack([np.ones(n)] + [f(2 * np.pi * k * doy / 365.25) for k in (1, 2) for f in (np.sin, np.cos)]); A = np.full(B.shape, np.nan)
keep = [s for s in np.unique(st) if ((st == s) & tr).sum() >= 200 and ((st == s) & te).sum() >= 100]
for s in keep:
    i = np.flatnonzero(st == s)
    for v in range(3):
        for k in range(B.shape[2]):
            y = B[i, v, k]; m = tr[i] & np.isfinite(y)
            if m.sum() >= 80: h = H[i][m]; A[i, v, k] = y - H[i] @ np.linalg.solve(h.T @ h + .5 * np.eye(5), h.T @ y[m])
print("stations", len(keep), keep, "launches fit/judge", (tr & np.isin(st, keep)).sum(), (te & np.isin(st, keep)).sum())
LAG = {"5 d": (4, 6), "10 d": (8, 12), "40 d": (35, 45), "365 d": (355, 375)}; P = {}
for nm, (a, b) in LAG.items():                                              # mean of the launches inside the window, same station
    p = np.full(A.shape, np.nan)
    for s in keep:
        i = np.flatnonzero(st == s); l, r = np.searchsorted(D[i], D[i] - b), np.searchsorted(D[i], D[i] - a, "right")
        for q in np.flatnonzero(r > l): p[i[q]] = np.nanmean(A[i[l[q]:r[q]]], 0)
    P[nm] = p
al = abs(lat); zone = np.where(al < 25, 0, np.where(al < 50, 1, 2)); win = np.cos(2 * np.pi * (doy - 15) / 365.25) * np.where(lat < 0, -1, 1)
def crps(e, s): q = e / s; return s * (q * erf(q / 2 ** .5) + 2 * np.exp(-q * q / 2) / (2 * np.pi) ** .5 - np.pi ** -.5)
def expand(F): F = np.nan_to_num(F); return np.concatenate([np.concatenate([F, F * win[:, None]], 1) * (zone == g)[:, None] for g in range(3)], 1)
def fit(F, y, m):
    a = F[m]; b = np.linalg.solve(a.T @ a + .02 * len(a) * np.diag(a.var(0) + 1e-6), a.T @ y[m]); p = F @ b; sd = np.zeros(len(y))
    for g in range(3):                                                      # spread by zone and half year
        for w in (0, 1): k = (zone == g) & ((win > 0) == w); r = (y - p)[k & m]; sd[k] = r.std() if len(r) > 40 else np.nan
    return crps(y - p, sd)
R = np.random.default_rng(0); rec = {}
for vi, v in ((0, "u"), (2, "T")):
    for nm in LAG:
        for k in range(3, len(hz) - 3):
            y = A[:, vi, k]; ok = np.isfinite(y) & np.isfinite(P[nm][:, vi, k]) & np.isfinite(A[:, vi, -1]); mt, me = ok & tr, ok & te
            if mt.sum() < 300 or me.sum() < 100: continue
            y0 = np.where(ok, y, 0); base = expand(A[:, :, -1]); one = expand(np.ones((n, 1)))
            past = expand(np.concatenate([P[nm][:, :, k], P[nm][:, [vi], k - 3], P[nm][:, [vi], k + 3], P[nm][:, :, -1]], 1))
            rec[v, nm, hz[k]] = (np.flatnonzero(me), fit(one, y0, mt)[me], fit(np.c_[one, base], y0, mt)[me], fit(np.c_[one, base, past], y0, mt)[me])
for v in "uT":
    for z0, z1 in ((34, 50), (50, 65), (65, 76)):
        for nm in LAG:
            L = [rec[v, nm, h] for h in hz if z0 <= h < z1 and (v, nm, h) in rec]
            if not L: continue
            i, c0, c1, c2 = (np.concatenate([l[j] for l in L]) for j in range(4)); g = np.isfinite(c0 + c1 + c2); i, c0, c1, c2 = i[g], c0[g], c1[g], c2[g]
            for zn, zm in (("all", i >= 0), ("tropics", zone[i] == 0), ("mid", zone[i] == 1), ("polar", zone[i] == 2)):
                if zm.sum() < 200: continue
                u, k = np.unique(np.char.add(st[i[zm]], yr[i[zm]].astype(str)), return_inverse=True); a, b = np.bincount(k, c2[zm]), np.bincount(k, c1[zm]); w = R.integers(0, len(u), (1000, len(u)))
                bs = 100 * (a[w].sum(1) / b[w].sum(1) - 1); print(f"{v} {z0}-{z1} km {nm:6s}{zn:8s} n {len(np.unique(i[zm])):5d} station-years {len(u):3d}  base {c1[zm].mean():5.2f} (vs clim {100*(b.sum()/c0[zm].sum()-1):+5.1f} %)  arm {100*(a.sum()/b.sum()-1):+6.1f} % [{np.percentile(bs,2.5):+.1f}, {np.percentile(bs,97.5):+.1f}]")
