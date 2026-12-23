"""Members that follow one another over a launch window or a hold. Second-time members = first-time members' height patterns x memory + a fresh draw x sqrt(1 - memory^2), pattern by pattern (m1_memory.npz, <= 2021).
Truth: DEV cases 2022-23 (recipe members, seed a = first time, seed b = fresh draw) with a second balloon at the same station 6, 12, 24 or 48 h later. What is scored is the CHANGE between the two times.
Arms: frozen (same member), fresh (independent), clock (one memory exp(-dt / 57 h) for all patterns: what the tool's corridor does, here on the profile and not on the net's random numbers), ours (memory per pattern), ours+rank (ours, then the fresh draw's own values dealt in that order: single-time members exactly the model's).
Rule, set before the first run: at 6, 12 and 24 h ours beats the clock on the mean over the change quantities by >= 5 %, no quantity worse with range above 0, 90 % range of the changes holds .85-.95, and the second-time members alone keep shear and values within 1 % (CRPS).
Usage: m2_window_judge.py <first seed> <second seed>"""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
from pathlib import Path
a_, b_ = sys.argv[1:3]; H = np.asarray(EG.heights(), float); V = ("u", "v", "T"); M = dict(np.load(Path(__file__).with_name("m1_memory.npz"))); wt = M["wt"]
c, y, _, _ = RB.load(); PP = [dict(np.load(f"data/kit/rebuild/lr4nf4k_msw3{r}_lqm70s50_sshigh_uv_a16blrocap.npz")) for r in (a_, b_)]; assert all(list(p["case"]) == c.case.tolist() for p in PP)
sel = c.year.isin([2022, 2023]).to_numpy() & np.all([np.isfinite(p[v]).all((1, 2)) for p in PP for v in V], 0); c = c[sel].reset_index(drop=True)
X0, X1 = [np.stack([p[v][sel] for v in V], 2).astype(float) for p in PP]; g_ = np.random.default_rng(7); X1 = np.stack([x[g_.permutation(100)] for x in X1])   # member i of two seeds carries the same balloon template: draw the order again, else "fresh" is not fresh
t = pd.to_datetime(c.time_utc).to_numpy().astype("M8[h]").astype(int)
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]; dz = np.gradient(H); w = 8 * np.exp(H / 14400); k5 = H <= 5000; mid = (H >= 5000) & (H <= 15000)
Y = {}; LAG = (0, 6, 12, 24, 48)
for s, g in c.groupby("station"):
    d = dict(np.load(f"data/igra_heights/{s}.npz")); tm = d["time"].astype("M8[h]"); yr = tm.astype("M8[Y]").astype(int) + 1970; k = (yr == 2022) | (yr == 2023); ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]
    x = np.stack([d[v][:, ih] for v in V], 1)[k]; tt = tm[k].astype(int); ok = (x > -9000).all((1, 2)); x = x[ok].astype(float) / 10; tt = tt[ok]; pos = {q: i for i, q in enumerate(tt)}
    for i in g.index:
        for l in LAG:
            if t[i] + l in pos: Y[i, l] = x[pos[t[i] + l]]
def prof(z):   # (m, 3, 44) single-time quantities
    e = z[:, :2, kk[1:]] - z[:, :2, kk[:-1]]; return {"values": z.reshape(len(z), -1), "1 km steps": e.reshape(len(z), -1), "largest 1 km shear": np.hypot(e[:, 0], e[:, 1]).max(1)[:, None]}
def chg(p, q):
    d = q - p; e = d[:, :2, kk[1:]] - d[:, :2, kk[:-1]]; s = lambda z: np.hypot(*(z[:, :2, kk[1:]] - z[:, :2, kk[:-1]]).transpose(1, 0, 2))
    return {"wind change, each height": d[:, :2].reshape(len(d), -1), "T change, each height": d[:, 2], "change of 1 km wind steps": e.reshape(len(d), -1), "largest wind change 5-15 km": np.hypot(d[:, 0], d[:, 1])[:, mid].max(1)[:, None],
            "largest wind change 0-5 km": np.hypot(d[:, 0], d[:, 1])[:, k5].max(1)[:, None], "change of 1 km shear, each height": s(q) - s(p), "largest change of a 1 km step": np.hypot(e[:, 0], e[:, 1]).max(1)[:, None],
            "landing change 5 km": (d[:, :2, k5] / w[k5] * dz[k5]).sum(2), "landing change 18 km": (d[:, :2] / w * dz).sum(2)}
def crps(e, o): r = np.sort(e, 0); n = len(e); return abs(e - o).mean(0) - (r * (2 * np.arange(1, n + 1) - n - 1)[:, None]).sum(0) / n ** 2
def boot(A, B, st):
    us = np.unique(st); p = np.array([A[st == s].sum() for s in us]); q = np.array([B[st == s].sum() for s in us]); g = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000); r = np.percentile((g @ p) / (g @ q) * 100 - 100, [2.5, 97.5]); return f"{A.sum() / B.sum() * 100 - 100:+6.1f} [{r[0]:+.1f},{r[1]:+.1f}]"
for l in LAG[1:]:
    ii = [i for i in range(len(c)) if (i, 0) in Y and (i, l) in Y]; st = c.station.to_numpy()[ii]; il = list(M["lag"]).index(l); arms = ("frozen", "fresh", "clock", "ours", "ours+rank"); S = {}; C = {}; Z = {}; W = {}
    for n, i in enumerate(ii):
        b = int(np.searchsorted(M["belts"], abs(c.lat[i]), "right") - 1); m0, m1 = X0[i].mean(0), X1[i].mean(0); E = M["E"][b]; R = np.clip(M["R"][b][:, il], 0, 1)
        p = np.einsum("mvh,vkh->mvk", (X0[i] - m0) * wt, E); q = np.einsum("mvh,vkh->mvk", (X1[i] - m1) * wt, E); mix = lambda r: m1 + np.einsum("mvk,vkh->mvh", r * p + np.sqrt(1 - r ** 2) * q, E) / wt
        o = mix(R); F = {"frozen": X0[i], "fresh": X1[i], "clock": mix(np.full((3, 44), np.exp(-l / 57))), "ours": o, "ours+rank": np.take_along_axis(np.sort(X1[i], 0), o.argsort(0).argsort(0), 0)}
        y0, y1 = Y[i, 0][None], Y[i, l][None]; T = chg(y0, y1); T1 = prof(y1)
        for a in arms:
            G = chg(X0[i], F[a])
            for k in G:
                S.setdefault((k, a), []).append(crps(G[k], T[k][0]).mean()); lo, hi = np.percentile(G[k], [5, 95], axis=0); C.setdefault((k, a), []).append(((T[k][0] >= lo) & (T[k][0] <= hi)).mean()); W.setdefault((k, a), []).append((G[k] ** 2).mean()); W.setdefault((k, "truth"), []).append((T[k] ** 2).mean()) if a == "ours" else None
            G = prof(F[a])
            for k in G: Z.setdefault((k, a), []).append(crps(G[k], T1[k][0]).mean())
    print(f"== {l} h later: {len(ii)} cases, {len(set(st))} stations. CRPS against the clock, % | 90 % range holds | size of change against the balloons (rms)")
    K = list(dict.fromkeys(k for k, _ in S)); mean = {a: [] for a in arms}
    for k in K:
        B_ = np.array(S[k, "clock"]); print(f"  {k:34s} " + "  ".join(f"{a}: {boot(np.array(S[k, a]), B_, st)}" for a in arms if a != "clock") + " | " + " ".join(f"{a} {np.mean(C[k, a]):.2f}" for a in ("clock", "ours", "ours+rank")) + " | " + " ".join(f"{a} {np.sqrt(np.mean(W[k, a]) / np.mean(W[k, 'truth'])):.2f}" for a in ("fresh", "clock", "ours", "ours+rank")))
        for a in arms: mean[a].append(np.sum(S[k, a]) / B_.sum() * 100 - 100)
    print("  mean over the quantities: " + "  ".join(f"{a} {np.mean(mean[a]):+.1f}" for a in arms)); print("  second-time members alone against the model's own draw: " + " | ".join(f"{k}: " + " ".join(f"{a} {np.sum(Z[k, a]) / np.sum(Z[k, 'fresh']) * 100 - 100:+.1f}" for a in arms if a != "fresh") for k in ("values", "1 km steps", "largest 1 km shear")), flush=True)
