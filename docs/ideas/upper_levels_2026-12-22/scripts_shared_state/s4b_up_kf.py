"""Idea 4, second half: the filter on the misses of the 36-76 km net. Rule in s4_up.py. One step = one date (about 10 days).
Inflation of the cell noise (1, 3, 10) chosen on the other blocks. Also a rival: the mean miss of the date before in 15 degree latitude bands, times one fitted number per output.
Writes <SS>/upkf_<f>.npz. Usage: s4b_up_kf.py <folds>"""
from s4_up import *
import s1_kf as kf
from lib import crps_g
K = kf.K; L10 = (1, 2, 3); W = 63
def shapes(r, t, lat, lon):
    """cells of one date: shared covariance = products between the two hour-free halves of a 12 x 40 degree cell"""
    g = t * 1000 + ((lat + 90) // 12).astype(int) * 10 + ((lon + 180) // 40).astype(int) % 9; h = np.random.default_rng(0).integers(0, 2, len(t)); u, k = np.unique(g, return_inverse=True); S = []
    for q in (0, 1): w = (np.isfinite(r) & (h == q)[:, None]).astype("f4"); s, n = np.zeros((len(u), W), "f4"), np.zeros((len(u), W), "f4"); np.add.at(s, k, np.nan_to_num(r) * w); np.add.at(n, k, w); S.append((np.where(n > 0, s / np.maximum(n, 1), 0), n > 0))
    C = (S[0][0].T @ S[1][0]) / (S[0][1].T.astype("f4") @ S[1][1].astype("f4")); C = (C + C.T) / 2; e, v = np.linalg.eigh(C); e, v = e[::-1], v[:, ::-1]; return v[:, :K] * np.sqrt(W), np.maximum(e[:K], 0) / W, np.trace(C) / W
def project(r, V):
    ok = np.isfinite(r).all(1); z = np.full((len(r), K), np.nan, "f4"); z[ok] = r[ok] @ V / W; return z
def cells(t, lat, lon, z, T):
    ok = np.isfinite(z[:, 0]); t, lat, lon, z = t[ok], lat[ok], lon[ok], z[ok]; g = t.astype(np.int64) * 1000 + ((lat + 90) // 10).astype(int) * 20 + ((lon + 180) // 20).astype(int) % 18; u, k = np.unique(g, return_inverse=True); n = np.bincount(k); zb = np.stack([np.bincount(k, z[:, q]) for q in range(K)], 1) / n[:, None]
    cl = np.cos(np.radians(lon)); sl = np.sin(np.radians(lon)); lb = np.degrees(np.arctan2(np.bincount(k, sl), np.bincount(k, cl))); m = n[k] > 2; b = np.array([(((z[:, q] - zb[k, q]) ** 2)[m] * (n[k] / (n[k] - 1.))[m]).mean() for q in range(K)])
    return kf.H_(np.bincount(k, lat) / n, lb), zb, np.repeat(n[:, None].astype(float), K, 1), np.searchsorted(u // 1000, np.arange(T + 1)), b
def run(cel, par, infl, td, tH, T):
    A, Q, a = par; h, zb, ne, cut, b = cel; J = h.shape[1]; Pinf = Q / (1 - A[:, :, None] * A[:, None, :]); x, P = np.zeros((K, J)), Pinf.copy(); od = np.argsort(td, kind="stable"); tc = np.searchsorted(td[od], np.arange(T + 1)); m, e = np.zeros((len(td), len(L10), K), "f4"), np.zeros((len(td), len(L10), K), "f4")
    for t in range(T):
        x = A * x; P = A[:, :, None] * P * A[:, None, :] + Q; c = slice(cut[t], cut[t + 1])
        if c.stop > c.start: x, P = kf.upd(x, P, h[c], infl * (a + b / ne[c]), zb[c])
        for l, L in enumerate(L10):
            if t + L < T: j = od[tc[t + L]:tc[t + L + 1]]; AL = A ** L; g = tH[j]; m[j, l] = g @ (AL * x).T; e[j, l] = np.einsum("ni,kij,nj->nk", g, AL[:, :, None] * (Pinf - P) * AL[:, None], g, optimize=True)
    return m, np.maximum(e, 0)
def apply(mu, sd, V, m, e): return mu + sd * (m @ V.T), sd * np.sqrt(np.clip(1 - e @ (V ** 2).T, .15, 1))
def step_of(d):
    u = np.unique(d["mmdd"]); assert len(u) == 36, len(u); return (d["year"].astype(int) - 1991) * 36 + np.searchsorted(u, d["mmdd"])
if __name__ == "__main__":
    d = load(); f_ = blk(d["year"]); Y = d["X"][:, :3][:, :, ft.OUT_K].reshape(-1, W); lat, lon = d["lat"].astype(float), d["lon"].astype(float); t = step_of(d); T = 36 * 31; mu, sd = np.zeros_like(Y), np.zeros_like(Y); log = lambda s: print(s, flush=True)
    for f in range(6): q = np.load(os.path.join(SS, f"up_{f}.npz")); mu[f_ == f], sd[f_ == f] = q["mu"], q["sd"]
    r = np.clip((Y - mu) / sd, -6, 6).astype("f4"); HT = kf.H_(lat, lon).astype("f4"); jd = np.random.default_rng(9).random(len(t)) < .25; cb = crps_g(Y, mu, sd)          # judged: a random quarter of the columns
    for f in map(int, sys.argv[1:]):
        t0 = time.time(); V, ev, tr_ = shapes(r[f_ != f], t[f_ != f], lat[f_ != f], lon[f_ != f]); z = project(r, V); log(f"fold {f}: shared share {tr_:.2f}, shapes hold {ev.sum() / tr_:.2f}"); cel = cells(t, lat, lon, z, T); use = blk(1991 + np.arange(T) // 36) != f; par = kf.em(cel, use, it=10); log(f"  memory in days by shape " + " ".join(f"{-10 / np.log(np.median(par[0][k])):.0f}" for k in range(K))); best = None; j = np.flatnonzero(jd)
        for q in (1, 3, 10):
            R = run(cel, par, q, t[j], HT[j], T); c = crps_g(Y[j], *apply(mu[j], sd[j], V, R[0][:, 0], R[1][:, 0])); o = f_[j] != f; s = np.nanmean(np.nanmean(c[o], 0) / np.nanmean(cb[j][o], 0)); log(f"  inflation {q}: other blocks {s:.4f} {time.time() - t0:.0f}s")
            if best is None or s < best[0]: best = (s, q, R)
        w = f_[j] == f; np.savez(os.path.join(SS, f"upkf_{f}.npz"), j=j[w], m=best[2][0][w], e=best[2][1][w], V=V, A=par[0], Q=par[1], a=par[2], infl=best[1])
