"""T7 (decider for T5): does last week's SATELLITE map give the 34-76 km memory that ERA5 could not give above 50 km? State = MLS T map 8-12 days ago (zonal mean, waves 1 and 2,
5 deg latitude bins); truth = SABER T, another instrument. MLS is on disk every 10th day, so an age of 5 days cannot be tested.
Base = climatology (season, latitude, local time) + the SAME day's MLS map at 17 and 20 km (stands for the 16-18 km column). Arm = base + the anomaly map L days ago at the
same height and 4 km above and below. Ages 10 d, 40 d, 365 d (controls).
PASS RULE (before the first run): fit 2005-2014, judge 2015-2021, SABER T. Pass if the 10 d arm has CRPS at least 5 % below base at 50-65 km over the globe or at |lat| > 50,
95 % interval over years below 0, and beats the 40 d arm by at least 2 points. KILL for above 50 km: under 2 % in both. 34-50 and 65-76 km are reported. 2022-23 printed only."""
import sys, os, glob, numpy as np
from scipy.special import erf
LP = 7 * np.log(1013.25); G = np.arange(17, 78, 3.); LB = np.arange(-80, 81, 5.); nL = len(LB); rng = np.random.default_rng(0); T0 = np.datetime64("1993-01-01T00:00:00")
F = sorted(f for f in glob.glob("data/raw/sat_d8/mls/*.npz") if 2004 <= int(os.path.basename(f)[:4]) <= 2023); day = np.array([(np.datetime64(f"{os.path.basename(f)[:4]}-01-01") + int(os.path.basename(f)[5:8]) - 1).astype("datetime64[D]").astype(int) for f in F])
W = lambda lo: np.column_stack([np.ones(len(lo))] + [f(k * np.radians(lo)) for k in (1, 2) for f in (np.cos, np.sin)]); M = np.full((len(F), nL, 5, len(G)), np.nan); prof = []
for d, f in enumerate(F):
    with np.load(f) as g:
        s = (g["status"] % 2 == 0) & (g["quality"] > .2) & (g["convergence"] < 1.03) & (abs(g["lat"]) <= 82.5); T = np.where((g["T_prec"][s] > 0) & (g["T"][s] > 120) & (g["T"][s] < 360), g["T"][s], np.nan); zp = LP - 7 * np.log(g["p_hpa"].astype(float)); la, lo = g["lat"][s], g["lon"][s]
    k = (zp > 12) & (zp < 84); Y = np.array([np.interp(G, zp[k], r[k]) for r in T]).reshape(-1, len(G)); g_ = np.isfinite(Y).all(1); Y, la, lo = Y[g_], la[g_], lo[g_]
    for j in range(nL):
        m = abs(la - LB[j]) <= 2.5
        if m.sum() >= 40: w = W(lo[m]); M[d, j] = np.linalg.solve(w.T @ w + .5 * np.diag([0, 1, 1, 1, 1]), w.T @ Y[m])
    if os.path.exists(f := f.replace("mls", "saber")):
        with np.load(f) as g:
            i = np.flatnonzero(np.isfinite(g["lat"]) & (abs(g["lat"]) <= 82)); i = rng.choice(i, min(400, len(i)), replace=False); z = LP - 7 * g["lnp_hpa"][i]; T = g["T"][i]; y = np.full((len(i), len(G)), np.nan)
            for r in range(len(i)):
                q = np.isfinite(z[r]) & np.isfinite(T[r]) & (T[r] > 120) & (T[r] < 360)
                if q.sum() > 30: o = np.argsort(z[r][q]); y[r] = np.interp(G, z[r][q][o], T[r][q][o], np.nan, np.nan)
            prof.append((np.full(len(i), d), g["lat"][i], g["lon"][i] % 360, (g["sec"][i] / 3600 + g["lon"][i] / 15) % 24, y))
yrd = day.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970; doy = day - day.astype("datetime64[D]").astype("datetime64[Y]").astype("datetime64[D]").astype(int); H = lambda x: np.column_stack([np.ones(len(x))] + [f(2 * np.pi * k * x / 365.25) for k in (1, 2, 3) for f in (np.sin, np.cos)])
h = H(doy); C = np.full(M.shape, np.nan)
for j in range(nL):
    m = (yrd <= 2014) & np.isfinite(M[:, j]).all((1, 2)); C[:, j] = (h @ np.linalg.lstsq(h[m], M[m, j].reshape(m.sum(), -1), rcond=None)[0]).reshape(len(F), 5, len(G))
A = M - C; di, la, lo, lt, Y = (np.concatenate([p[k] for p in prof]) for k in range(5)); jb = np.clip(np.rint((la + 80) / 5).astype(int), 0, nL - 1); w = W(lo); at = lambda B, d: (B[d, jb][:, 0], np.einsum("nc,nck->nk", w[:, 1:], B[d, jb][:, 1:]))
clim = sum(at(C, di)); now = at(A, di); lag = {}
for nm, (a, b) in {"10 d": (8, 12), "40 d": (37, 43), "365 d": (360, 370)}.items():
    dd = abs(day[:, None] - day[None] - (a + b) / 2); p = dd.argmin(1); bad = dd.min(1) > (b - a) / 2; x = at(A, p[di]); lag[nm] = [np.where(bad[di][:, None], np.nan, v) for v in x]
yy = yrd[di]; hh = H(doy[di])[:, :5]; ang = 2 * np.pi * lt / 24; tide = np.column_stack([np.cos(ang), np.sin(ang), np.cos(2 * ang), np.sin(2 * ang)]); band = np.clip((la + 90) // 15, 0, 11).astype(int)
fin = np.isfinite(clim).all(1) & np.isfinite(np.concatenate(now, 1)[:, [0, 1, len(G), len(G) + 1]]).all(1) & np.all([np.isfinite(np.concatenate(v, 1)).all(1) for v in lag.values()], 0); print("days", len(F), "SABER fit", (fin & (yy <= 2014)).sum(), "judge", (fin & (yy >= 2015) & (yy <= 2021)).sum(), flush=True)
crps = lambda e, s: s * (e / s * erf(e / s / 2 ** .5) + 2 * np.exp(-(e / s) ** 2 / 2) / (2 * np.pi) ** .5 - np.pi ** -.5); R = {k: np.full(Y.shape, np.nan, "f4") for k in ("clim", "base", *lag)}
for k in range(5, len(G)):
    kk = [k - 1, k, min(k + 1, len(G) - 1)]; y0 = Y[:, k] - clim[:, k]
    for b in range(12):
        i = np.flatnonzero((band == b) & fin & np.isfinite(y0)); m = yy[i] <= 2014
        if m.sum() < 500: continue
        c0 = np.c_[hh[i], tide[i], tide[i] * hh[i][:, 1:2], tide[i] * hh[i][:, 2:3]]; sea = lambda f: np.concatenate([f, f * hh[i][:, 1:2], f * hh[i][:, 2:3]], 1); lowc = sea(np.c_[now[0][i][:, :2], now[1][i][:, :2]]); ss = ((doy[di[i]] + 31) % 365 // 92).clip(0, 3).astype(int)
        for nm in R:
            X = c0 if nm == "clim" else np.c_[c0, lowc] if nm == "base" else np.c_[c0, lowc, sea(np.c_[lag[nm][0][i][:, kk], lag[nm][1][i][:, kk]])]
            a = X[m]; be = np.linalg.solve(a.T @ a + .02 * len(a) * np.diag(a.var(0) + 1e-6), a.T @ y0[i][m]); e = y0[i] - X @ be; sd = np.array([e[m & (ss == q)].std() if (m & (ss == q)).sum() > 50 else e[m].std() for q in range(4)])[ss]; R[nm][i, k] = crps(e, sd)
for per, pm in (("2015-21", (yy >= 2015) & (yy <= 2021)), ("DEV (look)", yy >= 2022)):
    for zn, zm in (("globe", la > -99), ("|lat| > 50", abs(la) > 50), ("20-50", (abs(la) > 20) & (abs(la) <= 50)), ("tropics", abs(la) <= 20)):
        for z0, z1 in ((34, 50), (50, 65), (65, 77)):
            c = (G >= z0) & (G < z1); m = pm & zm; S = {n: r[m][:, c] for n, r in R.items()}; u = np.unique(yy[m]); ii = rng.integers(0, len(u), (1000, len(u))); line = f"{per} {zn:11s}{z0}-{z1} km  base {np.nanmean(S['base']):.2f} K (vs clim {100*(np.nansum(S['base'])/np.nansum(S['clim'])-1):+.1f} %)"
            for n in lag: a, b = np.array([[np.nansum(S[n][yy[m] == q]), np.nansum(S["base"][yy[m] == q])] for q in u]).T; bs = np.percentile(100 * (a[ii].sum(1) / b[ii].sum(1) - 1), [2.5, 97.5]); line += f" | {n} {100*(a.sum()/b.sum()-1):+.1f} [{bs[0]:+.1f}, {bs[1]:+.1f}]"
            print(line)
