"""n1 on the real tool: does Corridor.sample() (default 0-18 km bundle, one 985 km kernel, anchors every <= 200 km) keep small features alike too far, and does the n1 law repair it?
Pairs of unlocked stations d km apart with balloons at the same hour, 2022-23; one track with 44 points over A and 44 over B, no flight time. Arms: tool; tool+law (B's own values at each height, dealt in an order from A through the law of n1_law.npz plus a fresh part from another seed at B).
n3 = n2 with a check of the coupling between u, v and T inside the column at B and two more arms: keep (the fresh part gets the covariance C - r C r, so the column at B keeps the full coupling C of n3_cov.npz) and keepw (keep for u and v, T dealt as the tool does it).
Added rule, set before the first run: the within-column correlation of the re-dealt members differs from the tool's own no more than two seeds of the tool do (ratio <= 1.1).
Rule, set before the first run: tool+law beats the tool by >= 5 % on the mean of the nine quantities, none worse with range above 0 (resampling station pairs).
Usage: n3_tool_corridor.py <km from> <km to> <cases> [reorder]"""
import sys, glob, time; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, earthgram_global as EG
from pathlib import Path
from tempest.geo.holdout import locked_mask
from tempest_arknet import api
from tempest_arknet.corridor import Corridor
if len(sys.argv) > 4: api.GLOBAL_REORDER = True
a_, b_, N = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); H = np.asarray(EG.heights(), float); V = ("u", "v", "T"); LW = dict(np.load(Path(__file__).with_name("n1_law.npz"))); wt = LW["wt"]; B = LW["belts"]; rng = np.random.default_rng(11); D = []
for f in sorted(glob.glob("data/igra_heights/*.npz")):
    d = dict(np.load(f))
    if len(d.get("time", [])) < 200: continue
    la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
    if locked_mask(np.array([la]), np.array([lo])).any(): continue
    tm = d["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; k = (y >= 2022) & (y <= 2023); ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]
    if k.sum() < 20: continue
    x = np.stack([d[v][k][:, ih] for v in V], 1); ok = (x > -9000).all((1, 2)); D.append((la, lo, float(np.ravel(d["elev"])[0]), tm[k][ok].astype(int), x[ok] / 10.))
la, lo = np.radians([d[0] for d in D]), np.radians([d[1] for d in D]); hv = np.sin((la[:, None] - la) / 2) ** 2 + np.cos(la[:, None]) * np.cos(la) * np.sin((lo[:, None] - lo) / 2) ** 2; dk = 2 * 6371 * np.arcsin(np.sqrt(np.clip(hv, 0, 1)))
I, J = np.where((np.triu(dk, 1) >= a_) & (np.triu(dk, 1) < b_)); C_ = []
for q in rng.permutation(len(I)):
    c, i, j = np.intersect1d(D[I[q]][3], D[J[q]][3], return_indices=True)
    for w_ in rng.permutation(len(c))[:3]: C_.append((I[q], J[q], c[w_], D[I[q]][4][i[w_]], D[J[q]][4][j[w_]], q))
    if len(C_) >= N: break
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]; dz = np.gradient(H); w = 8 * np.exp(H / 14400); k5 = H <= 5000; mid = (H >= 5000) & (H <= 15000)
def chg(p, q):
    d = q - p; e = d[:, :2, kk[1:]] - d[:, :2, kk[:-1]]; s = lambda z: np.hypot(*(z[:, :2, kk[1:]] - z[:, :2, kk[:-1]]).transpose(1, 0, 2))
    return {"wind difference, each height": d[:, :2].reshape(len(d), -1), "T difference, each height": d[:, 2], "difference of 1 km wind steps": e.reshape(len(d), -1), "largest wind difference 5-15 km": np.hypot(d[:, 0], d[:, 1])[:, mid].max(1)[:, None], "largest wind difference 0-5 km": np.hypot(d[:, 0], d[:, 1])[:, k5].max(1)[:, None],
            "difference of 1 km shear": s(q) - s(p), "largest difference of a 1 km step": np.hypot(e[:, 0], e[:, 1]).max(1)[:, None], "landing difference 5 km": (d[:, :2, k5] / w[k5] * dz[k5]).sum(2), "landing difference 18 km": (d[:, :2] / w * dz).sum(2)}
def crps(e, o): r = np.sort(e, 0); n = len(e); return abs(e - o).mean(0) - (r * (2 * np.arange(1, n + 1) - n - 1)[:, None]).sum(0) / n ** 2
def boot(A, B_, st):
    us, iv = np.unique(st, return_inverse=True); p, q = np.bincount(iv, A), np.bincount(iv, B_); g = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000); r = np.percentile((g @ p) / (g @ q) * 100 - 100, [2.5, 97.5]); return f"{A.sum() / B_.sum() * 100 - 100:+6.1f} [{r[0]:+.1f},{r[1]:+.1f}]"

CV = dict(np.load(Path(__file__).with_name("n3_cov.npz")))
def fresh(b, r):
    C, r = CV["C"][b], r.ravel(); f = lambda A, p: (lambda w, e: (e * np.maximum(w, 1e-6) ** p) @ e.T)(*np.linalg.eigh(A)); return f(C - r[:, None] * C * r, .5) @ f(C, -.5)
co = [int(np.argmin(abs(H - h))) for h in (500, 1500, 3000, 5000, 8000, 11000, 14000, 17000)]; cc = lambda x: np.corrcoef(x[:, :, co].reshape(100, -1).T); CO = {}
S = {}; st = []; t0 = time.time(); g = lambda o: np.stack([o["u"], o["v"], o["temp"]], -2).astype(float)
for s0, s1, h, x0, x1, q in C_:
    A, Z = D[s0], D[s1]; when = str(np.datetime64(int(h), "h"))[:13] + ":00"; o4 = np.ones(44)
    try:
        z = g(Corridor(np.r_[A[0] * o4, Z[0] * o4], np.r_[A[1] * o4, Z[1] * o4], np.r_[A[2] + H, Z[2] + H], np.zeros(88), when, tz="UTC", n=100, seed=0).sample()); fr = g(Corridor(Z[0] * o4, Z[1] * o4, Z[2] + H, np.zeros(44), when, tz="UTC", n=100, seed=1).sample())
    except Exception as e: print("skip", type(e).__name__, str(e)[:90]); continue
    z0, z1 = z[..., :44], z[..., 44:]
    if not (np.isfinite(z).all() and np.isfinite(fr).all()): print("skip: not finite"); continue
    x0, x1 = x0.copy(), x1.copy()
    for x in (x0, x1):
        if x[2].mean() < 100: x[2] += 273.15
    b = int(np.searchsorted(B, abs(A[0] + Z[0]) / 2, "right") - 1); E = LW["E"][b]; km = dk[s0, s1]; r = np.exp(-(km / LW["L"][b]) ** LW["p"][b]); p, w1 = (np.einsum("mvh,vkh->mvk", (a - a.mean(0)) * wt, E) for a in (z0, fr))
    deal = lambda y: np.take_along_axis(np.sort(z1, 0), np.einsum("mvk,vkh->mvh", y, E).argsort(0).argsort(0), 0); o = deal(r * p + np.sqrt(1 - r ** 2) * w1); sd = CV["sd"][b]; kp = deal(r * p + ((w1.reshape(100, -1) / sd) @ fresh(b, r).T * sd).reshape(100, 3, 44)); kw = kp.copy(); kw[:, 2] = z1[:, 2]
    for n_, x_ in (("seed", fr), ("tool", z1), ("law", o), ("keep", kp), ("keepw", kw)): CO.setdefault(n_, []).append(cc(x_))
    T = chg(x0[None], x1[None]); st.append(q)
    for arm, G in (("tool", chg(z0, z1)), ("law", chg(z0, o)), ("keep", chg(z0, kp)), ("keepw", chg(z0, kw))):
        for K in G: u, v = np.percentile(G[K], [5, 95], axis=0); S.setdefault((K, arm), []).append((crps(G[K], T[K][0]).mean(), ((T[K][0] >= u) & (T[K][0] <= v)).mean(), (G[K] ** 2).mean(), (T[K] ** 2).mean()))
st = np.array(st); AR = ("law", "keep", "keepw"); mm = {a: [] for a in AR}; print(f"{a_:.0f}-{b_:.0f} km{' reorder' if len(sys.argv) > 4 else ''}: {len(st)} cases, {len(set(st))} station pairs, {time.time() - t0:.0f} s. CRPS against the tool: {AR} | 90 % range holds, size against balloons: tool and arms")
for K in dict.fromkeys(k for k, _ in S):
    A_ = {a: np.array(S[K, a]) for a in ("tool",) + AR}; o = A_["tool"]; z = lambda a: np.sqrt(a[:, 2].mean() / a[:, 3].mean())
    for a in AR: mm[a].append(A_[a][:, 0].sum() / o[:, 0].sum() * 100 - 100)
    print(f"  {K:34s} " + " ".join(boot(A_[a][:, 0], o[:, 0], st) for a in AR) + " | " + " ".join(f"{q[:, 1].mean():.2f}" for q in A_.values()) + " | " + " ".join(f"{z(q):.2f}" for q in A_.values()))
print("  mean " + " ".join(f"{a} {np.mean(mm[a]):+.1f}" for a in AR)); m = {a: np.array(q) for a, q in CO.items()}; I3 = np.repeat(np.arange(3), 8)
for nm, k in (("same variable, other heights", (I3[:, None] == I3) & ~np.eye(24, dtype=bool)), ("u with v", (I3[:, None] == 0) & (I3 == 1)), ("wind with T", (I3[:, None] < 2) & (I3 == 2))):
    R0 = m["tool"][:, k]; print(f"  coupling, {nm}: slope of correlations on the tool's (1 = kept), other seed / arms: " + " ".join(f"{a} {(m[a][:, k].mean(0) * R0.mean(0)).sum() / (R0.mean(0) ** 2).sum():.2f}" for a in ("seed",) + AR) + " | case by case rms difference: " + " ".join(f"{a} {np.sqrt(((m[a][:, k] - R0) ** 2).mean()):.3f}" for a in ("seed",) + AR))
