"""Items 1, 2, 7 from balloon_pairs.npz (ERA5 and balloon at the same place and hour), rows <= 2021 only:
year range of the file; corr(ERA5 anomaly, departure); sd ratio of ERA5 + random departure to the balloon; how much a climatology that
contains the scored year (weight 1/33) lowers the squared error (leak size); and the tropical low-level T prize on b5."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd
from tempest.generator.train import _load
from tempest.geo import global_store as gs
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS); d = _load("data/train/balloon_pairs.npz"); pts = gs.points()
t = np.asarray(d["time"]); yr = t.astype("datetime64[Y]").astype(int) + 1970; mo = t.astype("datetime64[M]").astype(int) % 12
print("rows per year:", dict(zip(*[a.tolist() for a in np.unique(yr, return_counts=True)])))
ok = np.flatnonzero(yr <= 2021); print(f"share of rows after 2021: {(yr > 2021).mean():.3f}, after 2023: {(yr > 2023).mean():.3f}")
hs = [10, 100, 200, 500, 1000, 3000, 5000, 10000, 13000, 14500, 16000, 17500, 18000]; ix = np.array([int(np.argmin(abs(H - h))) for h in hs])
E, O = [], []
for i in range(0, len(ok), 20000):
    r = ok[i:i + 20000]; E.append(np.array(d["era"][r[0]:r[-1] + 1][r - r[0]][:, :3][:, :, ix])); O.append(np.array(d["obs"][r[0]:r[-1] + 1][r - r[0]][:, :3][:, :, ix]))
E, O = np.concatenate(E), np.concatenate(O); p = np.asarray(d["point"])[ok]; y = yr[ok]; m = mo[ok]; tt = t[ok]
lat = np.asarray(pts["lat"])[p]; Z = {"tropics": abs(lat) < 23.5, "mid": (abs(lat) >= 23.5) & (abs(lat) < 60), "polar": abs(lat) >= 60}
D = O - E
for v, c in enumerate((30, 30, 15)): D[:, v][abs(D[:, v]) > c] = np.nan
g = p.astype(np.int64) * 12 + m; u, gi = np.unique(g, return_inverse=True)
def anom(x):
    k = np.isfinite(x); n = np.bincount(gi, k, len(u)); s = np.bincount(gi, np.where(k, x, 0), len(u)); return np.where(n[gi] >= 20, x - (s / np.maximum(n, 1))[gi], np.nan)
print("\ncorr(ERA5 anomaly, departure anomaly), station x month means removed | sd(ERA5 + independent departure) / sd(balloon) | regression slope")
print("height   " + " ".join(f"{H[i]:7.0f}" for i in ix))
for v, nm in enumerate("uvT"):
    for zn, z in Z.items():
        a, b, c = [], [], []
        for j in range(len(ix)):
            e, q = anom(np.where(np.isfinite(D[:, v, j]), E[:, v, j], np.nan)), anom(D[:, v, j]); k = z & np.isfinite(e) & np.isfinite(q); e, q = e[k], q[k]
            a.append((e * q).mean() / e.std() / q.std()); b.append(np.sqrt(e.var() + q.var()) / (e + q).std()); c.append((e * q).mean() / e.var())
        for lab, w in (("corr", a), ("ratio", b), ("slope", c)): print(f"{nm} {zn:8s}{lab:6s}" + " ".join(f"{x:7.2f}" for x in w))
print("\nleak size: % of the squared error about climatology removed when 1 of 33 fitted years is the scored year (upper bound: no EOF cut); CRPS effect is about half")
doy = (tt.astype("datetime64[D]") - tt.astype("datetime64[Y]")).astype(int) / 365.25 * 2 * np.pi
B = np.stack([np.ones(len(doy)), np.cos(doy), np.sin(doy), np.cos(2 * doy), np.sin(2 * doy)], 1); half = np.random.default_rng(0).random(len(p)) < .5
res = {}
o = np.lexsort((y, p)); cut = np.flatnonzero(np.diff(p[o])) + 1
for idx in np.split(o, cut):
    if len(idx) < 300: continue
    zn = next(k for k in Z if Z[k][idx[0]]); X = B[idx]; Y = E[idx][:, :, [0, 3, 5, 7, 10]].reshape(len(idx), -1); hf, yy = half[idx], y[idx]
    if not np.isfinite(Y).all(): continue
    G, R = X.T @ X, X.T @ Y
    for a in np.unique(yy):
        q = yy == a; f, s = q & hf, q & ~hf
        if f.sum() < 5 or s.sum() < 5: continue
        XA = G - X[q].T @ X[q]; bA = np.linalg.solve(XA, R - X[q].T @ Y[q]); r = Y - X @ bA
        n = (len(idx) - q.sum()) / (len(np.unique(yy)) - 1); w = 1 / 33.
        bs = np.linalg.solve(XA / XA[0, 0], X[f].T @ r[f] / f.sum())   # influence of the year on the pooled fit, unit weight
        e = r[s]; sh = w * (X[s] @ bs); res.setdefault(zn, []).append(np.stack([(e ** 2).sum(0), ((e - sh) ** 2).sum(0), (sh ** 2).sum(0), np.full(e.shape[1], len(e))]))
for zn, L in res.items():
    L = np.array(L); gain = 1 - L[:, 1].sum(0) / L[:, 0].sum(0); bt = []
    for b in range(200): w = np.random.default_rng(b).integers(0, len(L), len(L)); bt.append(1 - L[w, 1].sum(0) / L[w, 0].sum(0))
    print(f"{zn:8s} heights 10/500/3000/10000/16000 " + " | ".join(f"{nm} " + " ".join(f"{100 * x:.2f}" for x in gain.reshape(3, -1)[i]) for i, nm in enumerate("uvT")), "| max 97.5 % bound", f"{100 * np.percentile(bt, 97.5, 0).max():.2f}")

print("\nb5 tropics T: departure variance needed for ratio 1, and the prize of shrinking the members about their mean (factor per level from the other years)")
import earthgram_global as EG
K = "data/kit/rebuild/"; c = pd.read_csv(K + "b5_cases.csv"); assert c.year.max() <= 2021
T = np.load(K + "b5_lr4nf4k_msw3a.npz")["T"].astype(float); Y = np.load(K + "b5_truth.npz")["T"].astype(float); trop = (c.lat.abs() < 23.5).to_numpy(); st, cy = c.station.to_numpy(), c.year.to_numpy()
HH = EG.heights(); dep = {10: 1.92, 100: 1.82, 200: 1.74, 500: 1.54, 1000: 1.35}   # sd of the drawn recipe departure, v1_targets.log
def vr(q, l): e = T[q][..., l]; return e.var(1, ddof=1).mean(), ((e.mean(1) - Y[q][:, l]) ** 2)[np.isfinite(Y[q][:, l])].mean()
for h, s in dep.items():
    l = int(np.argmin(abs(HH - h))); V, M = vr(trop, l); add = .7 * s * s; print(f"  {h:5d} m: member var {V:.2f}, mse {M:.2f}, departure var {add:.2f}; ratio without any departure {np.sqrt(max(V - add, 0) * 1.01 / M):.2f}; sd factor for ratio 1: {np.sqrt(max(0, 1 - (V - M / 1.01) / add)):.2f}")
lv = np.flatnonzero(HH <= 1000); S = T.copy()
for a in np.unique(cy):
    for l in lv: V, M = vr(trop & (cy != a), l); q = trop & (cy == a); mm = T[q][..., l].mean(1, keepdims=True); S[np.ix_(q, range(T.shape[1]), [l])] = (mm + np.sqrt(M / V) * (T[q][..., l] - mm))[..., None]
f = lambda A: np.stack([EG.crps(A[trop][..., l][..., None], Y[trop][:, l][:, None])[:, 0] for l in lv], 1)
a, b = f(S), f(T)
for l in range(len(lv)): q = EG.boot(a[:, l] - b[:, l], st[trop], np.random.default_rng(3)); print(f"  {HH[lv[l]]:5.0f} m CRPS " + "{:+.1%} [{:+.1%}, {:+.1%}]".format(*(x / np.nanmean(b[:, l]) for x in q)))
q = EG.boot(np.nanmean(a - b, 1), st[trop], np.random.default_rng(3)); print("  0-1 km mean " + "{:+.1%} [{:+.1%}, {:+.1%}]".format(*(x / np.nanmean(b) for x in q)))
