"""m2 at 3, 6 and 9 h, where the bench has almost no pairs: every unlocked station, second balloons of 2022-23; the members of each time are 100 of the station's own balloons of <= 2021 (month +- 1, same hour), so only the TIME link is judged.
Arms: clock (exp(-dt / 57 h)), table (m1 memory at that lag; 9 h = between 6 and 12), law (per pattern -ln memory = (dt / tau)^p, fitted on 6-48 h, 3 h too where measured; gives any lag from minutes up; patterns with memory < .02 set to 0).
Rule, set before the first run: law beats the clock by >= 5 % on the mean at 3, 6, 9 and 12 h with no quantity worse (range above 0), and size of change within .9-1.1 of the balloons.
m4 = m3 with the chance difference between the two sets' means removed: both sets drawn from ONE pool (month +- 1, all hours) and centred on the pool mean, plus the pool's own hour difference only where both hours have >= 300 balloons. m3 overdid all changes, the clock's too, because two sets of 100 differ by chance in their mean (.14 of a spread, against a real 3 h change of about .25).
m5 = m4 with a third arm "matrix" (m5_memory_matrix_fit.py: whole-profile memory, leading 20 patterns a variable; the rest by the law).
Usage: m5_matrix_judge.py <scratch.npz> <matrix.npz>"""
import sys, glob; sys.path[:0] = [".", "scripts/global"]
import numpy as np, earthgram_global as EG
from pathlib import Path
from tempest.geo.holdout import locked_mask
H = np.asarray(EG.heights(), float); V = ("u", "v", "T"); M = dict(np.load(Path(__file__).with_name("m1_memory.npz"))); wt = M["wt"]; L = M["lag"].astype(float); rng = np.random.default_rng(3); B = M["belts"]
tau = np.zeros((3, 3, 44)); pw = np.ones((3, 3, 44))
for b in range(3):
    for v in range(3):
        for k in range(44):
            r = M["R"][b, v, :, k]; j = np.isfinite(r) & (r > .02) & (r < .995)
            if j.sum() < 2: tau[b, v, k] = 1.5; pw[b, v, k] = 1; continue
            q = np.polyfit(np.log(L[j]), np.log(-np.log(r[j])), 1); p = np.clip(q[0], .3, 1.5); a = np.mean(np.log(-np.log(r[j])) - p * np.log(L[j])); pw[b, v, k] = p; tau[b, v, k] = np.exp(-a / p)
law = lambda b, l: np.exp(-(l / tau[b]) ** pw[b])
np.savez(sys.argv[1], E=M["E"], wt=wt, belts=B, tau=tau, p=pw)
for b in range(3): print("belt", B[b], "law: hours until memory is 1/2, patterns 1 3 6 11 20:", {v: [round(float(tau[b, i, k] * np.log(2) ** (1 / pw[b, i, k])), 1) for k in (0, 2, 5, 10, 19)] for i, v in enumerate(V)}, "exponent", np.median(pw[b], 1).round(2).tolist())
def table(b, l):
    if l == 9: return (table(b, 6) + table(b, 12)) / 2
    r = M["R"][b][:, list(L).index(l)]; return np.clip(np.where(np.isfinite(r), r, law(b, l)), 0, 1)
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]; dz = np.gradient(H); w = 8 * np.exp(H / 14400); k5 = H <= 5000; mid = (H >= 5000) & (H <= 15000)
def chg(p, q):
    d = q - p; e = d[:, :2, kk[1:]] - d[:, :2, kk[:-1]]; s = lambda z: np.hypot(*(z[:, :2, kk[1:]] - z[:, :2, kk[:-1]]).transpose(1, 0, 2))
    return {"wind change, each height": d[:, :2].reshape(len(d), -1), "T change, each height": d[:, 2], "change of 1 km wind steps": e.reshape(len(d), -1), "largest wind change 5-15 km": np.hypot(d[:, 0], d[:, 1])[:, mid].max(1)[:, None], "largest wind change 0-5 km": np.hypot(d[:, 0], d[:, 1])[:, k5].max(1)[:, None],
            "change of 1 km shear, each height": s(q) - s(p), "largest change of a 1 km step": np.hypot(e[:, 0], e[:, 1]).max(1)[:, None], "landing change 5 km": (d[:, :2, k5] / w[k5] * dz[k5]).sum(2), "landing change 18 km": (d[:, :2] / w * dz).sum(2)}
def crps(e, o): r = np.sort(e, 0); n = len(e); return abs(e - o).mean(0) - (r * (2 * np.arange(1, n + 1) - n - 1)[:, None]).sum(0) / n ** 2
def boot(A, B_, st):
    us = np.unique(st); p = np.array([A[st == s].sum() for s in us]); q = np.array([B_[st == s].sum() for s in us]); g = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000); r = np.percentile((g @ p) / (g @ q) * 100 - 100, [2.5, 97.5]); return f"{A.sum() / B_.sum() * 100 - 100:+6.1f} [{r[0]:+.1f},{r[1]:+.1f}]"
MM = dict(np.load(sys.argv[2])); K_ = int(MM["K"]); LAG = (6, 12, 24); S = {}; C = {}; W = {}; ST = {l: [] for l in LAG}; BE = {l: [] for l in LAG}
for f in sorted(glob.glob("data/igra_heights/*.npz")):
    d = dict(np.load(f))
    if len(d.get("time", [])) < 200: continue
    la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
    if locked_mask(np.array([la]), np.array([lo])).any(): continue
    tm = d["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]; k = (y >= 2000) & (y <= 2023)
    x = np.stack([d[v][:, ih] for v in V], 1)[k]; ok = (x > -9000).all((1, 2)); x = x[ok].astype(float) / 10; t = tm[k][ok].astype(int); y = y[k][ok]; t, i0 = np.unique(t, return_index=True); x = x[i0]; y = y[i0]; mo = t.astype("M8[h]").astype("M8[M]").astype(int) % 12; hr = t % 24; b = int(np.searchsorted(B, abs(la), "right") - 1)
    if len(t) < 200: continue
    pool = lambda h, m: np.flatnonzero((y <= 2021) & (hr == h) & (np.isin(mo, [(m - 1) % 12, m, (m + 1) % 12])))
    for l in LAG:
        j = np.minimum(np.searchsorted(t, t + l), len(t) - 1); i = np.flatnonzero((t[j] == t + l) & (y >= 2022) & (y[j] <= 2023)); i = rng.permutation(i)[:20 if l < 12 else 4]
        for a in i:
            p0, p1 = pool(hr[a], mo[a]), pool(hr[j[a]], mo[j[a]])
            if min(len(p0), len(p1)) < 5: continue
            pa = np.flatnonzero((y <= 2021) & np.isin(mo, [(mo[a] - 1) % 12, mo[a], (mo[a] + 1) % 12])); pm = x[pa].mean(0); m0 = m1 = pm
            if min(len(p0), len(p1)) >= 300: m0, m1 = x[p0].mean(0), x[p1].mean(0)
            x0 = x[rng.choice(pa, 100, len(pa) < 100)]; x1 = x[rng.choice(pa, 100, len(pa) < 100)]; x0 = x0 - x0.mean(0) + m0; x1 = x1 - x1.mean(0) + m1; E = M["E"][b]; p = np.einsum("mvh,vkh->mvk", (x0 - m0) * wt, E); q = np.einsum("mvh,vkh->mvk", (x1 - m1) * wt, E)
            T = chg(x[a][None], x[j[a]][None]); xo = x[j[a]][None]; T["ALONE values"] = xo.reshape(1, -1); T["ALONE 1 km steps"] = (xo[:, :2, kk[1:]] - xo[:, :2, kk[:-1]]).reshape(1, -1); T["ALONE landing 18 km"] = (xo[:, :2] / w * dz).sum(2); ST[l].append(f); BE[l].append(b)
            for arm, r in (("clock", np.full((3, 44), np.exp(-l / 57))), ("table", table(b, l)), ("law", law(b, l)), ("matrix", None)):
                if arm == "matrix":
                    if f"A{b}_{l}" not in MM: r = law(b, l); z = r * p + np.sqrt(1 - r ** 2) * q
                    else:
                        r = law(b, l); z = r * p + np.sqrt(1 - r ** 2) * q; sc = M["sd"][b][:, :K_]; f_ = lambda a_: (a_[:, :, :K_] / sc).reshape(100, -1); z[:, :, :K_] = (f_(p) @ MM[f"A{b}_{l}"].T + f_(q) @ MM[f"B{b}_{l}"].T).reshape(100, 3, K_) * sc
                else: z = r * p + np.sqrt(1 - r ** 2) * q
                v1 = m1 + np.einsum("mvk,vkh->mvh", z, E) / wt; G = chg(x0, v1); G["ALONE values"] = v1.reshape(100, -1); G["ALONE 1 km steps"] = (v1[:, :2, kk[1:]] - v1[:, :2, kk[:-1]]).reshape(100, -1); G["ALONE landing 18 km"] = (v1[:, :2] / w * dz).sum(2)
                for K in G:
                    S.setdefault((l, K, arm), []).append(crps(G[K], T[K][0]).mean()); u, o = np.percentile(G[K], [5, 95], axis=0); C.setdefault((l, K, arm), []).append(((T[K][0] >= u) & (T[K][0] <= o)).mean()); W.setdefault((l, K, arm), []).append((G[K] ** 2).mean() / 1)
                    if arm == "law": W.setdefault((l, K, "truth"), []).append((T[K] ** 2).mean())
for l in LAG:
    st = np.array(ST[l]); be = np.array(BE[l]); print(f"== {l} h: {len(st)} pairs, {len(set(st))} stations, by belt {np.bincount(be, minlength=3).tolist()}. CRPS against the clock | 90 % range holds | size against the balloons"); mm = {a: [] for a in ("law", "matrix")}
    for K in dict.fromkeys(k for q, k, _ in S if q == l):
        c0 = np.array(S[l, K, "clock"]); print(f"  {K:34s} " + "  ".join(f"{a}: {boot(np.array(S[l, K, a]), c0, st)}" for a in mm) + " | " + " ".join(f"{a} {np.mean(C[l, K, a]):.2f}" for a in ("clock", "law", "matrix")) + " | " + " ".join(f"{a} {np.sqrt(np.mean(W[l, K, a]) / np.mean(W[l, K, 'truth'])):.2f}" for a in ("clock", "law", "matrix")) + " | by belt, matrix: " + " ".join(f"{100 * np.sum(np.array(S[l, K, 'matrix'])[be == q]) / c0[be == q].sum() - 100:+.1f}" for q in range(3) if (be == q).any()))
        for a in mm if 'ALONE' not in K else (): mm[a].append(np.sum(S[l, K, a]) / c0.sum() * 100 - 100)
    print("  mean: " + " ".join(f"{a} {np.mean(mm[a]):+.1f}" for a in mm), flush=True)
