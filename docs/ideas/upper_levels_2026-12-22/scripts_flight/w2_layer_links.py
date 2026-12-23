"""Repair of the too-wide pressure range at 10-18 km: re-deal each member set's T values between heights so that the large-scale T patterns are linked as in real balloons (same latitude band and season, station means removed).
Per case: E leading T patterns of the pool; the smallest linear change (optimal transport between two Gaussians) takes the members' pattern covariance to the balloons'; fine structure untouched; then every height gets its OLD values back in the new rank order, so single heights are unchanged by construction.
Usage: <b5|dev> <bank> <arms like e3,e5,e5h (h = half way)>. b5 = 2019-21 chooses the arm (bank <= 2018); dev = 2022-23 judged once with that arm (bank <= 2021).
Rule set before the first run (dev): (1) mean distance of the ln p spread check from 1 over 10-18 km and the 3 belts at least halved; (2) ln p score 10-18 km better, station range below 0; (3) ln p 2-5 km, density 5/10/15 km, 1 km T steps, T energy score, u-v-T energy score: none worse by > .3 % with range above 0; (4) layers steeper than 9.8 K/km above 1 km not more than 1.1 times as many as before.
Added after the 2019-21 runs (e8 chosen: over-steep layers 1.4 times as many) and before the only dev run: arms ending in c re-apply the recipe's own lapse cap after the re-deal (in b5 on both sides); that moves single-height values, so (5): no T height band (0-1, 1-5, 5-12, 12-18 km) worse by > .3 %."""
import sys, os, time; sys.path[:0] = [".", "scripts/global", os.path.dirname(os.path.abspath(__file__))]
import numpy as np, pandas as pd, v3_simschaake as SS; from w1_pressure_spread import H, cum, R
which, bank, arms = sys.argv[1:4]; t0 = time.time(); B = dict(np.load(bank))
if which == "b5": c = pd.read_csv(R + "b5_cases.csv"); y = dict(np.load(R + "b5_truth.npz")); z = dict(np.load(R + "b5_lr4nf4k_msw3a.npz")); s = np.ones(len(c), bool); lim = 2018
else:
    import rebuild_bench as RB
    c, y, _, _ = RB.load(); z = dict(np.load(R + "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap.npz")); s = c.year.isin([2022, 2023]).to_numpy(); lim = 2021
X = np.stack([z[v][s] for v in "uvT"], 2).astype(np.float32); Y = np.stack([y[v][s] for v in "uvT"], 1).astype(float); c = c[s].reset_index(drop=True); ok = np.isfinite(X).all((1, 2, 3)) & np.isfinite(Y).all((1, 2)); X, Y, c = X[ok], Y[ok], c[ok].reset_index(drop=True)
st = c.station.to_numpy(); us = np.unique(st); la = c.lat.to_numpy(); doy = pd.to_datetime(c.time_utc).dt.dayofyear.to_numpy(); bt = np.random.default_rng(0).integers(0, len(us), (1000, len(us)))
key = B["station"] if "station" in B else np.round(B["lat"], 2) * 1000 + np.round(B["lon"], 2); key = np.unique(key, return_inverse=True)[1]
def pool(i):
    opp = B["lat"] * la[i] < 0; d = abs((B["doy"] - doy[i] + 182.6 + 182.6 * opp) % 365.25 - 182.6)
    k = np.flatnonzero((abs(abs(B["lat"]) - abs(la[i])) < (6 if abs(la[i]) > 12 else 12)) & (d < 30) & (B["year"] <= lim)); T = B["obs"][k][:, 2].astype(float); u, g = np.unique(key[k], return_inverse=True); n = np.bincount(g)
    m = np.stack([np.bincount(g, T[:, j]) for j in range(44)], 1) / n[:, None]; q = n[g] >= 10; f = np.sqrt(n[g] / np.maximum(n[g] - 1, 1))[:, None]; return ((T - m[g]) * f)[q]
C = {}
for i in range(len(c)):
    a = pool(i); sd = a.std(0); C[i] = (np.corrcoef(a.T), len(a))
print(which, "cases", len(c), "stations", len(us), "pool sizes 5/50/95 %", np.quantile([v[1] for v in C.values()], [.05, .5, .95]), f"{time.time() - t0:.0f} s", flush=True)
sq = lambda A, p: (lambda w, e: (e * np.maximum(w, 1e-6) ** p) @ e.T)(*np.linalg.eigh(A))
def fix(E, h):
    Z = X.copy(); lev = np.arange(44)
    for i in range(len(c)):
        x = X[i, :, 2].astype(float); m, sd = x.mean(0), x.std(0); d = (x - m) / sd; Rt = C[i][0]; e = np.linalg.eigh(Rt)[1][:, ::-1][:, :E]; p = d @ e; Cm = np.cov(p.T); Ct = e.T @ Rt @ e
        Cm = .9 * Cm + .1 * Ct; r = sq(Cm, .5); q = sq(Cm, -.5); A = q @ sq(r @ Ct @ r, .5) @ q; A = np.eye(E) + h * (A - np.eye(E)); t = d + (p @ (A - np.eye(E))) @ e.T
        Z[i, :, 2] = SS.shuffle(X[i, :, 2], t.astype(np.float32), lev)
    return Z
def crps(x, t): x = np.sort(x, 1); M = x.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1).reshape((1, M) + (1,) * (x.ndim - 2)); return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))
def es(x, t): M = x.shape[1]; return np.linalg.norm(x - t[:, None], axis=-1).mean(1) - .5 * np.mean([np.linalg.norm(x - np.roll(x, k, 1), axis=-1).mean(1) for k in range(1, M, 5)], 0)
at = lambda h: int(np.argmin(abs(H - h))); hi = [at(h) for h in (10000, 12000, 14000, 16000, 18000)]; sdv = Y.std(0); J = [(i, at(H[i] + 1000)) for i in range(44) if H[i] <= 17000]; a_, b_ = map(list, zip(*J)); al = abs(la); BL = [(0, 23.5), (23.5, 50), (50, 91)]
Mx = lambda a: a[..., 2, :]; g = lambda T: 1e3 * np.diff(T, axis=-1) / np.diff(H); up = H[:-1] >= 1000
F = {"ln p 10-18 km": lambda q: cum(Mx(q))[..., hi], "ln p 2-5 km": lambda q: cum(Mx(q))[..., [at(2000), at(5000)]], **{f"density {h} km": (lambda h: lambda q: (-cum(Mx(q))[..., at(h * 1000)] - np.log(Mx(q)[..., at(h * 1000)]))[..., None])(h) for h in (5, 10, 12, 15)}, "1 km T steps": lambda q: Mx(q)[..., b_] - Mx(q)[..., a_], "largest 1 km T rise 5-18": lambda q: (Mx(q)[..., b_] - Mx(q)[..., a_])[..., H[a_] >= 5000].max(-1)[..., None], "T(16)-T(8)": lambda q: (Mx(q)[..., at(16000)] - Mx(q)[..., at(8000)])[..., None], "coldest T": lambda q: Mx(q)[..., H >= 8000].min(-1)[..., None]}
def score(Z): r = {k: (crps(f(Z), f(Y)) / f(Y).std(0)).mean(1) for k, f in F.items()}; r["T energy"] = es(Z[:, :, 2] / sdv[2], Y[:, 2] / sdv[2]); r["u-v-T energy"] = es((Z / sdv).reshape(*Z.shape[:2], -1), (Y / sdv).reshape(len(Y), -1)); return r
def z_(Z, f): x, t = f(Z), f(Y); M = x.shape[1]; e = (t - x.mean(1)) ** 2; v = x.var(1, ddof=1) * (1 + 1 / M); return np.array([np.sqrt(e[k].mean(0) / v[k].mean(0)) for k in [(al >= l) & (al < b) for l, b in BL]])
F.update({f"T {l}-{h} km": (lambda l, h: lambda q: Mx(q)[..., (H >= 1e3 * l) & (H <= 1e3 * h)])(l, h) for l, h in ((0, 1), (1, 5), (5, 12), (12, 18))}); CAP = "c" in arms
if CAP:
    from v3_post_stack import cap_T
    if which == "b5": X[:, :, 2] = cap_T(X[:, :, 2].astype(float), H)
b0 = score(X)
def show(n, Z):
    q = z_(Z, F["ln p 10-18 km"]); print(f"== {n} {time.time() - t0:.0f} s; ln p spread check 10/12/14/16/18 km by belt", np.round(q, 2).tolist(), f"mean |1 - z| {abs(1 - q).mean():.3f}; density 5/10/12/15", np.round(np.hstack([z_(Z, F[f'density {h} km']) for h in (5, 10, 12, 15)]), 2).tolist(), f"; steeper than 9.8 K/km above 1 km {1e3 * (g(Z[:, :, 2])[..., up] < -9.8).mean():.2f} per 1000 (balloons {1e3 * (g(Y[:, 2])[..., up] < -9.8).mean():.2f})")
show("as it is", X)
for a in arms.split(","):
    Z = fix(int(a[1:].rstrip("hc")), .5 if "h" in a else 1.); assert np.array_equal(np.sort(Z, 1), np.sort(X, 1))
    if a.endswith("c"): Z[:, :, 2] = cap_T(Z[:, :, 2].astype(float), H)
    show(a, Z); r = score(Z)
    for k in r: P, Q = (np.array([v[k][st == s_].sum() for s_ in us]) for v in (r, b0)); w = 100 * (P[bt].sum(1) / Q[bt].sum(1) - 1); tr = al < 23.5; print(f"   {k:26s}{100 * (P.sum() / Q.sum() - 1):+6.2f} % [{np.quantile(w, .025):+.2f},{np.quantile(w, .975):+.2f}]   by belt", " ".join(f"{100 * (r[k][m].sum() / b0[k][m].sum() - 1):+.1f}" for m in [(al >= l) & (al < b) for l, b in BL]), flush=True)
