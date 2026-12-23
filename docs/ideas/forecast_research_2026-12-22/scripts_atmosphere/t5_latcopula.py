"""T5: vertical / cross-variable correlation that depends on latitude, marginals of the served net untouched.
S = served tables (lead bins 0, 1-3, 4-6, 7-10 d); A = same bins refitted on 2021 (fair twin of B: same data); B = weighted by a Gauss kernel (10 deg) in latitude around
9 nodes, pulled 10 % to A; H = B without hemisphere (kernel in |lat|). Fitted 2021, scored 2022 with zero-bias constants from 2021 removed from nothing: raw served mu, sd.
Outcomes: layer means and differences per variable. Prints CRPS change by zone, real / promised spread and 90 % coverage."""
import numpy as np
from fclib import load, crps, boot
from tempest.profiles.to_heights import HEIGHTS
K = np.arange(0, 44, 2); H = np.asarray(HEIGHTS, float)[K]; cols = np.concatenate([K + 44 * v for v in range(4)]); n = len(cols)
Cs = np.load("models/global/modeF_v2/tables.npz")["C"][:, cols][:, :, cols].astype(float)
nodes = np.arange(-80, 81, 20.); ZN = {"polar S": (-91, -60), "mid S": (-60, -25), "tropics": (-25, 25), "mid N": (25, 60), "polar N": (60, 91), "all": (-91, 91)}


def get(y):
    r, s, L = [], [], []
    for m in range(1, 13):
        c = load(y, [m]); r.append(np.clip(c["err"] + c["mu"], -1e3, 1e3)[..., cols]); s.append(c["sd"][..., cols]); L.append(c["lead_h"])
    return np.concatenate(r), np.concatenate(s), np.concatenate(L), c["lat"]


r1, s1, L1, lat = get(2021); r2, s2, L2, _ = get(2022)
lb = lambda L: np.digitize(np.round(L / 24), [1, 4, 7]).clip(1, 3)          # sample leads start near 24 h; 18 h rounds to 1 d
corr = lambda C: C / np.sqrt(np.einsum("...ii->...i", C))[..., None] / np.sqrt(np.einsum("...ii->...i", C))[..., None, :]
z1 = r1 / s1; ok1 = np.isfinite(z1).all(-1); z1 = np.clip(np.nan_to_num(z1), -8, 8); b1, b2 = lb(L1), lb(L2)
CA, CB, CH = {}, {}, {}
for b in (1, 2, 3):
    m = (b1 == b)[..., None] & ok1                                         # valid, lead, place
    M = np.stack([z1[:, :, p][m[:, :, p]].T @ z1[:, :, p][m[:, :, p]] for p in range(400)]); N = m.sum((0, 1)); CA[b] = corr(M.sum(0) / N.sum())
    for D, x, q in ((CB, lat, nodes), (CH, np.abs(lat), np.abs(nodes))):
        W = np.exp(-.5 * ((q[:, None] - x[None]) / 10) ** 2); D[b] = corr(.9 * corr(np.einsum("qp,pij->qij", W, M) / (W @ N)[:, None, None]) + .1 * CA[b])
wn = np.maximum(0, 1 - np.abs(lat[:, None] - nodes[None]) / 20); wn /= wn.sum(1, keepdims=True)
O, names = [], []
bd = lambda lo, hi: ((H >= lo) & (H <= hi)) / ((H >= lo) & (H <= hi)).sum(); nr = lambda z: (np.arange(22) == np.abs(H - z).argmin()).astype(float)
for v in range(4):
    for nm, a in (("mean 1-5", bd(1000, 5000)), ("mean 5-12", bd(5000, 12000)), ("diff 1-3", nr(3000) - nr(1000)), ("diff 1-6", nr(6000) - nr(1000)), ("diff 5-10", nr(10000) - nr(5000)), ("diff 3-12", nr(12000) - nr(3000)), ("diff 12-17", nr(17000) - nr(12000))):
        q = np.zeros(n); q[22 * v:22 * v + 22] = a; O.append(q); names.append(["u", "v", "T", "RH"][v] + " " + nm)
O = np.array(O); P = {q: np.full((*r2.shape[:3], len(O)), np.nan, np.float32) for q in "SABH"}; E = np.full((*r2.shape[:3], len(O)), np.nan, np.float32)
for t in range(len(r2)):
    for l in range(10):
        b = b2[t, l]; D = O[None] * s2[t, l][:, None]; E[t, l] = r2[t, l] @ O.T
        for q, C in (("S", Cs[b]), ("A", CA[b])): P[q][t, l] = np.sqrt(((D @ np.linalg.cholesky(C)) ** 2).sum(-1))
        for q, C in (("B", CB[b]), ("H", CH[b])): P[q][t, l] = np.sqrt(sum(wn[:, j, None] * ((D @ np.linalg.cholesky(C[j])) ** 2).sum(-1) for j in range(len(nodes))))
sc = {q: crps(E, P[q]) for q in P}
sh = [i for i, x in enumerate(names) if x[0] in "uv" and "diff" in x]
for gn, sl in (("d1-3", slice(0, 3)), ("d4-6", slice(3, 6)), ("d7-10", slice(6, 10))):
    print("\n" + gn)
    for zn, (lo, hi) in ZN.items():
        p = (lat > lo) & (lat <= hi); f = lambda q, i: sc[q][:, sl][:, :, p][..., i]; nrm = np.nanmean(f("S", slice(None)), (0, 1, 2))
        x = [boot(f(a, sh) / nrm[sh], f(c, sh) / nrm[sh]) for a, c in (("A", "S"), ("B", "S"), ("H", "S"), ("B", "A"))]
        y = boot(f("B", slice(None)) / nrm, f("S", slice(None)) / nrm)
        print(f"  {zn:8s} wind shear CRPS %: refit/served {100 * (x[0][0] - 1):+.2f} lat/served {100 * (x[1][0] - 1):+.2f} [{100 * (x[1][1] - 1):+.2f}, {100 * (x[1][2] - 1):+.2f}] |lat|/served {100 * (x[2][0] - 1):+.2f} lat/refit {100 * (x[3][0] - 1):+.2f} | all outcomes lat/served {100 * (y[0] - 1):+.2f}")
        for i, nm in enumerate(names):
            if "diff 5-10" in nm or "diff 1-6" in nm or nm in ("u mean 5-12", "T mean 5-12", "T diff 1-3", "u diff 3-12", "RH diff 1-3"):
                g = lambda a: a[:, sl][:, :, p][..., i]; w = [100 * (np.nanmean(f(q, i)) / np.nanmean(f("S", i)) - 1) for q in "AB"]
                ra = [np.sqrt(np.nanmean(g(E) ** 2) / np.nanmean(g(P[q]) ** 2)) for q in "SAB"]; k = np.isfinite(g(E)); cv = [100 * (np.abs(g(E)) < 1.645 * g(P[q]))[k].mean() for q in "SAB"]
                print(f"      {nm:12s} CRPS A {w[0]:+.2f} B {w[1]:+.2f} | real/promised S {ra[0]:.2f} A {ra[1]:.2f} B {ra[2]:.2f} | cover90 S {cv[0]:.0f} A {cv[1]:.0f} B {cv[2]:.0f}", flush=True)
