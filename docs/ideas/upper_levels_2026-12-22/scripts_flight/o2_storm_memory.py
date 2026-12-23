"""o1 with one more arm, "storm": calm days stay calm, rough days stay rough (volatility clustering, as in GARCH models of prices).
The size of the unpredicted part is no longer the average one: per pattern group g (wind 1-3, 4-10, 11+; T 1-3, 4+), size^2 = exp(a + b . today's sizes of all groups), a gamma regression
fitted per belt on pairs of <= 2021 (12 a station); today's sizes come from the one balloon that is there anyway.
Rule, set before the first run (after o1 failed its 5 % at 24 h, where little is left to win): storm beats uniform by >= 5 % on the mean at 12 h and >= 2 % at 24 h, no quantity worse with range above 0; and beats pattern on the mean.
Usage: o2_storm_memory.py <matrix.npz> <lag h>"""
import sys, glob; sys.path[:0] = [".", "scripts/global"]
import numpy as np, earthgram_global as EG
from pathlib import Path
from tempest.geo.holdout import locked_mask
H = np.asarray(EG.heights(), float); V = ("u", "v", "T"); D = Path(__file__).parent; M = dict(np.load(D / "m1_memory.npz")); LW = dict(np.load(D / "m3_law.npz")); MM = dict(np.load(sys.argv[1])); K = int(MM["K"]); wt = M["wt"]; B = M["belts"]; rng = np.random.default_rng(4)
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]; dz = np.gradient(H); w = 8 * np.exp(H / 14400); k5 = H <= 5000; mid = (H >= 5000) & (H <= 15000); lay = np.digitize(H, (1000, 5000, 12000))
def stat(x, x0):
    d = x - x0; e = x[:, :2, kk[1:]] - x[:, :2, kk[:-1]]; s = np.hypot(e[:, 0], e[:, 1]); f = np.hypot(d[:, 0], d[:, 1]); sp = np.hypot(x[:, 0], x[:, 1])
    return {"wind, each height": x[:, :2].reshape(len(x), -1), "T, each height": x[:, 2], "1 km wind steps": e.reshape(len(x), -1), "1 km shear, each height": s, "largest 1 km shear": s.max(1)[:, None], "top wind speed": sp.max(1)[:, None],
            "largest wind change since balloon, 0-5 km": f[:, k5].max(1)[:, None], "largest wind change since balloon, 5-15 km": f[:, mid].max(1)[:, None], "landing 5 km": (x[:, :2, k5] / w[k5] * dz[k5]).sum(2), "landing 18 km": (x[:, :2] / w * dz).sum(2)}
def crps(e, o): r = np.sort(e, 0); n = len(e); return abs(e - o).mean(0) - (r * (2 * np.arange(1, n + 1) - n - 1)[:, None]).sum(0) / n ** 2
def boot(A, B_, st):
    us = np.unique(st); p = np.array([A[st == s].sum() for s in us]); q = np.array([B_[st == s].sum() for s in us]); g = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000); r = np.percentile((g @ p) / (g @ q) * 100 - 100, [2.5, 97.5]); return f"{A.sum() / B_.sum() * 100 - 100:+6.1f} [{r[0]:+.1f},{r[1]:+.1f}]"
LAG = (int(sys.argv[2]),); AR = ("none", "uniform", "pattern", "storm"); S = {}; C = {}; Z = {}; ST = {l: [] for l in LAG}
GR = np.zeros((3, 44), int); GR[:2, 3:10] = 1; GR[:2, 10:] = 2; GR[2, :3] = 3; GR[2, 3:] = 4; GM = np.stack([GR == g for g in range(5)]); FX = {0: [], 1: [], 2: []}; FY = {0: [], 1: [], 2: []}; TODO = []
size = lambda z, s: np.array([np.mean(z[m] ** 2 / s[m]) for m in GM])
def gamma_fit(X, Y):
    A_ = np.c_[np.ones(len(X)), X]; c = np.zeros(A_.shape[1]); c[0] = np.log(Y.mean())
    for _ in range(30): m = np.exp(A_ @ c); c = c + np.linalg.solve(A_.T @ A_ + 10 * np.diag([0] + [1] * X.shape[1]), A_.T @ (Y / m - 1) - 10 * np.r_[0, c[1:]])
    return c
for f in sorted(glob.glob("data/igra_heights/*.npz")):
    d = dict(np.load(f))
    if len(d.get("time", [])) < 200: continue
    la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
    if locked_mask(np.array([la]), np.array([lo])).any(): continue
    tm = d["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]; k = (y >= 2000) & (y <= 2023)
    x = np.stack([d[v][:, ih] for v in V], 1)[k]; ok = (x > -9000).all((1, 2)); x = x[ok].astype(float) / 10; t = tm[k][ok].astype(int); y = y[k][ok]; t, i0 = np.unique(t, return_index=True); x = x[i0]; y = y[i0]; mo = t.astype("M8[h]").astype("M8[M]").astype(int) % 12; hr = t % 24; b = int(np.searchsorted(B, abs(la), "right") - 1)
    if len(t) < 200: continue
    for l in LAG:
        j = np.minimum(np.searchsorted(t, t + l), len(t) - 1); both = t[j] == t + l; i = np.concatenate([rng.permutation(np.flatnonzero(both & (y[j] <= 2021)))[:12], rng.permutation(np.flatnonzero(both & (y >= 2022) & (y[j] <= 2023)))[:6]])
        for a in i:
            near = (y <= 2021) & np.isin(mo, [(mo[a] - 1) % 12, mo[a], (mo[a] + 1) % 12]); pa = np.flatnonzero(near)
            if len(pa) < 60: continue
            p0, p1 = np.flatnonzero(near & (hr == hr[a])), np.flatnonzero(near & (hr == hr[j[a]])); m0 = m1 = x[pa].mean(0)
            if min(len(p0), len(p1)) >= 300: m0, m1 = x[p0].mean(0), x[p1].mean(0)
            x1 = x[rng.choice(pa, 100, len(pa) < 100)]; x1 = x1 - x1.mean(0) + m1; E = M["E"][b]; am = lambda z: np.einsum("mvh,vkh->mvk", z * wt, E); p, q = am(x[a][None] - m0), am(x1 - m1)
            r = np.exp(-(l / LW["tau"][b]) ** LW["p"][b]); mu, fr = r * p, np.sqrt(1 - r ** 2) * q; sc = M["sd"][b][:, :K]; F_ = lambda z: (z[:, :, :K] / sc).reshape(len(z), -1)
            mu[:, :, :K] = (F_(p) @ MM[f"A{b}_{l}"].T).reshape(1, 3, K) * sc; fr[:, :, :K] = (F_(q) @ MM[f"B{b}_{l}"].T).reshape(100, 3, K) * sc
            vf = (fr ** 2).mean(0); fz = np.log(np.clip(size(p[0], (q ** 2).mean(0)), .1, 10))
            if y[j[a]] <= 2021: FX[b].append(fz); FY[b].append(size(am(x[j[a]][None] - m1)[0] - mu[0], vf)); continue
            back = lambda z: np.einsum("mvk,vkh->mvh", z, E) / wt; g = m1 + back(mu); fh = back(fr); e = x1 - m1; sh = np.zeros((3, 44))
            for v in range(3):
                for c in range(4): sh[v, lay == c] = np.sqrt((fh[:, v, lay == c] ** 2).sum() / (e[:, v, lay == c] ** 2).sum())
            TODO.append((l, f, b, fz, x[a], x[j[a]], m1, x1, g, sh, fr, fh))
CO = {b: np.stack([gamma_fit(np.array(FX[b]), np.array(FY[b])[:, g]) for g in range(5)]) for b in range(3)}
for b in range(3): print("belt", B[b], "fit pairs", len(FX[b]), "average size^2", np.exp(CO[b][:, 0]).round(2).tolist(), "effect of today's sizes (rows: tomorrow's group):", CO[b][:, 1:].round(2).tolist())
for l, f, b, fz, xa, xb, m1, x1, g, sh, fr, fh in TODO:
    E = M["E"][b]; sc = np.exp(.5 * (CO[b][:, 0] + CO[b][:, 1:] @ fz)); fs = np.einsum("mvk,vkh->mvh", fr * sc[GR], E) / wt; T = stat(xb[None], xa); ST[l].append(f)
    for arm, X in (("none", x1), ("uniform", g + sh * (x1 - m1)), ("pattern", g + fh), ("storm", g + fs)):
        G = stat(X, xa)
        for Q in G:
            S.setdefault((l, Q, arm), []).append(crps(G[Q], T[Q][0]).mean()); u, o = np.percentile(G[Q], [5, 95], axis=0); C.setdefault((l, Q, arm), []).append(((T[Q][0] >= u) & (T[Q][0] <= o)).mean()); Z.setdefault((l, Q, arm), []).append(np.mean(G[Q]) - np.mean(T[Q]))
for l in LAG:
    st = np.array(ST[l]); me = {"uniform": [], "pattern": [], "none": []}; print(f"== balloon {l} h old: {len(st)} pairs, {len(set(st))} stations. CRPS of storm | 90 % range holds (uniform, pattern, storm) | mean error (same)")
    for Q in dict.fromkeys(k for q, k, _ in S if q == l):
        A = {a: np.array(S[l, Q, a]) for a in AR}; print(f"  {Q:42s} " + "  ".join(f"/{a} {boot(A['storm'], A[a], st)}" for a in me) + " | " + " ".join(f"{np.mean(C[l, Q, a]):.2f}" for a in AR[1:]) + " | " + " ".join(f"{np.mean(Z[l, Q, a]):+.2f}" for a in AR[1:]))
        for a in me: me[a].append(A["storm"].sum() / A[a].sum() * 100 - 100)
    print("  mean: " + " ".join(f"/{a} {np.mean(v):+.1f}" for a, v in me.items()), flush=True)
