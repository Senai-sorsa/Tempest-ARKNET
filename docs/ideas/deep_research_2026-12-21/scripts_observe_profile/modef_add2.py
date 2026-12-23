"""Can the latest balloon ADD to a forecast? Second try: modef_add.py found 0 pairs, because the HRES store almost never holds two leads of one run 12 h apart. So the run's own error at an earlier time cannot be used.
Input here: the station's own balloon flown A hours before launch, minus the forecast for launch time (both the forecast error and the weather change in between; the ridge fit has to separate them).
Stand-in for Mode F as before: raw HRES minus its mean error, Gaussian with its rms error, per lead and level, fitted 2016-21, bench stations, judged station's fold left out, judged on 2022 (DEV). No net is run. Nothing from 2023 on is used.
Fresh feed: lead 12 h with a balloon 12 h old, lead 24 h with a balloon 24 h old and with one 12 h old. Stale feed: leads 36, 48, 72 h with a balloon 12 h old. Null: balloon 364 days older, lead 24 h.
RULE set before the run: "ADDS to a fresh feed" = lead 24 h with a 12 h old balloon has mean of the 9 cells above 1 km <= -3 %, no cell of 12 worse (CI > 0), cover90 0.86-0.94, and at least 2 points better than the null. Same rule for the stale feed at 48 h.
Limit: the stand-in has no flow-dependent spread and no net correction, so gains here are an upper guess for real Mode F."""
import sys, time, os, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); sys.path[:0] = [".", "scripts/global"]
from math import pi
import modeF_balloons as MB
from scipy.special import erf
from tempest.profiles.to_heights import PROFILE, HEIGHTS
t0 = time.time(); H = np.asarray(HEIGHTS, float); NH = len(H); R = []
for y in range(2016, 2023):
    r = MB.cases(y, log=lambda *a: None); fc = np.concatenate([r["fc"][:, PROFILE.index(v) * NH:(PROFILE.index(v) + 1) * NH] for v in "uvT"], 1).astype(np.float32); ob = np.concatenate([np.asarray(r[f"obs_{v}"], np.float32) for v in "uvT"], 1)
    R.append(dict(e=ob - fc, fc=fc, ob=ob, L=r["lead_h"].astype(int), t=r["valid"].astype("datetime64[h]"), s=r["station"].astype(str))); print(y, len(fc), round(time.time() - t0), "s", flush=True)
D = {k: np.concatenate([q[k] for q in R]) for k in R[0]}; yr = D["t"].astype("datetime64[Y]").astype(int) + 1970; init = D["t"] - D["L"].astype("timedelta64[h]"); assert yr.max() == 2022
BD = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}; CL = {v + b: k * NH + np.flatnonzero((H >= lo) & (H < hi)) for k, v in enumerate("uvT") for b, (lo, hi) in BD.items()}
st = np.unique(D["s"]); fo = dict(zip(np.random.default_rng(1).permutation(st), np.arange(len(st)) % 4)); fold = np.array([fo[a] for a in D["s"]]); fit_ = yr <= 2021
hh = lambda a: a.astype("datetime64[h]").astype(int)
key = {k: n for n, k in enumerate(zip(D["s"].tolist(), hh(init).tolist(), D["L"].tolist()))}; obs = {k: n for n, k in enumerate(zip(D["s"].tolist(), hh(D["t"]).tolist()))}; stat = {}
from earthgram_global import load_station
BAL = {}
for a in np.unique(D["s"]):
    q = load_station(f"data/igra_heights/{a}.npz"); k = (q[0].year >= 2015) & (q[0].year <= 2022); hr, i1 = np.unique(np.asarray(q[0][k].round("h"), "datetime64[h]").astype(int), return_index=True); BAL[a] = dict(zip(hr.tolist(), np.concatenate([np.asarray(q[4][v][k][i1], np.float32) for v in "uvT"], 1)))
def bs(L):
    if L not in stat: k = fit_ & (D["L"] == L); b = np.nanmean(D["e"][k], 0); stat[L] = b, np.sqrt(np.nanmean((D["e"][k] - b) ** 2, 0))
    return stat[L]
cg = lambda e, s: s * (e / s * erf(e / s / 2 ** .5) + 2 * np.exp(-.5 * (e / s) ** 2) / (2 * pi) ** .5 - pi ** -.5)
assert abs(cg(0., 1.) - (2 ** .5 - 1) / pi ** .5) < 1e-9
def boot(a, b, g, n=2000):
    u, i = np.unique(g, return_inverse=True); r = np.random.default_rng(0).integers(0, len(u), (n, len(u))); a, b = (np.bincount(i, np.nan_to_num(v), len(u)) for v in (a, b)); return 100 * (a.sum() / b.sum() - 1), *np.percentile(100 * (a[r].sum(1) / b[r].sum(1) - 1), [2.5, 97.5])
def run(lab, L, A):
    b, sd = bs(L); n = np.flatnonzero(D["L"] == L); P = np.full((len(n), 3 * NH), np.nan); hv = hh(D["t"][n])
    for j, q in enumerate(n):
        p = BAL[str(D["s"][q])].get(int(hv[j]) - A)
        if p is not None: P[j] = (p - D["fc"][q] - b) / sd
    ok = np.isfinite(P).mean(1) > .3; P = np.clip(np.nan_to_num(P), -6, 6); T = (D["e"][n] - b) / sd; o = np.isfinite(T); y = np.clip(np.where(o, T, 0), -6, 6); F = fit_[n]; f = fold[n]; new, r_ = np.full(T.shape, np.nan), np.full(T.shape, np.nan); ls = []
    if (ok & F).sum() < 300 or (ok & ~F).sum() < 60: print(f"{lab:22s} too few pairs: fit {int((ok & F).sum())} judge {int((ok & ~F).sum())}"); return
    for g in range(4):
        i = np.flatnonzero(ok & F & (f != g)); bk = f[i]; best = None
        for l in (.03, .1, .3, 1., 3., 10., 100.):
            e = np.empty((len(i), 3 * NH))
            for q in np.unique(bk): h = bk != q; e[~h] = y[i][~h] - P[i][~h] @ np.linalg.solve(P[i][h].T @ P[i][h] + l * h.sum() * np.eye(3 * NH), P[i][h].T @ y[i][h])
            v = (e ** 2 * o[i]).sum()
            if best is None or v < best[0]: best = v, l, np.sqrt((e ** 2 * o[i]).sum(0) / o[i].sum(0))
        l = best[1]; ls.append(l); K = np.linalg.solve(P[i].T @ P[i] + l * len(i) * np.eye(3 * NH), P[i].T @ y[i]); w = ok & ~F & (f == g); new[w] = P[w] @ K; r_[w] = best[2]
    j = ok & ~F; c1, c0 = cg((T - new)[j], r_[j]) * sd, cg(T[j], np.ones(T[j].shape)) * sd; cv = np.where(o[j], np.abs((T - new)[j]) <= 1.645 * r_[j], np.nan); g = D["s"][n][j]; out, m9 = [], []
    for c, i in CL.items(): z = boot(np.nanmean(c1[:, i], 1), np.nanmean(c0[:, i], 1), g); m9 += [] if c.endswith("0-1") else [z[0]]; out.append("%+.1f[%+.1f,%+.1f]%.2f" % (*z, np.nanmean(cv[:, i])))
    print(f"{lab:22s} fit {int((ok & F).sum())} judge {int(j.sum())} st {len(np.unique(g))} lam {ls} mean9 {np.mean(m9):+.1f} | " + " ".join(out), flush=True)
print("cells", " ".join(CL), "| change % [CI] cover90")
for L, A in ((12, 12), (24, 12), (24, 24), (36, 12), (48, 12), (72, 12)): run(f"lead {L} h, balloon {A} h", L, A)
run("null, lead 24 h, 364 d", 24, 8736)
g = lambda L: np.array([np.nanmean(cg((D["e"][(D["L"] == L) & ~fit_] - bs(L)[0]), bs(L)[1])[:, i]) for i in CL.values()])
c = {L: g(L) for L in (12, 24, 48)}; print("for scale, forecast CRPS change %, lead 12 h vs 24 h", np.round(100 * (c[12] / c[24] - 1)), "| 24 h vs 48 h", np.round(100 * (c[24] / c[48] - 1))); print(round(time.time() - t0), "s")
