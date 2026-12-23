"""How long does each vertical pattern of the 0-18 km profile last? Balloon pairs 3-48 h apart at one station, <= 2021, locked places left out.
Departures from the station x month x hour mean (>= 30 balloons), 44 model heights; per variable and belt (<23, 23-50, >50 deg) the patterns are the leading EOFs of the departures; memory = correlation of a pattern's amplitude between the two balloons.
Writes <out>.npz (patterns, memory by lag). Usage: m1_memory_fit.py <out>"""
import sys, glob, os; sys.path[:0] = [".", "scripts/global"]
import numpy as np, earthgram_global as EG
from tempest.geo.holdout import locked_mask
H = np.asarray(EG.heights(), float); LAG = (3, 6, 12, 24, 48); B = (0, 23, 50, 91); rng = np.random.default_rng(0)
dev = set(); P = {(b, l): [] for b in range(3) for l in LAG}; A = {b: [] for b in range(3)}; ns = 0
for f in sorted(glob.glob("data/igra_heights/*.npz")):
    d = dict(np.load(f))
    if len(d.get("time", [])) < 200: continue
    la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
    if locked_mask(np.array([la]), np.array([lo])).any(): continue
    tm = d["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]
    k = (y >= 2000) & (y <= 2021); x = np.stack([d[v][:, ih] for v in ("u", "v", "T")], 1)[k]; tm = tm[k]; ok = (x > -9000).all((1, 2)); x = x[ok].astype(np.float32) / 10; t = tm[ok].astype(int); t, i0 = np.unique(t, return_index=True); x = x[i0]
    if len(t) < 200: continue
    mo = t.astype("M8[h]").astype("M8[M]").astype(int) % 12; g = mo * 24 + t % 24; a = np.full_like(x, np.nan)
    for q in np.unique(g):
        j = g == q
        if j.sum() >= 30: a[j] = (x[j] - x[j].mean(0)) * np.sqrt(j.sum() / (j.sum() - 1))
    b = int(np.searchsorted(B, abs(la), "right") - 1); ns += 1; good = np.flatnonzero(np.isfinite(a[:, 0, 0])); A[b].append(a[rng.permutation(good)[:300]])
    for l in LAG:
        j = np.searchsorted(t, t + l); j[j == len(t)] = 0; i = np.flatnonzero((t[j] == t + l) & np.isfinite(a[:, 0, 0]) & np.isfinite(a[j, 0, 0]))
        i = rng.permutation(i)[:300]; P[b, l].append((a[i], a[j[i]], np.full(len(i), ns)))
E_ = np.zeros((3, 3, 44, 44)); R = np.zeros((3, 3, len(LAG), 44)); n = np.zeros((3, len(LAG)), int); sd = np.zeros((3, 3, 44))
wt = np.sqrt(np.gradient(H))
for b in range(3):
    Z = np.concatenate(A[b])
    for v in range(3):
        C = np.cov((Z[:, v] * wt).T); w, e = np.linalg.eigh(C); E_[b, v] = e[:, ::-1].T; sd[b, v] = np.sqrt(np.maximum(w[::-1], 0))
        for il, l in enumerate(LAG):
            p = np.concatenate([q[0][:, v] for q in P[b, l]]) * wt @ E_[b, v].T; q_ = np.concatenate([q[1][:, v] for q in P[b, l]]) * wt @ E_[b, v].T; n[b, il] = len(p)
            R[b, v, il] = (p * q_).mean(0) / np.sqrt((p ** 2).mean(0) * (q_ ** 2).mean(0))
print(ns, "stations; pairs per belt and lag", n.tolist())
for b in range(3):
    for v in range(3):
        print(f"belt {B[b]}-{B[b+1]} {'uvT'[v]}  share of variance, first 1/3/6/12: " + " ".join(f"{(sd[b,v][:m]**2).sum()/(sd[b,v]**2).sum():.2f}" for m in (1, 3, 6, 12)))
        for il, l in enumerate(LAG): print(f"   {l:2d} h: memory of pattern 1 2 3 4 6 8 11 15 20 30: " + " ".join(f"{R[b, v, il, m - 1]:5.2f}" for m in (1, 2, 3, 4, 6, 8, 11, 15, 20, 30)) + f"   (one clock of 57 h: {np.exp(-l / 57):.2f})")
np.savez(sys.argv[1], E=E_, R=R, sd=sd, wt=wt, lag=LAG, belts=B)
