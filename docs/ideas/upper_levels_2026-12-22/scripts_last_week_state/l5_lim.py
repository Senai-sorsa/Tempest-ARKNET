"""Idea 2, the map step (linear step operator, LIM). Usage: l5_lim.py <cache dir>
State = ERA5 anomaly maps of T and u (zonal mean and waves 1-3, 18-58 km, area weighted) in 80 principal components. Step: E(today) from P(L days ago), P x season and, in version J,
today's chain map (40 components), by ridge, trained on 1991-2003 ONLY (ridge picked on 1999-2003), so the later fit on 2004-14 sees honest forecasts.
Versions: L = lag state only; J = joint with the chain's map of today. Writes lim_{L}.npy: (row, 2 versions, 30 levels) T forecast anomaly.
Prints the error on ERA5 of 2004-14 as a sanity line only (no gain is claimed on ERA5)."""
import sys, numpy as np
from l2_feat_h import H, A0
W = sys.argv[1]; cl = np.load(W + "/clim.npz"); cE, cC = cl["E"][:, :, :, :2], cl["C"][:, :, :, :2]; K = np.arange(0, 21); la = np.arange(84, -85, -6.)
sw = np.sqrt(np.cos(np.deg2rad(la)))[None, :, None, None].astype("f4"); s2 = 2 ** .5
def coefs(f):
    """(day, lat, lon, lev) -> zonal mean, cos and sin parts of waves 1-3"""
    G = np.fft.rfft(f, axis=2)[:, :, :4] / 36; return np.stack([G[:, :, 0].real] + [g for k in (1, 2, 3) for g in (s2 * G[:, :, k].real, s2 * G[:, :, k].imag)], 2).astype("f4")
def vec(f): return np.stack([coefs(f[..., v, :][..., K]) * sw * (1., .5)[v] for v in (0, 1)], -1).reshape(len(f), -1)
V, C, day = [], [], []
for y in range(1991, 2024):
    g = np.load(f"{W}/g_{y}.npz"); d = A0(g["date"]); h = H(d).astype("f4"); day.append(d)
    V.append(vec(g["E"][:, :, :, :2].astype("f4") - np.tensordot(h, cE, (1, 0)))); C.append(vec(g["C"][:, :, :, :2].astype("f4") - np.tensordot(h, cC, (1, 0))))
V, C, day = np.concatenate(V), np.concatenate(C), np.concatenate(day); yr = day.astype("M8[D]").astype("M8[Y]").astype(int) + 1970; tr = yr <= 2003; t = (yr >= 2004) & (yr <= 2014); hs = H(day)[:, 1:3]
def pcs(X, q):
    m = X[tr].mean(0); a = X[tr] - m; w, u = np.linalg.eigh(a @ a.T); u = u[:, ::-1][:, :q]; e = a.T @ u; e /= np.linalg.norm(e, axis=0); return m, e, (X - m) @ e, w[::-1][:q].sum() / w.sum()
mE, eE, pE, fr = pcs(V, 80); _, _, pC, fc = pcs(C, 40); print(f"variance kept ERA5 {fr:.2f} chain {fc:.2f}")
r = np.load(W + "/rows.npz"); rd, rl, ro = r["day"], r["lat"].astype(float), np.deg2rad(r["lon"].astype(float)); ix = {d: i for i, d in enumerate(day)}; today = np.array([ix[d] for d in rd])
a = np.clip((84 - rl) / 6, 0, 27.999); i = a.astype(int); a = (a - i)[:, None]; cw = np.sqrt(np.cos(np.deg2rad(la)))
B = np.stack([np.ones(len(ro))] + [g for k in (1, 2, 3) for g in (s2 * np.cos(k * ro), -s2 * np.sin(k * ro))], 1).astype("f4")
def ridge(X, Y, l):
    sc = X.std(0) + 1e-9; X = X / sc; return np.linalg.solve(X.T @ X + l * len(X) * np.eye(X.shape[1]), X.T @ Y) / sc[:, None]
se = lambda x: np.c_[x, x * hs[:, :1], x * hs[:, 1:]]
for L in (5, 10, 20, 40):
    old = np.full(len(day), -1)
    for q, d in enumerate(day):
        c = np.flatnonzero((d - day >= L - 1) & (d - day <= L + 3))
        if len(c): old[q] = c[abs(d - day[c] - L).argmin()]
    P = pE[old]; ok = old >= 0; out = np.zeros((len(rd), 2, 30), "f2"); m = ok & tr; damp = (P[m] * pE[m]).sum(0) / (P[m] ** 2).sum(0)
    line = f"age {L:2d}: rms error / rms anomaly of the maps, 2004-14: damped persistence {np.sqrt(((pE - P * damp)[t] ** 2).sum() / (pE[t] ** 2).sum()):.3f}"
    for vi, X in enumerate((se(P), np.c_[se(P), se(pC)])):
        f, g = ok & (yr <= 1998), ok & (yr >= 1999) & (yr <= 2003); best = min((.03, .1, .3, 1., 3.), key=lambda l: ((pE[g] - X[g] @ ridge(X[f], pE[f], l)) ** 2).sum()); p = X @ ridge(X[m], pE[m], best)
        line += f" | {'LJ'[vi]} {np.sqrt(((pE - p)[t] ** 2).sum() / (pE[t] ** 2).sum()):.3f} (ridge {best})"
        full = (p @ eE.T).reshape(len(day), len(la), 7, len(K), 2)[..., 0] / cw[None, :, None, None]
        for s in range(0, len(rd), 20000):
            q = slice(s, s + 20000); G = full[today[q], i[q]] * (1 - a[q])[:, None] + full[today[q], i[q] + 1] * a[q][:, None]; out[q, vi, :21] = np.einsum("nc,nck->nk", B[q], G)
    out[:, :, 21:] = out[:, :, 20:21]; np.save(f"{W}/lim_{L}.npy", out); print(line, flush=True)
