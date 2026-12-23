"""Wind on launch day given one balloon l hours earlier: how certain may the update be about small features?
Same best guess in all updated arms (whole-profile memory matrix, <= 2021); they differ only in the spread that is left:
 uniform = every departure from the mean shrunk by one factor per layer and variable (the form of the draft observe_profile, dr.31);
 pattern = what the memory matrix leaves: large patterns shrink much, small ones hardly.
 none = members without the balloon. frozen = the balloon itself as the answer (one profile, so its CRPS is the plain miss).
Members: 100 of the station's own balloons of <= 2021 (month +- 1), centred as in m5; judge: second balloons of 2022-23, unlocked stations, 6 pairs a station.
Rule, set before the first run: pattern beats uniform by >= 5 % on the mean of the listed quantities at 12 and at 24 h, no quantity worse with range above 0.
Usage: o1_day_of_launch.py <matrix.npz>"""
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
LAG = (12, 24, 48); AR = ("none", "frozen", "uniform", "pattern"); S = {}; C = {}; Z = {}; ST = {l: [] for l in LAG}
for f in sorted(glob.glob("data/igra_heights/*.npz")):
    d = dict(np.load(f))
    if len(d.get("time", [])) < 200: continue
    la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
    if locked_mask(np.array([la]), np.array([lo])).any(): continue
    tm = d["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]; k = (y >= 2000) & (y <= 2023)
    x = np.stack([d[v][:, ih] for v in V], 1)[k]; ok = (x > -9000).all((1, 2)); x = x[ok].astype(float) / 10; t = tm[k][ok].astype(int); y = y[k][ok]; t, i0 = np.unique(t, return_index=True); x = x[i0]; y = y[i0]; mo = t.astype("M8[h]").astype("M8[M]").astype(int) % 12; hr = t % 24; b = int(np.searchsorted(B, abs(la), "right") - 1)
    if len(t) < 200: continue
    for l in LAG:
        j = np.minimum(np.searchsorted(t, t + l), len(t) - 1); i = np.flatnonzero((t[j] == t + l) & (y >= 2022) & (y[j] <= 2023)); i = rng.permutation(i)[:6]
        for a in i:
            near = (y <= 2021) & np.isin(mo, [(mo[a] - 1) % 12, mo[a], (mo[a] + 1) % 12]); pa = np.flatnonzero(near)
            if len(pa) < 60: continue
            p0, p1 = np.flatnonzero(near & (hr == hr[a])), np.flatnonzero(near & (hr == hr[j[a]])); m0 = m1 = x[pa].mean(0)
            if min(len(p0), len(p1)) >= 300: m0, m1 = x[p0].mean(0), x[p1].mean(0)
            x1 = x[rng.choice(pa, 100, len(pa) < 100)]; x1 = x1 - x1.mean(0) + m1; E = M["E"][b]; am = lambda z: np.einsum("mvh,vkh->mvk", z * wt, E); p, q = am(x[a][None] - m0), am(x1 - m1)
            r = np.exp(-(l / LW["tau"][b]) ** LW["p"][b]); mu, fr = r * p, np.sqrt(1 - r ** 2) * q; sc = M["sd"][b][:, :K]; F_ = lambda z: (z[:, :, :K] / sc).reshape(len(z), -1)
            mu[:, :, :K] = (F_(p) @ MM[f"A{b}_{l}"].T).reshape(1, 3, K) * sc; fr[:, :, :K] = (F_(q) @ MM[f"B{b}_{l}"].T).reshape(100, 3, K) * sc
            back = lambda z: np.einsum("mvk,vkh->mvh", z, E) / wt; g = m1 + back(mu); fh = back(fr); e = x1 - m1; sh = np.zeros((3, 44))
            for v in range(3):
                for c in range(4): sh[v, lay == c] = np.sqrt((fh[:, v, lay == c] ** 2).sum() / (e[:, v, lay == c] ** 2).sum())
            T = stat(x[j[a]][None], x[a]); ST[l].append(f)
            for arm, X in (("none", x1), ("frozen", x[a][None]), ("uniform", g + sh * e), ("pattern", g + fh)):
                G = stat(X, x[a])
                for Q in G:
                    S.setdefault((l, Q, arm), []).append(crps(G[Q], T[Q][0]).mean()); u, o = np.percentile(G[Q], [5, 95], axis=0); C.setdefault((l, Q, arm), []).append(((T[Q][0] >= u) & (T[Q][0] <= o)).mean())
                    Z.setdefault((l, Q, arm), []).append(np.mean(G[Q]) - np.mean(T[Q]))
for l in LAG:
    st = np.array(ST[l]); me = []; mn = []; print(f"== balloon {l} h old: {len(st)} pairs, {len(set(st))} stations. CRPS | 90 % range holds (none, uniform, pattern) | mean error (uniform, pattern)")
    for Q in dict.fromkeys(k for q, k, _ in S if q == l):
        A = {a: np.array(S[l, Q, a]) for a in AR}; me.append(A["pattern"].sum() / A["uniform"].sum() * 100 - 100); mn.append(A["pattern"].sum() / A["none"].sum() * 100 - 100)
        print(f"  {Q:42s} pattern/uniform {boot(A['pattern'], A['uniform'], st)}  pattern/none {boot(A['pattern'], A['none'], st)}  frozen/none {A['frozen'].sum() / A['none'].sum() * 100 - 100:+.0f} | " + " ".join(f"{np.mean(C[l, Q, a]):.2f}" for a in ("none", "uniform", "pattern")) + " | " + " ".join(f"{np.mean(Z[l, Q, a]):+.2f}" for a in ("uniform", "pattern")))
    print(f"  mean pattern/uniform {np.mean(me):+.1f}, pattern/none {np.mean(mn):+.1f}", flush=True)
