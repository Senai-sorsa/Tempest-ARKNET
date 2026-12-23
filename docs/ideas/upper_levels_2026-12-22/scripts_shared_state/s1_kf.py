"""Idea 1: a tiny Kalman filter on the net's misses (no neural net in the state).
Miss r = (truth - mean) / spread of the base net at 42 outputs, from nets that never saw the block. K = 8 joint u/v/T height shapes from the SHARED part of the
misses (products between different stations in the same 10 days x region). Per shape: x = 12 latitude bumps x (zonal mean, wave 1, wave 2) = 60 numbers;
x(t+1) = a x(t) + noise, a one number per element, noise covariance full, both by EM on the other blocks (4 day steps). Balloons are averaged in 10 x 20 degree
cells per day; the noise of a cell mean = a_k + b_k / n. Correction of a column: mean + spread * shapes * x(place); spread^2 x (1 - variance explained).
Few balloons: the filter's doubt stays at the long-run value and the correction fades to zero by itself.

RULE (written before the first run). Judged stations and blocks new (s0_base.py), delay 1 day, 95 % interval from resampling years:
 PASS = u at 23-34 km at least 5 % better AND every zone x variable (all heights) not worse by more than 1 % with its interval above 0,
        AND T south of 50 S not worse by more than 1 % (point value). KILL = u at 23-34 km less than 2 % better.
 Noise inflation (1, 3, 10; days are not independent) is chosen per fold on the OTHER blocks. Delays 1, 5, 10, 30 days all reported.
Rival (idea 7): the mean miss of balloons within 10 degrees latitude, 20 days, sum / (n + 5), same shapes, no waves.
Writes <SS>/kf_<f>.npz. Usage: s1_kf.py <folds>"""
import os, sys, time
from s0_base import *
K, LAGS, INFL, STEP = 8, (1, 5, 10, 30), (1, 3, 10), 4
CEN = np.array([-80, -62, -45, -30, -16, -5, 5, 16, 30, 45, 62, 80.]); WID = np.array([16, 15, 14, 13, 11, 9, 9, 11, 13, 14, 15, 16.])
DAY = M["time"].astype("datetime64[D]").astype(int); D0 = int(np.datetime64("1991-01-01").astype(int)); ND = int(np.datetime64("2021-12-31").astype(int)) - D0 + 1; DAY = DAY - D0
YRD = (np.datetime64("1991-01-01") + np.arange(ND)).astype("datetime64[Y]").astype(int) + 1970
def H_(lat, lon):
    b = np.exp(-.5 * ((lat[:, None] - CEN) / WID) ** 2); b /= b.sum(1, keepdims=True); c = np.cos(np.radians(lat))[:, None]; l = np.radians(lon)[:, None]
    return np.concatenate([b] + [b * c * g(m * l) for m in (1, 2) for g in (np.cos, np.sin)], 1)
def load_base():
    """i, r (n, 42), mu, sd, held, src, fold for all grp 0/1 rows"""
    z = [np.load(os.path.join(SS, f"base_{f}.npz")) for f in range(6)]; i, mu, sd, h, s = (np.concatenate([a[k] for a in z]) for k in ("i", "mu", "sd", "held", "src"))
    o = np.argsort(i); i, mu, sd, h, s = i[o], mu[o], sd[o], h[o], s[o]; _, Y = xy(i); return i, np.clip((Y - mu) / sd, -6, 6).astype("f4"), Y, mu, sd, h, s
def shapes(r, i):
    """shared covariance between stations -> shapes V (42, K) and the rest N (42, 42)"""
    g = DAY[i] // 10 * 10000 + ((M["lat"][i] + 90) // 12).astype(int) * 100 + ((M["lon"][i] + 180) // 40).astype(int); st = M["st"][i]
    gs, ks = np.unique(g * 10000 + st, return_inverse=True); a = np.nan_to_num(r); w = np.isfinite(r).astype("f4"); n = len(gs)
    S, W = np.zeros((n, 42), "f4"), np.zeros((n, 42), "f4"); np.add.at(S, ks, a); np.add.at(W, ks, w); m = np.where(W > 0, S / np.maximum(W, 1), 0); o = (W > 0).astype("f4")     # station means
    gg = gs // 10000; _, kg = np.unique(gg, return_inverse=True); q = kg.max() + 1; SM, SO = np.zeros((q, 42), "f4"), np.zeros((q, 42), "f4"); np.add.at(SM, kg, m); np.add.at(SO, kg, o)
    c = np.maximum(SO.max(1), 1) - 1; ok = c > 0; s = 1 / c[ok]; num = (SM[ok] * s[:, None]).T @ SM[ok] - (m * np.where(ok, 1 / np.maximum(c, 1), 0)[kg][:, None]).T @ m; den = (SO[ok] * s[:, None]).T @ SO[ok] - (o * np.where(ok, 1 / np.maximum(c, 1), 0)[kg][:, None]).T @ o
    C = num / den; C = (C + C.T) / 2; e, v = np.linalg.eigh(C); e, v = e[::-1], v[:, ::-1]; T = (a.T @ a) / np.maximum(w.T @ w, 1); N = T - (v[:, :K] * np.maximum(e[:K], 0)) @ v[:, :K].T; a_, b_ = np.linalg.eigh((N + N.T) / 2)
    return v[:, :K] * np.sqrt(42), np.maximum(e[:K], 0) / 42, (b_ * np.maximum(a_, .03)) @ b_.T, np.trace(C) / 42
def project(r, V, N):
    """masked least squares amplitudes z (n, K) and their error variance"""
    ok = np.isfinite(r); pat, k = np.unique(np.packbits(ok, axis=1), axis=0, return_inverse=True); k = k.ravel(); z, e = np.zeros((len(r), K), "f4"), np.full((len(r), K), 1e6, "f4"); od = np.argsort(k, kind="stable"); cut = np.searchsorted(k[od], np.arange(len(pat) + 1))
    for p in range(len(pat)):
        j = od[cut[p]:cut[p + 1]]; m = ok[j[0]]
        if m.sum() < 9: continue
        G = V[m].T @ np.linalg.inv(N[np.ix_(m, m)]); Q = np.linalg.inv(G @ V[m] + 1e-2 * np.eye(K)); z[j] = r[j][:, m] @ (Q @ G).T; e[j] = np.diag(Q)
    return z, e
def cells(i, z, e, step):
    """cell means per `step` days -> dict step -> (H (c, J), zbar (c, K), mean error var (c, K), n (c,))"""
    la, lo = M["lat"][i], M["lon"][i]; key = (DAY[i] // step).astype(np.int64) * 1000 + ((la + 90) // 10).astype(int) * 20 + ((lo + 180) // 20).astype(int) % 18
    good = e[:, 0] < 1e5; i, z, e, la, lo, key = i[good], z[good], e[good], la[good], lo[good], key[good]; u, k = np.unique(key, return_inverse=True); n = np.bincount(k); w = 1 / (e + .5); s = np.stack([np.bincount(k, w[:, q]) for q in range(K)], 1)
    zb = np.stack([np.bincount(k, w[:, q] * z[:, q]) for q in range(K)], 1) / s; neff = s * .5                                 # neff: number of full columns this cell is worth
    c = np.radians(lo); lb = np.degrees(np.arctan2(np.bincount(k, np.sin(c)), np.bincount(k, np.cos(c)))); h = H_(np.bincount(k, la) / n, lb); t = u // 1000; cut = np.searchsorted(t, np.arange(ND // step + 2)); b = np.array([np.average((z[:, q] - zb[k, q]) ** 2 * (n[k] > 2), weights=w[:, q]) / max(np.average(1. * (n[k] > 2), weights=w[:, q]), 1e-3) for q in range(K)]) 
    return h, zb, neff, cut, b
def upd(x, P, Hh, R, zb):
    """one filter step for all shapes; covariance form (cells < 60) -> x, P"""
    HP = Hh @ P; S = HP @ Hh.T; k = np.arange(len(Hh)); S[:, k, k] += R.T; G = np.linalg.solve(S, HP).transpose(0, 2, 1)
    x = x + np.einsum("kic,ck->ki", G, zb - Hh @ x.T); P = P - G @ HP; return x, (P + P.transpose(0, 2, 1)) / 2
def em(cel, use, it=8, log=None):
    h, zb, ne, cut, b = cel; T = len(use); J = h.shape[1]; A = np.full((K, J), .9); I = np.eye(J)
    Q = np.stack([I * .4 * (1 - .9 ** 2)] * K); a = np.full(K, .5)
    for t_ in range(it):
        Pinf = Q / (1 - A[:, :, None] * A[:, None, :]); x, P = np.zeros((K, J)), Pinf.copy(); X, PP, XP, PM = np.zeros((T, K, J)), np.zeros((T, K, J, J), "f4"), np.zeros((T, K, J)), np.zeros((T, K, J, J), "f4")
        for t in range(T):
            x = A * x; P = A[:, :, None] * P * A[:, None, :] + Q; XP[t], PM[t] = x, P; c = slice(cut[t], cut[t + 1])
            if use[t] and c.stop > c.start:
                x, P = upd(x, P, h[c], a + b / ne[c], zb[c])
            X[t], PP[t] = x, P
        S00, S11, S10 = np.zeros((K, J, J)), np.zeros((K, J, J)), np.zeros((K, J)); C10 = np.zeros((K, J, J)); xs, Ps = X[-1], PP[-1].astype(float); ra, rn = np.zeros(K), np.zeros(K)
        for t in range(T - 1, -1, -1):
            if t < T - 1:
                G = (PP[t] * A[:, None, :]) @ np.linalg.inv(PM[t + 1].astype(float)); xn, Pn = xs, Ps; xs = X[t] + np.einsum("kij,kj->ki", G, xn - XP[t + 1]); Ps = PP[t] + G @ (Pn - PM[t + 1]) @ G.transpose(0, 2, 1)
                S11 += Pn + xn[:, :, None] * xn[:, None]; S00 += Ps + xs[:, :, None] * xs[:, None]; C10 += Pn @ G.transpose(0, 2, 1) + xn[:, :, None] * xs[:, None]
            c = slice(cut[t], cut[t + 1])
            if use[t] and c.stop > c.start:
                Hh = h[c]; v = (zb[c] - Hh @ xs.T) ** 2 + ((Hh @ Ps) * Hh).sum(-1).T - b / ne[c]; w = ne[c] / (ne[c] + 1); ra += (w * v).sum(0); rn += w.sum(0)
        A = np.clip(np.einsum("kii->ki", C10) / np.einsum("kii->ki", S00), 0, .999); Q = (S11 - C10 * A[:, None, :] - A[:, :, None] * C10.transpose(0, 2, 1) + A[:, :, None] * S00 * A[:, None, :]) / (T - 1); Q = (Q + Q.transpose(0, 2, 1)) / 2 + 1e-6 * I; a = np.maximum(ra / rn, .01)
        if log: log(f"  em {t_}: memory in days, median over elements " + " ".join(f"{-STEP / np.log(np.median(A[k])):.0f}" for k in range(K)) + "  a " + " ".join(f"{q:.2f}" for q in a))
    return A, Q, a
def run(cel, par, infl, tgt):
    """daily filter; tgt = (day, H) of the targets -> xhat (n, lags, K), explained variance (n, lags, K), long-run variance (n, K)"""
    A2, Q2, a = par; h, zb, ne, cut, b = cel; J = h.shape[1]; Pinf = Q2 / (1 - A2[:, :, None] * A2[:, None, :]); A = A2 ** (1 / STEP); Q = Pinf * (1 - A[:, :, None] * A[:, None, :]); x, P = np.zeros((K, J)), Pinf.copy()
    td, tH = tgt; od = np.argsort(td, kind="stable"); tc = np.searchsorted(td[od], np.arange(ND + 1)); m, e = np.zeros((len(td), len(LAGS), K), "f4"), np.zeros((len(td), len(LAGS), K), "f4"); AL = [A ** L for L in LAGS]
    for t in range(ND):
        x = A * x; P = A[:, :, None] * P * A[:, None, :] + Q; c = slice(cut[t], cut[t + 1])
        if c.stop > c.start:
            x, P = upd(x, P, h[c], infl * (a + b / ne[c]), zb[c])
        for l, L in enumerate(LAGS):
            if t + L < ND:
                j = od[tc[t + L]:tc[t + L + 1]]
                if len(j): g = tH[j]; m[j, l] = g @ (AL[l] * x).T; e[j, l] = (((g * AL[l][:, None]) @ (Pinf - P)) * (g * AL[l][:, None])).sum(-1).T
    return m, np.maximum(e, 0), np.einsum("ni,kij,nj->nk", tH, Pinf, tH, optimize=True).astype("f4")
def apply(mu, sd, V, m, e): return mu + sd * (m @ V.T), sd * np.sqrt(np.clip(1 - e @ (V ** 2).T, .15, 1))
if __name__ == "__main__":
    i, r, Y, mu, sd, held, src = load_base(); bk = block(M["yr"][i]); la, lo, dy = M["lat"][i], M["lon"][i], DAY[i]; HT = H_(la, lo).astype("f4"); st = M["st"][i]; log = lambda s: print(s, flush=True)
    for f in map(int, sys.argv[1:]):
        o = os.path.join(SS, f"kf_{f}.npz")
        if os.path.exists(o): continue
        t0 = time.time(); fit_ = src & (bk != f); V, ev, N, tr_ = shapes(r[fit_], i[fit_]); z, e = project(r, V, N); log(f"fold {f}: shared share of the variance {tr_:.2f}; first {K} shapes hold {ev.sum() / tr_:.2f} of it; by shape " + " ".join(f"{q:.3f}" for q in ev))
        use2 = np.array([block(YRD[min(STEP * t, ND - 1)]) != f for t in range(ND // STEP)]); par = em(cells(i[src], z[src], e[src], STEP), use2, log=log); log(f"  em done {time.time() - t0:.0f}s")
        cd = cells(i[src], z[src], e[src], 1); hj = np.flatnonzero(held); best = None; cb = crps_g(Y[hj], mu[hj], sd[hj])
        for q in INFL:
            R = run(cd, par, q, (dy[hj], HT[hj])); c = crps_g(Y[hj], *apply(mu[hj], sd[hj], V, R[0][:, 0], R[1][:, 0])); s = np.nanmean((c / np.nanmean(cb, 0))[bk[hj] != f]) / np.nanmean((cb / np.nanmean(cb, 0))[bk[hj] != f]); log(f"  inflation {q}: other blocks CRPS ratio {s:.4f}  {time.time() - t0:.0f}s")
            if best is None or s < best[0]: best = (s, q, R)
        # states for the second net: a training column never sees its own station (two halves of the source stations)
        half = np.random.default_rng(5).permutation(st.max() + 1)[st] % 2; ms, es = np.zeros((len(i), len(LAGS), K), "f4"), np.zeros((len(i), len(LAGS), K), "f4")
        for u in (0, 1):
            s_ = src & (half != u); j = np.flatnonzero(src & (half == u)); a_ = run(cells(i[s_], z[s_], e[s_], 1), par, best[1], (dy[j], HT[j])); ms[j], es[j] = a_[0], a_[1]
        ms[hj], es[hj] = best[2][0], best[2][1]; np.savez(o, V=V, ev=ev, N=N, A=par[0], Q=par[1], a=par[2], b=cd[4], infl=best[1], m=ms, e=es, pinf=np.einsum("ni,kij,nj->nk", HT, par[1] / (1 - par[0][:, :, None] * par[0][:, None]), HT, optimize=True).astype("f4")); log(f"  saved, inflation {best[1]}, {time.time() - t0:.0f}s")
