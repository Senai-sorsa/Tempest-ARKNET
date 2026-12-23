"""Two places or two times at once, 19-34 km. The corridor (tempest_arknet/corridor.py) reuses ONE seed above 18 km: the random part is identical at any distance and any launch hour.
Measured here: the sampler's own standardized residual (true 16-18 km given) at two balloon stations at the same hour, by distance, and at one station by time lag.
Fit 2016-19 (all stations), judge 2020-21 (DEV=1: 2022-23, look only). Arms: same noise (served), independent noise, one kernel for all (separable), one kernel per vertical mode.
Kernel of a mode: (1 - g) exp(-(d/L)^p) exp(-(t/tau)^r), d = great circle, p <= 1 (valid on the sphere), g = part that is never shared.
RULE (before the run): the mode kernels PASS if, for u, v, T at 20, 24, 30 km: (a) size of the difference between two places / times drawn / seen is .90-1.10 in every distance bin 100-4000 km and lag bin 12-120 h;
(b) CRPS of the difference is >= 5 % below BOTH the same and the independent noise over 100-1000 km (day bootstrap CI below 0), and not worse than either in any bin by > 1 %.
Usage: c1_balloon_pairs.py   (cwd = repo root)"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.getcwd())
from tempest.output import strat_ext as se
from tempest.ingest import indices
from scipy.optimize import least_squares
from scipy.stats import norm
HERE = os.path.dirname(os.path.abspath(__file__))
tab = indices.load("data/raw/indices"); tab.index = pd.to_datetime(tab.index.astype(str)); key = {(i.year, i.month): (r.qbo30, r.qbo50) for i, r in tab.iterrows()}
ext = se.StratExt("models/global/strat_v2_fit2021"); E = se.EXT_M; ne = len(E); d = dict(np.load("data/train/strat_rows.npz")); H = d["heights"]; t = d["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970
hj = [int(np.flatnonzero(H == h)[0]) for h in (16e3, 17e3, 18e3, *E)]; hh = t.astype("datetime64[h]").astype(int)
C0 = ext.L @ ext.L.T; lam, V = np.linalg.eigh(C0); lam, V = lam[::-1], V[:, ::-1]; DB = np.array([0, 100, 200, 350, 600, 1000, 1500, 2500, 4000, 7000]); LAG = [6, 12, 24, 36, 48, 72, 120, 240]
def rows(y0, y1, step):
    k = np.flatnonzero((yr >= y0) & (yr <= y1) & (hh % 12 == 0) & ((hh // 24) % step < 2)); Y = np.stack([d[v][k][:, hj].astype(np.float32) for v in "uvT"], 1); Y[Y < -9000] = np.nan; Y /= 10
    q = np.array([key.get((x.year, x.month), (np.nan,) * 2) for x in pd.DatetimeIndex(t[k])], float); ok = np.isfinite(Y[:, :, :3 + 12]).all((1, 2)) & np.isfinite(q).all(1); Y, k, q = Y[ok], k[ok], q[ok]  # to 30 km
    lat, lon = d["lat"][k].astype(float), d["lon"][k].astype(float); X = se.features(lat, lon, t[k].astype("datetime64[m]"), d["elev"][k].astype(float), {v: Y[:, i, :3].astype(float) for i, v in enumerate("uvT")}, q)
    mu, sd = ext.predict(X); z = (Y[:, :, 3:] - Y[:, :, 2:3]).reshape(len(Y), -1) - mu; return dict(lat=lat, lon=lon, st=d["st"][k], h=hh[k], z=(z / sd).clip(-8, 8), sd=sd, r=z)
def gc(a, b, c, e): a, b, c, e = map(np.radians, (a, b, c, e)); s = np.sin((c - a) / 2)**2 + np.cos(a) * np.cos(c) * np.sin((e - b) / 2)**2; return 12742 * np.arcsin(np.sqrt(s.clip(0, 1)))
A = rows(2016, 2019, 8); full = np.isfinite(A["z"]).all(1); print("fit rows", len(full), "full to 34 km", full.sum())
def pairs(r, m):  # pair index lists: same hour (distance) and same station (lag)
    ix = np.flatnonzero(m); o = ix[np.argsort(r["h"][ix], kind="stable")]; cut = np.flatnonzero(np.diff(r["h"][o])) + 1; P = []
    for g in np.split(o, cut):
        a, b = np.triu_indices(len(g), 1); a, b = g[a], g[b]; D = gc(r["lat"][a], r["lon"][a], r["lat"][b], r["lon"][b]); q = np.digitize(D, DB) - 1; w = (q >= 0) & (q < len(DB) - 1); lim = np.array([1, 1, 1, .6, .25, .15, .08, .05, .03])
        w &= np.random.default_rng(len(D)).random(len(D)) < lim[q.clip(0, 8)]; P.append(np.c_[a[w], b[w], D[w], np.zeros(w.sum())])
    k = {(s, h): i for s, h, i in zip(r["st"][ix], r["h"][ix], ix)}
    for L in LAG: P.append(np.array([(i, k[(s, h + L)], 0, L) for (s, h), i in k.items() if (s, h + L) in k] or np.zeros((0, 4)), float).reshape(-1, 4))
    P = np.concatenate(P); return P[:, 0].astype(int), P[:, 1].astype(int), P[:, 2], P[:, 3]
def bins(D, L): return np.where(L > 0, len(DB) - 1 + np.searchsorted(LAG, L), np.digitize(D, DB) - 1)
NB = len(DB) - 1 + len(LAG); names = [f"{a}-{b}" for a, b in zip(DB[:-1], DB[1:])] + [f"{l}h" for l in LAG]
e = np.zeros_like(A["z"]); e[full] = A["z"][full] @ V / np.sqrt(lam); a, b, D, L = pairs(A, full); q = bins(D, L); n = np.bincount(q, minlength=NB); print("pairs per bin", dict(zip(names, n.tolist())))
Dm = np.bincount(q, D, NB) / np.maximum(n, 1); Lm = np.bincount(q, L, NB) / np.maximum(n, 1); R = np.array([np.bincount(q, e[a, j] * e[b, j], NB) / np.maximum(n, 1) for j in range(3 * ne)]); s2 = (e[full]**2).mean(0); R = R / s2[:, None]
kern = lambda p, D, L: p[0] * np.exp(-(D / p[1])**p[2]) * np.exp(-(L / p[3])**p[4])
def fit(y): w = n > 200; w[0] = False; return least_squares(lambda p: (kern(p, Dm[w], Lm[w]) - y[w]), [.8, 800, .9, 60, .8], bounds=([0, 50, .3, 2, .3], [1, 8000, 1, 2000, 1.5])).x
P = np.array([fit(R[j]) for j in range(3 * ne)]); P1 = fit((R * lam[:, None]).sum(0) / lam.sum())
print("mode share of variance, correlation by bin:", *names)
for j in list(range(10)) + [15, 20, 30, 41]: print(f" {j:2d} {lam[j]/lam.sum():.3f}", R[j].round(2), "| fit", P[j].round(2))
print("one kernel for all", P1.round(2)); np.savez(os.path.join(HERE, "kernels.npz"), V=V, lam=lam, P=P, P1=P1, names=names, R=R)
B = rows(*((2022, 2023) if os.environ.get("DEV") else (2020, 2021)), 6); m = np.isfinite(B["z"][:, :12]).all(1); a, b, D, L = pairs(B, m); q = bins(D, L); day = np.unique(B["h"][a] // 24, return_inverse=True)[1]; nd = day.max() + 1; print("judge rows", m.sum(), "pairs", np.bincount(q, minlength=NB).tolist())
W = np.random.default_rng(1).multinomial(nd, np.ones(nd) / nd, 300).astype(float); crps = lambda s, y: s * ((y / s) * (2 * norm.cdf(y / s) - 1) + 2 * norm.pdf(y / s) - 1 / np.sqrt(np.pi)); near = (L == 0) & (D >= 100) & (D < 1000)
def ci(x, y, g): X, Y_ = np.bincount(day[g], x[g], nd), np.bincount(day[g], y[g], nd); r = 100 * (W @ X / (W @ Y_) - 1); return f"{100*(X.sum()/Y_.sum()-1):+.1f} [{np.quantile(r,.025):+.1f},{np.quantile(r,.975):+.1f}]"
for i, v in enumerate("uvT"):
    for h in (20e3, 24e3, 30e3):
        c = i * ne + int(np.flatnonzero(E == h)[0]); dy = B["r"][a, c] - B["r"][b, c]; sa, sb = B["sd"][a, c], B["sd"][b, c]; rho = {"same": np.full(len(a), 1.), "indep": np.zeros(len(a)), "one": kern(P1, D, L)}
        w = V[c]**2 * lam; rho["modes"] = sum(w[j] * kern(P[j], D, L) for j in range(3 * ne)) / w.sum(); S = {k: np.sqrt(np.maximum(sa**2 + sb**2 - 2 * r * sa * sb, 1e-4)) for k, r in rho.items()}; F = {k: crps(s, dy) for k, s in S.items()}
        print(f"== {v} {h/1000:.0f} km | 100-1000 km CRPS of the difference: modes vs same {ci(F['modes'], F['same'], near)} | vs indep {ci(F['modes'], F['indep'], near)} | vs one {ci(F['modes'], F['one'], near)}")
        for k in S: print(f"   {k:5s} drawn/seen", " ".join(f"{n_}:{np.sqrt((S[k][q==j]**2).mean()/(dy[q==j]**2).mean()):.2f}" for j, n_ in enumerate(names) if (q == j).sum() > 200))
        print("   modes CRPS % vs same / indep by bin", " ".join(f"{n_}:{100*(F['modes'][q==j].mean()/F['same'][q==j].mean()-1):+.0f}/{100*(F['modes'][q==j].mean()/F['indep'][q==j].mean()-1):+.0f}" for j, n_ in enumerate(names) if (q == j).sum() > 200))
