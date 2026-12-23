"""T1: which extra facts constrain 18-80 km beyond what the chain knows? (ideas 1, 2, 3, 5)
PASS RULE (written before the first run): fit 1991-2014, judge 2015-2021. An information set passes if its CRPS is at least 5 % below set
"own" in at least two of the four height bands for T or for u (area mean), with the whole 95 % interval (blocks of whole years) below 0.
2022-23 (DEV) is printed, not used. Then it must also hold on MLS temperature (w3). KILL: under 2 % in all bands.
Sets, all linear ridge per latitude and 3-month season with a constant sd (the same recipe for all, so only the information differs):
 clim   place + season (3 harmonics); own = chain's information: own u, v, T at 15.6, 17.1, 18.2 km + QBO 30 and 50 hPa now
 ring   own + zonal mean and waves 1-3 (turned to the local longitude) of T and v at 15.6 and 18.2 km, same latitude
 push   own + eddy heat flux at 15.6 km, 45-75 deg, both hemispheres, days 0, 5-10, 15-25, 30-45 ago
 num1   own + one number per hemisphere: zonal wind at 60 deg, 11 hPa, today
 late10 / late5  own + state 10 / 5 days ago at the target height: zonal mean T, u and waves 1-2 of T and u, + local T, u, v
 lateonly10  late10 without own (no input from below 18 km today)"""
import sys, numpy as np
D = sys.argv[1]; LAST = int(sys.argv[2]) if len(sys.argv) > 2 else 2023
yrs = range(1991, LAST + 1)
Z = [np.load(f"{D}/e5_{y}.npz") for y in yrs]
X = np.concatenate([z["X"] for z in Z]); date = np.concatenate([z["date"] for z in Z]); lat = Z[0]["lat"]; lon = Z[0]["lon"]
t = np.array([np.datetime64(f"{d//10000}-{d//100%100:02d}-{d%100:02d}") for d in date]); yr = date // 10000; mo = date // 100 % 100
doy = (t - t.astype("datetime64[Y]")).astype(int); n = len(t)
ZKM = np.array([15.6, 17.1, 18.2, 20.2, 24.1, 27.5, 32.5, 35, 38.8, 43.3, 48.6, 53.5, 57.1, 61.2, 65.9, 68.4, 71.2, 74.1])
tr = yr <= 2014; te = (yr >= 2015) & (yr <= 2021); dv = yr >= 2022
def lagidx(k):
    """row of the day k days back (within 2 days; month ends make steps of 5-6 days), else -1"""
    w = t - np.timedelta64(k, "D"); i = np.clip(np.searchsorted(t, w), 1, n - 1); i = np.where(abs(t[i] - w) <= abs(t[i - 1] - w), i, i - 1)
    return np.where((abs(t[i] - w) <= np.timedelta64(2, "D")) & (i < np.arange(n)), i, -1)
q = np.load("data/kit/v3/indices/qbo_f107_to2023.npz"); qi = {int(a): i for i, a in enumerate(q["ym"])}
qb = np.array([[q["u30"][qi[y * 12 + m - 1]], q["u50"][qi[y * 12 + m - 1]]] for y, m in zip(yr, mo)]) / 20
H = np.column_stack([np.ones(n)] + [f(2 * np.pi * k * doy / 365.25) for k in (1, 2, 3) for f in (np.sin, np.cos)])
P = np.linalg.pinv(H[tr])
def anom(j):
    a = X[:, :, :, j].astype(np.float32); return (a.reshape(n, -1) - H @ (P @ a[tr].reshape(tr.sum(), -1))).reshape(a.shape).astype(np.float32)   # (n, 3, lev, lon)
E = np.exp(-1j * np.outer(np.radians(lon), [1, 2, 3])) / len(lon) * 2
rot = np.exp(1j * np.outer(np.radians(lon), [1, 2, 3]))
def wav(a, ks): c = a @ E[:, :ks]; w = c[:, None] * rot[None, :, :ks]; return np.concatenate([w.real, w.imag], -1)      # (n, lon, 2 ks)
def zm(a): return np.repeat(a.mean(-1)[:, None, None], len(lon), 1)
# hemisphere numbers
def season_out(s): return s - H @ (P @ s[tr])
hf = []; n1 = []
for sg in (1, -1):
    J = [j for j in range(len(lat)) if 45 <= sg * lat[j] <= 75]; w = np.cos(np.radians(lat[J])); s = 0
    for j, wj in zip(J, w):
        T, v = X[:, 0, 0, j].astype(float), X[:, 2, 0, j].astype(float); s = s + wj * ((T - T.mean(1, keepdims=True)) * (v - v.mean(1, keepdims=True))).mean(1)
    hf.append(season_out(s / w.sum() * sg)); j = int(np.argmin(abs(lat - sg * 60))); n1.append(season_out(X[:, 1, 29 - 23, j].astype(float).mean(1)))
hf, n1 = np.array(hf).T, np.array(n1).T
def back(s, ks):
    L = np.array([lagidx(k) for k in ks]); return np.where((L >= 0).all(0)[:, None], np.mean([s[l] for l in L], 0), np.nan)
push = np.concatenate([hf, back(hf, (5, 10)), back(hf, (15, 20, 25)), back(hf, (30, 35, 40, 45))], 1)
ok = np.isfinite(push).all(1) & (lagidx(10) >= 0) & (lagidx(5) >= 0) & np.isfinite(qb).all(1)
from math import pi
from scipy.special import erf
def crps(e, s): z = e / s; return s * (z * erf(z / 2 ** .5) + 2 * np.exp(-z * z / 2) / (2 * pi) ** .5 - pi ** -.5)
SETS = ["clim", "own", "ring", "push", "num1", "ring+push+num1", "late10", "late5", "lateonly10", "all10"]
K = np.arange(3, 18); S = np.full((len(SETS), n, 3, len(K), len(lat)), np.nan, np.float32); SEA = {1: 0, 2: 0, 12: 0, 3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 3, 10: 3, 11: 3}; sea = np.array([SEA[m] for m in mo])
rep = lambda s: np.repeat(np.asarray(s, np.float32)[:, None], len(lon), 1)
def ridge(F, Y, m, lam=0.02):
    """fit on rows m, return predictions for all rows and sd of the training residual"""
    f = F[m].reshape(-1, F.shape[-1]).astype(np.float64); y = Y[m].reshape(-1, Y.shape[-1]).astype(np.float64); mu, sd = f.mean(0), f.std(0) + 1e-6; f = (f - mu) / sd; ym = y.mean(0)
    b = np.linalg.solve(f.T @ f + lam * len(f) * np.eye(f.shape[1]), f.T @ (y - ym)); p = ((F - mu) / sd) @ b + ym
    return p, (y - ym - f @ b).std(0)
for j in range(len(lat)):
    a = anom(j); l10, l5 = lagidx(10), lagidx(5)
    own = np.concatenate([a[:, :, :3].transpose(0, 3, 1, 2).reshape(n, len(lon), 9), rep(qb)], -1)
    ring = np.concatenate([zm(a[:, 0, 0]), zm(a[:, 0, 2]), zm(a[:, 1, 0]), zm(a[:, 1, 2]), wav(a[:, 0, 0], 3), wav(a[:, 0, 2], 3), wav(a[:, 2, 0], 3), wav(a[:, 2, 2], 3)], -1)
    def late(l, k):
        b = a[l][:, :, k]; k2 = max(k - 2, 3); b2 = a[l][:, :, k2]
        return np.concatenate([zm(b[:, 0]), zm(b[:, 1]), zm(b2[:, 0]), zm(b2[:, 1]), wav(b[:, 0], 2), wav(b[:, 1], 2), b.transpose(0, 2, 1)], -1)
    base = {"clim": None, "own": own, "ring": np.concatenate([own, ring], -1), "push": np.concatenate([own, rep(push)], -1), "num1": np.concatenate([own, rep(n1)], -1)}
    base["ring+push+num1"] = np.concatenate([base["ring"], rep(push), rep(n1)], -1)
    for s in range(4):
        m = tr & ok & (sea == s); r = np.flatnonzero(ok & ~tr & (sea == s))
        for i, nm in enumerate(SETS):
            kk = [None] if nm in base else range(len(K))
            for kx in kk:
                Ks = K if kx is None else K[kx:kx + 1]; Y = a[:, :, Ks].transpose(0, 3, 1, 2).reshape(n, len(lon), -1)
                if nm == "clim": p, sd = np.zeros((1, 1, 1)), Y[m].std((0, 1))
                else:
                    F = base[nm] if kx is None else late(l5 if nm == "late5" else l10, Ks[0]) if nm == "lateonly10" else np.concatenate([own if nm != "all10" else base["ring+push+num1"], late(l5 if nm == "late5" else l10, Ks[0])], -1)
                    p, sd = ridge(F[np.r_[np.flatnonzero(m), r]], Y[np.r_[np.flatnonzero(m), r]], np.arange(m.sum()))
                    p = p[m.sum():]
                c = crps(Y[r] - p, sd).mean(1).reshape(len(r), 3, len(Ks)); S[i, r, :, (0 if kx is None else kx):(len(K) if kx is None else kx + 1), j] = c
    print("lat", lat[j], flush=True)
np.savez(f"{D}/w2_scores.npz", S=S, date=date, lat=lat, z=ZKM[K], sets=SETS)
W = np.cos(np.radians(lat)); BZ = [(18.5, 34), (34, 50), (50, 65), (65, 75)]; R = np.random.default_rng(0)
AR = {"globe": abs(lat) < 91, "tropics": abs(lat) < 20, "mid": (abs(lat) > 20) & (abs(lat) < 50), "polar": abs(lat) > 50}
for per, mk in (("2015-21", te), ("DEV 22-23 (look)", dv)):
    for ar, la in AR.items():
        print(f"\n== {per} {ar}: CRPS change against 'own', % [95 % over years]; first line: absolute CRPS of own")
        for v, vn in enumerate("TuV".replace("V", "v")):
            for i, nm in enumerate(SETS):
                o = []
                for z0, z1 in BZ:
                    kz = (ZKM[K] > z0) & (ZKM[K] <= z1); g = lambda i: np.nansum(np.nanmean(S[i][:, v][:, kz], 1)[:, la] * W[la], 1) / W[la].sum()
                    A, B = g(i)[mk & ok], g(1)[mk & ok]; yy = yr[mk & ok]; u = np.unique(yy)
                    Ay, By = np.array([[A[yy == q_].sum(), B[yy == q_].sum()] for q_ in u]).T; ii = R.integers(0, len(u), (1000, len(u))); bs = Ay[ii].sum(1) / By[ii].sum(1) - 1
                    o.append(f"{B.mean():6.2f}                " if nm == "own" else f"{100*(A.sum()/B.sum()-1):+6.1f} [{100*np.percentile(bs,2.5):+5.1f},{100*np.percentile(bs,97.5):+5.1f}]")
                print(f"  {vn} {nm:15s}" + " | ".join(o))
