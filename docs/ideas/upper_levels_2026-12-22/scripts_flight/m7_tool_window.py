"""Does the tool itself (Corridor.sample_window, default 0-18 km bundle, one 57 h clock on the net's random codes) keep small features too long, as the profile-level stand-in in m2-m5 says?
DEV cases 2022-23 with a second balloon l hours later; 100 members at both times. Arms: tool (sample_window), tool+matrix (first launch hour as drawn; second = its own fresh draw, seed + 1, tied to the first by the m5 matrix, then the fresh draw's values dealt in that order: single-time members exactly the tool's).
Rule, set before the first run: tool+matrix beats the tool by >= 5 % on the mean of the change quantities, no quantity worse with range above 0.
m7 = m6 with one repair: the values dealt are those of the tool's own second launch hour (z[1]), not of a fresh seed. Two seeds of 100 differ by chance in their mean, which the tool's shared random numbers mostly avoid; the fresh seed now only supplies the new part of the order.
Usage: m7_tool_window.py <lag h> <cases> <matrix.npz>"""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG, time
from pathlib import Path
from tempest_arknet.corridor import Corridor
l, N = int(sys.argv[1]), int(sys.argv[2]); H = np.asarray(EG.heights(), float); V = ("u", "v", "T"); M = dict(np.load(Path(__file__).with_name("m1_memory.npz"))); LW = dict(np.load(Path(__file__).with_name("m3_law.npz"))); wt = M["wt"]; MM = dict(np.load(sys.argv[3])); K = int(MM["K"])
c = RB.load()[0]; c = c[c.year.isin([2022, 2023])].reset_index(drop=True); t = pd.to_datetime(c.time_utc)
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]; dz = np.gradient(H); w = 8 * np.exp(H / 14400); k5 = H <= 5000; mid = (H >= 5000) & (H <= 15000)
def chg(p, q):
    d = q - p; e = d[:, :2, kk[1:]] - d[:, :2, kk[:-1]]; s = lambda z: np.hypot(*(z[:, :2, kk[1:]] - z[:, :2, kk[:-1]]).transpose(1, 0, 2))
    return {"wind change, each height": d[:, :2].reshape(len(d), -1), "T change, each height": d[:, 2], "change of 1 km wind steps": e.reshape(len(d), -1), "largest wind change 5-15 km": np.hypot(d[:, 0], d[:, 1])[:, mid].max(1)[:, None], "largest wind change 0-5 km": np.hypot(d[:, 0], d[:, 1])[:, k5].max(1)[:, None],
            "change of 1 km shear, each height": s(q) - s(p), "largest change of a 1 km step": np.hypot(e[:, 0], e[:, 1]).max(1)[:, None], "landing change 5 km": (d[:, :2, k5] / w[k5] * dz[k5]).sum(2), "landing change 18 km": (d[:, :2] / w * dz).sum(2)}
def crps(e, o): r = np.sort(e, 0); n = len(e); return abs(e - o).mean(0) - (r * (2 * np.arange(1, n + 1) - n - 1)[:, None]).sum(0) / n ** 2
def boot(A, B, st):
    us = np.unique(st); p = np.array([A[st == s].sum() for s in us]); q = np.array([B[st == s].sum() for s in us]); g = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000); r = np.percentile((g @ p) / (g @ q) * 100 - 100, [2.5, 97.5]); return f"{A.sum() / B.sum() * 100 - 100:+6.1f} [{r[0]:+.1f},{r[1]:+.1f}]"
J = []
for s, g in c.groupby("station"):
    d = dict(np.load(f"data/igra_heights/{s}.npz")); ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]; tm = d["time"].astype("M8[h]").astype(int); pos = {q: i for i, q in enumerate(tm)}
    for i in g.index:
        a = int(np.datetime64(t[i], "h").astype(int))
        if a in pos and a + l in pos and (np.datetime64(a + l, "h").astype("M8[Y]").astype(int) + 1970) <= 2023:
            x = np.stack([np.stack([d[v][pos[q]][ih] for v in V]) for q in (a, a + l)])
            if (x > -9000).all(): J.append((i, x / 10., float(np.ravel(d["elev"])[0])))
J = [J[q] for q in np.random.default_rng(5).permutation(len(J))[:N]]; S = {}; C = {}; W = {}; st = []; t0 = time.time()
for i, x, el in J:
    la, lo = float(c.lat[i]), float(c.lon[i]); f = lambda when, seed, **k: Corridor(np.full(44, la), np.full(44, lo), el + H, np.zeros(44), str(when)[:16], tz="UTC", n=100, seed=seed, **k)
    g = lambda o: np.stack([o["u"], o["v"], o["temp"]], -2).astype(float)
    try: z = g(f(t[i], 0, launch_s=np.array([0., 3600. * l])).sample_window()); fr = g(f(t[i] + pd.Timedelta(hours=l), 1).sample())
    except Exception as e_: print("skip", type(e_).__name__, str(e_)[:100]); continue
    if z[:, :, 2].mean() < 150 or not np.isfinite(z).all() or not np.isfinite(fr).all(): print("skip: not finite"); continue
    x = x.copy(); 
    if x[:, 2].mean() < 100: x[:, 2] += 273.15
    b = int(np.searchsorted(M["belts"], abs(la), "right") - 1); E = M["E"][b]; m0, m1 = z[0].mean(0), z[1].mean(0); p = np.einsum("mvh,vkh->mvk", (z[0] - m0) * wt, E); q = np.einsum("mvh,vkh->mvk", (fr - fr.mean(0)) * wt, E)
    r = np.exp(-(l / LW["tau"][b]) ** LW["p"][b]); y = r * p + np.sqrt(1 - r ** 2) * q
    if f"A{b}_{l}" in MM: sc = M["sd"][b][:, :K]; F = lambda a_: (a_[:, :, :K] / sc).reshape(100, -1); y[:, :, :K] = (F(p) @ MM[f"A{b}_{l}"].T + F(q) @ MM[f"B{b}_{l}"].T).reshape(100, 3, K) * sc
    o = m1 + np.einsum("mvk,vkh->mvh", y, E) / wt; o = np.take_along_axis(np.sort(z[1], 0), o.argsort(0).argsort(0), 0); T = chg(x[:1], x[1:]); st.append(c.station[i])
    for a, G in (("tool", chg(z[0], z[1])), ("tool+matrix", chg(z[0], o))):
        for k in G:
            S.setdefault((k, a), []).append(crps(G[k], T[k][0]).mean()); u_, v_ = np.percentile(G[k], [5, 95], axis=0); C.setdefault((k, a), []).append(((T[k][0] >= u_) & (T[k][0] <= v_)).mean()); W.setdefault((k, a), []).append((G[k] ** 2).mean()); W.setdefault((k, "truth", a), []).append((T[k] ** 2).mean())
st = np.array(st); me = []; print(f"{l} h, {len(st)} cases, {len(set(st))} stations, {time.time() - t0:.0f} s. CRPS of the change, tool+matrix against the tool | 90 % range holds | size against the balloons")
for k in dict.fromkeys(q for q, _ in S):
    A, B = np.array(S[k, "tool+matrix"]), np.array(S[k, "tool"]); me.append(A.sum() / B.sum() * 100 - 100); print(f"  {k:34s} {boot(A, B, st)} | " + " ".join(f"{a} {np.mean(C[k, a]):.2f}" for a in ("tool", "tool+matrix")) + " | " + " ".join(f"{a} {np.sqrt(np.mean(W[k, a]) / np.mean(W[k, 'truth', a])):.2f}" for a in ("tool", "tool+matrix")))
print(f"  mean {np.mean(me):+.1f}")
