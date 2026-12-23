"""Memory as a full matrix: how the whole (u, v, T) profile of one balloon carries over to the next, 6 / 12 / 24 / 48 h later (<= 2021, same data and departures as m1_memory_fit.py).
State = 3 x K amplitudes of the m1 patterns in units of their spread, whitened jointly (C0^-1/2); M_l = whitened lagged covariance, singular values cut at .995. Then second = C0^1/2 (M p + (1 - M M')^1/2 q). Lets u turn into v, a layer feed the one above, wind feed T; m1 kept each pattern to itself.
Writes <out>.npz. Usage: m5_memory_matrix_fit.py <out>"""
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

M = dict(np.load("docs/ideas/upper_levels_2026-12-22/scripts_flight/m1_memory.npz")); wt = M["wt"]; K = 20; LL = (3, 6, 12, 24, 48); out = {}
def st(x, b): return np.concatenate([(x[:, v] * wt @ M["E"][b, v, :K].T) / M["sd"][b, v, :K] for v in range(3)], 1)
for b in range(3):
    for l in LL:
        p = np.concatenate([st(q[0], b) for q in P[b, l]]); q_ = np.concatenate([st(q[1], b) for q in P[b, l]]); print("belt", B[b], l, "h pairs", len(p), end=" ")
        if len(p) < 2000: print("too few"); continue
        C0 = (p.T @ p + q_.T @ q_) / 2 / len(p); w, e = np.linalg.eigh(C0); W = e / np.sqrt(w) @ e.T; Q = e * np.sqrt(w) @ e.T; m = W @ (q_.T @ p / len(p)) @ W
        z = m * np.sqrt(len(p)); m = m * np.clip(1 - 9 / np.maximum(z ** 2, 1e-9), 0, 1)   # entries within 3 standard errors of zero go
        u, s, vt = np.linalg.svd(m); print("off-diagonal share of squared entries", round(1 - (np.diag(m) ** 2).sum() / (m ** 2).sum(), 2), "largest singular values", s[:4].round(3)); m = u * np.minimum(s, .995) @ vt
        w2, e2 = np.linalg.eigh(np.eye(3 * K) - m @ m.T); out[f"A{b}_{l}"] = Q @ m @ W; out[f"B{b}_{l}"] = Q @ (e2 * np.sqrt(np.maximum(w2, 0)) @ e2.T) @ W
np.savez(sys.argv[1], K=K, **out)
