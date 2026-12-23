"""Does the interim re-ordering of the default 0-18 km model (s1.189b: members dealt by rank after 100 real balloons, all heights, u v T) shrink steps where the members spread less than the balloons, as the recipe's own step did (j2)? And does shrinking the leading patterns of the templates to the members' spread repair it?
Arms: none; now = s1.189b; rc<E> = templates with their E leading 0-18 km patterns (per variable, from 2,000 bank balloons of the same latitude band and season) shrunk to the members' spread, fine structure at full size.
Rule, set before the first run (dev 2022-23, station never its own template): an rc arm replaces s1.189b if largest 1 km wind change 0-18 km and the largest 500 m change 0-5 km are better than `now`, both ranges below 0, and T step score, landing 5 / 18 km and top wind are not worse by > .3 % with range above 0. Choice of E = the best mean of the two on stations of even index; the verdict is on the odd ones."""
import sys, time; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG, v3_simschaake as SS
from tempest.output import global_reorder as GR
from tempest.output import member_snap as MS
bankf, *arms = sys.argv[1:]; t0 = time.time(); H = np.asarray(EG.heights(), float); lev = np.arange(44); L = EG
c, y, m, _ = RB.load(); V = ("u", "v", "T")
sel = c.year.isin([2022, 2023]).to_numpy() & np.all([np.isfinite(y[v]).all(1) & np.isfinite(m[v]).all((1, 2)) for v in V], 0)
X = np.stack([m[v][sel] for v in V], 2).astype(np.float32); Y = np.stack([y[v][sel] for v in V], 1).astype(float); c = c[sel].reset_index(drop=True)
G = GR.load_bank(sys.argv[1]); B = MS.load_bank("data/kit/v3/s1191/snap_bank.npz"); la = c.lat.to_numpy(); st = c.station.to_numpy(); us = np.unique(st)
doy = pd.to_datetime(c.time_utc).dt.dayofyear.to_numpy(); arms = arms[0].split(","); rng = np.random.default_rng(0)
def near(q, s):
    f = (G["feat"] - G["mu"]) / G["sd"]; d = ((f - (q.mean(0).ravel() - G["mu"]) / G["sd"]) ** 2).sum(1); d[G["station"] == s] = np.inf; return np.argsort(d, kind="stable")[:len(q)]
def pick(a, d):
    dd = abs((B["doy"] - d + 182.6) % 365.25 - 182.6); k = np.flatnonzero((abs(B["lat"] - a) < 6) & (dd < 30) & (B["year"] <= 2021)); return B["obs"][np.sort(rng.choice(k, min(2000, len(k)), False))].astype(float)
def rc(t, x, b, E):
    t = t.copy()
    for q in range(3):
        s = b[:, q].std(0); a = (b[:, q] - b[:, q].mean(0)) / s; e = np.linalg.eigh(a.T @ a)[1][:, ::-1][:, :E]; d = t[:, q] - t[:, q].mean(0); pt, px = (d / s) @ e, ((x[:, q] - x[:, q].mean(0)) / s) @ e
        t[:, q] = t[:, q].mean(0) + d + ((pt * (np.minimum(px.std(0) / pt.std(0), 1) - 1)) @ e.T) * s
    return t
def arm(a):
    if a == "none": return X
    Z = X.copy()
    for i, x in enumerate(X):
        k = near(x.astype(float), st[i]); t = np.stack([G["t_" + v][k] for v in V], 1)
        if a != "now": t = rc(t, x.astype(float), pick(la[i], doy[i]), int(a[2:]))
        for q in range(3): Z[i, :, q] = SS.shuffle(x[:, q], t[:, q], lev)
    return Z
def crps(x, t):
    x = np.sort(x, 1); M = x.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1).reshape((1, M) + (1,) * (x.ndim - 2)); return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))
def es(x, t): M = x.shape[1]; return np.linalg.norm(x - t[:, None], axis=-1).mean(1) - .5 * np.mean([np.linalg.norm(x - np.roll(x, k, 1), axis=-1).mean(1) for k in range(1, M)], 0)
def pairs(d, a, b): return map(np.array, zip(*[(i, j) for i in range(44) for j in [int(np.argmin(abs(H - H[i] - d)))] if abs(H[j] - H[i] - d) < .1 * d and H[i] >= a and H[j] <= b]))
def dw(q, d, a, b): i, j = pairs(d, a, b); return np.hypot(q[..., 0, j] - q[..., 0, i], q[..., 1, j] - q[..., 1, i])
def dT(q, d, a, b): i, j = pairs(d, a, b); return q[..., 2, j] - q[..., 2, i]
wl = np.gradient(H) / (8 * np.exp(H / 14400.)) / 1e3
F = {"1 km shear 0-18": lambda q: dw(q, 1000, 0, 18001).max(-1), "500 m shear 0-5": lambda q: dw(q, 500, 0, 5000).max(-1), "1 km shear 12-18": lambda q: dw(q, 1000, 12000, 18001).max(-1), "top wind": lambda q: np.hypot(q[..., 0, :], q[..., 1, :]).max(-1), "strongest 1 km T rise": lambda q: dT(q, 1000, 0, 18001).max(-1), "strongest 1 km T fall": lambda q: dT(q, 1000, 0, 18001).min(-1)}
def score(Z):
    r = {k: crps(f(Z), f(Y)) for k, f in F.items()}; r["T step 1 km"] = crps(dT(Z, 1000, 0, 18001), dT(Y, 1000, 0, 18001)).mean(1)
    for t in (5000, 18000): w = H <= t; r[f"landing {t // 1000} km"] = es((Z[:, :, :2][..., w] * wl[w]).sum(-1), (Y[:, :2][..., w] * wl[w]).sum(-1))
    return r
def rel(a, b, ss, n=2000):
    A = np.array([a[st == s].sum() for s in ss]); C = np.array([b[st == s].sum() for s in ss]); w = np.random.default_rng(1).integers(0, len(ss), (n, len(ss))); q = np.quantile(A[w].sum(1) / C[w].sum(1), (.025, .975)); return "%+6.1f [%+.1f,%+.1f]" % tuple(100 * (v - 1) for v in (A.sum() / C.sum(), *q))
bins = ((0, 2500), (1500, 5000), (5000, 9000), (9000, 12000), (12000, 15000), (15000, 18001)); ref = None; print("cases", len(c), "stations", len(us), flush=True)
for a in ["now"] + [q for q in arms if q != "now"]:
    Z = arm(a); r = score(Z); print(f"== {a}  {time.time() - t0:.0f} s; value sets kept {np.allclose(np.sort(Z, 1), np.sort(X, 1))}")
    print("  squared 1 km steps, members / balloons; columns", " ".join(f"{p // 1000}-{q // 1000}" for p, q in bins))
    for lo, hi in ((0, 23), (23, 35), (35, 50), (50, 90)):
        s = (abs(la) >= lo) & (abs(la) < hi); print(f"   {lo:2d}-{hi:2d} wind", " ".join("%.2f" % ((dw(Z[s], 1000, p, q) ** 2).mean() / (dw(Y[s], 1000, p, q) ** 2).mean()) for p, q in bins), "  T (variance)", " ".join("%.2f" % (dT(Z[s], 1000, p, q).var(1).mean() / ((dT(Y[s], 1000, p, q) - dT(Z[s], 1000, p, q).mean(1)) ** 2).mean()) for p, q in bins))
    if ref is None: ref = r
    else:
        for k in r: print(f"  {k:22s} vs now, all {rel(r[k], ref[k], us)}   even {rel(r[k], ref[k], us[::2])}   odd {rel(r[k], ref[k], us[1::2])}")
    sys.stdout.flush()
