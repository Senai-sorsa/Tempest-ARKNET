"""Serving form of s1.199 for a whole track: 6 anchors 200 km apart (1000 km eastward from an unlocked station, a date of 2022-23), real tool.
Joint draw: each anchor's own independent members (own seed) w_b; per pattern k the anchors are tied by R_k = exp(-(d / L_k)^p_k), z_a = sum_b root(R_k)[a, b] w_b (symmetric root), then every anchor's own values dealt in that order. No balloon needed: checks on members only.
Half way between anchors: finished = vp_blend of the two finished profiles (what Corridor._column does); pattern = the same blend on pattern amplitudes, each pattern brought back to its spread.
Rules, set before the first run: (1) likeness of patterns between anchors 200, 600 and 1000 km apart within .05 of the law on average (patterns 1, 8, 15); (2) rms change of correlations inside a column <= 1.1 x that of another seed, at all anchors; (3) half way: 1 km wind steps >= .95 of the anchors' (finished expected to fail, pattern to pass), wind and T spread at each height .95-1.05; (4) coupling half way also <= 1.1 x another seed's.
Usage: n4_track.py <tracks>"""
import sys, glob, time; sys.path[:0] = [".", "scripts/global"]
import numpy as np, earthgram_global as EG
from pathlib import Path
from tempest.geo.holdout import locked_mask
from tempest.profiles.vp_kriging import vp_blend
from tempest_arknet.corridor import Corridor
H = np.asarray(EG.heights(), float); LW = dict(np.load(Path(__file__).with_name("n1_law.npz"))); wt = LW["wt"]; B = LW["belts"]; rng = np.random.default_rng(21); n = 100; K = 6; o4 = np.ones(44); P = []
for f in sorted(glob.glob("data/igra_heights/*.npz")):
    d = np.load(f)
    if "lat" not in d.files or not np.size(d["lat"]): continue
    la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
    if abs(la) < 75 and not locked_mask(np.array([la]), np.array([lo])).any(): P.append((la, lo))
P = [P[i] for i in rng.permutation(len(P))[:int(sys.argv[1])]]
g = lambda o: np.stack([o["u"], o["v"], o["temp"]], -2).astype(float); kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]
co = [int(np.argmin(abs(H - h))) for h in (500, 1500, 3000, 5000, 8000, 11000, 14000, 17000)]; cc = lambda x: np.corrcoef(x[:, :, co].reshape(n, -1).T)[np.triu_indices(24, 1)]; stp = lambda x: (x[:, :2, kk[1:]] - x[:, :2, kk[:-1]]).std(0).mean(); sp = lambda x: x.std(0)
off = 200. * abs(np.arange(K)[:, None] - np.arange(K)); LK = {a: [] for a in ("tool", "joint")}; LT = []; CP = {}; ST = {}; SP = {}; t0 = time.time(); ex = []
add = lambda D, k, v: D.setdefault(k, []).append(v)
for la, lo in P:
    when = str(np.datetime64("2022-01-01T00") + np.timedelta64(int(rng.integers(0, 1460)) * 12, "h")) + ":00"; lon = (lo + np.arange(K) * 200 / (111.19 * np.cos(np.radians(la))) + 180) % 360 - 180
    # heights above each anchor's own ground: first ask the ground, then the column
    def col(j, seed):
        c = Corridor(np.array([la]), np.array([lon[j]]), np.array([8000.]), np.zeros(1), when, tz="UTC", n=n, seed=seed, top_m=24000.); gm = float(c.ground[0]); i = (gm + H - c.Z[0]) / (c.Z[1] - c.Z[0]); k = np.floor(i).astype(int); f_ = i - k; x = c.wcols[0, 0][[5, 6, 0]]; return (x[:, :, k] * (1 - f_) + x[:, :, k + 1] * f_).transpose(1, 0, 2)
    try: X = np.stack([col(j, 100 + j) for j in range(K)]); X2 = np.stack([col(j, 200 + j) for j in range(K)])
    except Exception as e: print("skip", type(e).__name__, str(e)[:90]); continue
    if not np.isfinite(X).all() or not np.isfinite(X2).all(): print("skip: not finite"); continue
    b = int(np.searchsorted(B, abs(la), "right") - 1); E = LW["E"][b]; am = lambda x: np.einsum("mvh,vkh->mvk", (x - x.mean(0)) * wt, E); W = np.stack([am(x) for x in X])
    R = np.exp(-(off[:, :, None, None] / LW["L"][b]) ** LW["p"][b]); ev, V = np.linalg.eigh(R.transpose(2, 3, 0, 1)); root = np.einsum("vkai,vki,vkbi->vkab", V, np.sqrt(np.maximum(ev, 0)), V); Y = np.einsum("vkab,bmvk->amvk", root, W)
    O = np.stack([np.take_along_axis(np.sort(X[a], 0), np.einsum("mvk,vkh->mvh", Y[a], E).argsort(0).argsort(0), 0) for a in range(K)]); Q = np.stack([am(o) for o in O])
    r = lambda i, j: np.array([[np.corrcoef(Q[i][:, v, k], Q[j][:, v, k])[0, 1] for k in (0, 7, 14)] for v in range(3)])
    LK["joint"].append([np.mean([r(i, i + s) for i in range(K - s)], 0) for s in (1, 3, 5)]); LT.append([R[0, s][:, [0, 7, 14]] for s in (1, 3, 5)])
    for a in range(K): c0 = cc(X[a]); add(CP, "anchor seed", ((cc(X2[a]) - c0) ** 2).mean()); add(CP, "anchor joint", ((cc(O[a]) - c0) ** 2).mean())
    for a in range(K - 1):
        fl = lambda z: z.reshape(2, n, -1); h5 = np.array([.5, .5]); fin = vp_blend(fl(O[a:a + 2]), h5).reshape(n, 3, 44)
        mu = O[a:a + 2].mean((0, 1)); pt = mu + np.einsum("mvk,vkh->mvh", vp_blend(fl(Q[a:a + 2]), h5).reshape(n, 3, 44), E) / wt
        fix = pt.mean(0) + (pt - pt.mean(0)) * np.sqrt((O[a].var(0) + O[a + 1].var(0)) / 2) / pt.std(0)
        s0 = (stp(O[a]) + stp(O[a + 1])) / 2; v0 = np.sqrt((O[a].var(0) + O[a + 1].var(0)) / 2); c0 = (cc(X[a]) + cc(X[a + 1])) / 2; add(CP, "half way seed", ((cc(X2[a]) + cc(X2[a + 1]) - 2 * c0) ** 2).mean() / 4)
        for nm, z in (("finished", fin), ("pattern", pt), ("pattern, height spread restored", fix)): add(ST, nm, stp(z) / s0); add(SP, nm, [(z[:, :2].std(0) / v0[:2]).mean(), (z[:, 2].std(0) / v0[2]).mean()]); add(CP, "half way " + nm, ((cc(z) - c0) ** 2).mean())
m, l = np.mean(LK["joint"], 0), np.mean(LT, 0); print(f"{len(LT)} tracks, {time.time() - t0:.0f} s. Likeness between anchors, rows u v T, patterns 1 8 15: drawn | law")
for i, s in enumerate((200, 600, 1000)): print(f"  {s} km: {m[i].round(2).tolist()} | {l[i].round(2).tolist()} | mean gap {abs(m[i] - l[i]).mean():.3f}")
print("rms change of correlations inside a column:", {k: round(float(np.sqrt(np.mean(v))), 3) for k, v in CP.items()})
print("half way: size of 1 km wind steps against the anchors:", {k: round(float(np.mean(v)), 3) for k, v in ST.items()}, "| spread of wind, T at each height:", {k: np.mean(v, 0).round(3).tolist() for k, v in SP.items()})
