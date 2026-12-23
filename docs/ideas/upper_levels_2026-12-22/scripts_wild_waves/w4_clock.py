"""T2 (idea 7, tropical clock): does the past of the QBO, or more of its levels, tell the tropical wind at 20-50 km better than QBO 30 and 50 hPa now?
PASS RULE (before the first run): fit 1991-2014, judge 2015-2021, latitudes up to 18 deg, ERA5 zonal wind. Pass if CRPS is at least 5 % below
"own" (own 16-18 km column + QBO 30, 50 hPa now) at 20-34 km or 34-50 km, 95 % interval over years below 0. KILL: under 2 %.
2015-21 contains the 2015-16 and 2019-20 QBO disruptions, so this is a hard test. 2022-23 only looked at."""
import sys, numpy as np
from math import pi
from scipy.special import erf
D = sys.argv[1]; Z = [np.load(f"{D}/e5_{y}.npz") for y in range(1991, 2024)]
lat = Z[0]["lat"]; J = np.flatnonzero(abs(lat) <= 18); X = np.concatenate([z["X"][:, :, :, J][..., ::3] for z in Z]).astype(np.float32); date = np.concatenate([z["date"] for z in Z])
yr, mo = date // 10000, date // 100 % 100; doy = np.array([(np.datetime64(f"{d//10000}-{d//100%100:02d}-{d%100:02d}") - np.datetime64(f"{d//10000}-01-01")).astype(int) for d in date])
ZKM = np.array([15.6, 17.1, 18.2, 20.2, 24.1, 27.5, 32.5, 35, 38.8, 43.3, 48.6, 53.5, 57.1, 61.2, 65.9, 68.4, 71.2, 74.1]); K = np.arange(3, 13); n, nl = len(X), X.shape[-1]
q = np.load("data/kit/v3/indices/qbo_f107_to2023.npz"); i0 = yr * 12 + mo - 1 - int(q["ym"][0]); Q = lambda l, k=0: q[f"u{l}"][i0 - k] / 20.
tr, te, dv = yr <= 2014, (yr >= 2015) & (yr <= 2021), yr >= 2022
H = np.column_stack([np.ones(n)] + [f(2 * np.pi * k * doy / 365.25) for k in (1, 2, 3) for f in (np.sin, np.cos)]); P = np.linalg.pinv(H[tr])
now = [Q(30), Q(50)]; past = [Q(l, k) for k in (3, 6, 9, 12) for l in (30, 50)]; lev = [Q(l) for l in (10, 15, 20, 40, 70)]; hist = [Q(l, k) for k in (3, 6, 9, 12) for l in (10, 20)]
se = [np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), np.sin(4 * np.pi * doy / 365.25), np.cos(4 * np.pi * doy / 365.25)]
def x(L): return np.column_stack(L + [a * s for a in L for s in se])     # index terms times the season
SET = {"clim": None, "own": x(now), "past": x(now + past), "levels": x(now + lev), "levels+past": x(now + lev + past + hist), "index only, no own column": x(now + lev)}
def crps(e, s): z = e / s; return s * (z * erf(z / 2 ** .5) + 2 * np.exp(-z * z / 2) / (2 * pi) ** .5 - pi ** -.5)
ok = np.all([np.isfinite(v) for v in now + past + lev + hist], 0); print("days used", (ok & tr).sum(), (ok & te).sum(), (ok & dv).sum(), "of", tr.sum(), te.sum(), dv.sum())
C = {k: np.full((n, len(K), len(J)), np.nan) for k in SET}
for j in range(len(J)):
    a = X[:, :, :, j]; a = (a.reshape(n, -1) - H @ (P @ a[tr].reshape(tr.sum(), -1))).reshape(a.shape)
    own = a[:, :, :3].transpose(0, 3, 1, 2).reshape(n, nl, 9); Y = a[:, 1][:, K].transpose(0, 2, 1); m = tr & ok
    for nm, f in SET.items():
        if f is None: C[nm][:, :, j] = crps(Y, Y[m].std((0, 1))).mean(1); continue
        F = np.repeat(f[:, None], nl, 1)
        if "no own" not in nm: F = np.concatenate([own, F], -1)
        A = F[m].reshape(-1, F.shape[-1]).astype(float); y = Y[m].reshape(-1, len(K)).astype(float); mu, sd = A.mean(0), A.std(0) + 1e-9; A = (A - mu) / sd; ym = y.mean(0)
        b = np.linalg.solve(A.T @ A + .02 * len(A) * np.eye(A.shape[1]), A.T @ (y - ym)); p = np.nan_to_num((F - mu) / sd) @ b + ym
        C[nm][:, :, j] = crps(Y - p, (Y[m] - p[m]).std((0, 1))).mean(1)
R = np.random.default_rng(0)
for per, mk in (("2015-21", te & ok), ("DEV (look)", dv & ok)):
    for z0, z1 in ((20, 34), (34, 50), (50, 58)):
        kz = (ZKM[K] >= z0) & (ZKM[K] < z1); g = {k: c[:, kz].mean((1, 2))[mk] for k, c in C.items()}; yy = yr[mk]; u = np.unique(yy); ii = R.integers(0, len(u), (1000, len(u)))
        for k in SET:
            Ay, By = np.array([[g[k][yy == w].sum(), g["own"][yy == w].sum()] for w in u]).T; bs = 100 * (Ay[ii].sum(1) / By[ii].sum(1) - 1)
            print(f"{per} {z0}-{z1} km u {k:26s} CRPS {g[k].mean():5.2f} m/s  {100*(Ay.sum()/By.sum()-1):+6.1f} % [{np.percentile(bs,2.5):+.1f}, {np.percentile(bs,97.5):+.1f}]")
