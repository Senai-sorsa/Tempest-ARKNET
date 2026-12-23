"""Can the latest balloon ADD to a forecast (question 1, last part)? No Mode F net is run. Stand-in for Mode F: raw HRES (data/raw/wb2_hres_global) minus its mean error, Gaussian with its rms error, per lead and level, fitted 2016-21.
Truth: balloons at the 44 bench stations. Fit 2016-21 (judged station's fold left out), judge 2022 (DEV). Nothing from 2023 on is read.
A "stale feed": run started L h before launch; its own error seen by the balloon 12 h before launch (lead L-12 of the SAME run) corrects lead L. L = 24, 36, 48, 72.
B "fresh feed": balloon at the run's start time (already used by the forecast centre); input = that balloon minus the forecast for launch time. L = 12, 24.
Null: as A, but the error comes from a run of the same station >= 20 days away (only fixed site bias can help).
RULE set before the run (each of A at 24 h and B at 12 h): ADDS if mean of the 9 cells above 1 km <= -3 %, no cell of 12 worse (CI > 0), cover90 0.86-0.94, and at least 2 points better than the null.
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
def bs(L):
    if L not in stat: k = fit_ & (D["L"] == L); b = np.nanmean(D["e"][k], 0); stat[L] = b, np.sqrt(np.nanmean((D["e"][k] - b) ** 2, 0))
    return stat[L]
cg = lambda e, s: s * (e / s * erf(e / s / 2 ** .5) + 2 * np.exp(-.5 * (e / s) ** 2) / (2 * pi) ** .5 - pi ** -.5)
assert abs(cg(0., 1.) - (2 ** .5 - 1) / pi ** .5) < 1e-9
def boot(a, b, g, n=2000):
    u, i = np.unique(g, return_inverse=True); r = np.random.default_rng(0).integers(0, len(u), (n, len(u))); a, b = (np.bincount(i, np.nan_to_num(v), len(u)) for v in (a, b)); return 100 * (a.sum() / b.sum() - 1), *np.percentile(100 * (a[r].sum(1) / b[r].sum(1) - 1), [2.5, 97.5])
def run(lab, L, kind):
    b, sd = bs(L); n = np.flatnonzero(D["L"] == L); P = np.full((len(n), 3 * NH), np.nan)
    for j, q in enumerate(n):
        a, i0 = str(D["s"][q]), int(hh(init[q]))
        if kind == "B":
            p = obs.get((a, i0))
            if p is not None: P[j] = (D["ob"][p] - D["fc"][q] - b) / sd
        else:
            p = key.get((a, i0, L - 12))
            if p is not None: P[j] = (D["e"][p] - bs(L - 12)[0]) / bs(L - 12)[1]
    if kind == "null":
        ok = np.isfinite(P).any(1); Q = np.full_like(P, np.nan); r = np.random.default_rng(3)
        for j in np.flatnonzero(ok):
            c = np.flatnonzero(ok & (D["s"][n] == D["s"][n[j]]) & (yr[n] == yr[n[j]]) & (np.abs(hh(D["t"][n]) - hh(D["t"][n[j]])) >= 480))
            if len(c): Q[j] = P[r.choice(c)]
        P = Q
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
for L in (24, 36, 48, 72): run(f"A stale, lead {L} h", L, "A")
run("null, lead 24 h", 24, "null")
for L in (12, 24): run(f"B fresh, lead {L} h", L, "B")
g = lambda L: np.array([np.nanmean(cg((D["e"][(D["L"] == L) & ~fit_] - bs(L)[0]), bs(L)[1])[:, i]) for i in CL.values()])
c = {L: g(L) for L in (12, 24, 48)}; print("for scale, forecast CRPS change %, lead 12 h vs 24 h", np.round(100 * (c[12] / c[24] - 1)), "| 24 h vs 48 h", np.round(100 * (c[24] / c[48] - 1))); print(round(time.time() - t0), "s")
