"""T2 / T3: CRPS gain of flow information as a correction of the served net (mean shift linear in signed fields, log spread linear in log sizes).
Fit per variable x band x lead on 2021 by minimising Gaussian CRPS, scored on 2022. Base = own shift and scale per height (4 heights per band).
D base + log sd (recalibration, no new information); Sp + size of the 24 h run-to-run change at the place; Sn + around and upstream; Sg + gradient and texture;
Mj mean from signed changes to the runs 12 and 24 h older; Mg mean from the gradients; ALL = Mj + Mg + Sg; PL = ALL with the features of the next valid time."""
import os, sys
import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm
from fclib import load, crps, boot, VAR, BANDS
from tempest.profiles.to_heights import HEIGHTS
S = os.environ["ATMO"]; H = np.asarray(HEIGHTS, float); MODELS = ("D", "Sp", "Sn", "Sg", "Mj", "Mg", "ALL", "PL")


def fit(r, sd, Xm, Xs):
    """r = residual to remove; new residual r - Xm a, new sd = sd exp(Xs b)"""
    k = Xm.shape[1]; n = len(r); un = sd / sd.mean()

    def f(p):
        s = sd * np.exp(np.clip(Xs @ p[k:], -2, 2)); z = (r - un * (Xm @ p[:k])) / s; P = 2 * norm.cdf(z) - 1; q = 2 * norm.pdf(z) - 1 / np.sqrt(np.pi)
        return (s * (z * P + q)).mean() + 1e-4 * (p @ p), np.concatenate([-(Xm.T @ (P * un)), Xs.T @ (q * s)]) / n + 2e-4 * p
    p = minimize(f, np.zeros(k + Xs.shape[1]), jac=True, method="L-BFGS-B", options=dict(maxiter=60)).x
    return lambda r, sd, Xm, Xs, un0=sd.mean(): crps(r - sd / un0 * (Xm @ p[:k]), sd * np.exp(np.clip(Xs @ p[k:], -2, 2)))


def get(y, vi, ks):
    o = {k: [] for k in ("r", "sd", "G")}
    for m in range(1, 13):
        c = load(y, [m]); s = np.array(ks) + 44 * vi
        o["r"].append((c["err"] + c["mu"])[..., s]); o["sd"].append(c["sd"][..., s])
        with np.load(f"{S}/feat_{y}{m:02d}.npz") as f:
            g = f["G"][:, :, ks]
        g = g.reshape(-1, 10, *g.shape[1:]).astype(np.float32); o["G"].append(g[..., [4 * a + vi for a in range(7)] + [2, 6]])      # own variable + T gradient
    return {k: np.concatenate(v) for k, v in o.items()}


tot = {}
for vi, v in enumerate(VAR):
    allk = [np.flatnonzero((H >= lo) & (H <= hi))[np.linspace(0, ((H >= lo) & (H <= hi)).sum() - 1, 4).astype(int)] for lo, hi in BANDS.values()]
    ks = np.concatenate(allk); d1, d2 = get(2021, vi, ks), get(2022, vi, ks)
    for b, bn in enumerate(BANDS):
        for L in range(10):
            def rows(d, roll=0):
                sl = slice(4 * b, 4 * b + 4); r, sd, G = d["r"][:, L][..., sl], d["sd"][:, L][..., sl], np.nan_to_num(np.roll(d["G"], roll, 0)[:, L][..., sl, :])
                ok = np.isfinite(r); sh = r.shape; I = np.broadcast_to(np.eye(4), (*sh, 4)); u = np.nanmean(sd)
                lg = lambda x: np.log(np.abs(x) / sd + .05); ls = np.log(sd / u)
                one = lambda *a: np.stack(a, -1)
                f = dict(j=one(*(np.clip(G[..., a] / sd, -5, 5) for a in (3, 4))), g=one(*(np.clip(G[..., a] / sd, -5, 5) for a in (0, 1))), ls=ls[..., None],
                         sp=lg(G[..., 4])[..., None], sn=one(lg(G[..., 5]), lg(G[..., 6])), sg=one(lg(np.hypot(G[..., 0], G[..., 1])), lg(G[..., 2]), np.log(np.hypot(G[..., 7], G[..., 8]) + .05)))
                return r, sd, ok, I, f
            A, B, P, Q = rows(d1), rows(d2), rows(d1, 1), rows(d2, 1)

            def X(T, m):
                r, sd, ok, I, f = T
                mm = [I] + ([f["j"]] if m in ("Mj", "ALL", "PL") else []) + ([f["g"]] if m in ("Mg", "ALL", "PL") else [])
                ss = [I] + ([f["ls"]] if m != "base" else []) + ([f["sp"]] if m in ("Sp", "Sn", "Sg", "ALL", "PL") else []) + ([f["sn"]] if m in ("Sn", "Sg", "ALL", "PL") else []) + ([f["sg"]] if m in ("Sg", "ALL", "PL") else [])
                return np.concatenate(mm, -1), np.concatenate(ss, -1)
            sc = {"raw": crps(B[0], B[1])}
            for m in ("base", *MODELS):
                a, t = (P, Q) if m == "PL" else (A, B); Xm, Xs = X(a, m); ok = a[2].copy(); ok[:, 1::2] = False   # every 2nd place is enough to fit
                pr = fit(a[0][ok].astype(float), a[1][ok].astype(float), Xm[ok].astype(float), Xs[ok].astype(float)); Ym, Ys = X(t, m); sc[m] = pr(t[0], t[1], Ym, Ys)
            for m in sc: tot.setdefault((v, bn, m), []).append(sc[m].astype(np.float32))
        line = []
        for g, sl in (("d1-3", slice(0, 3)), ("d4-6", slice(3, 6)), ("d7-9", slice(6, 9)), ("d10", slice(9, 10))):
            T = {m: np.stack(tot[v, bn, m][sl], 1) for m in sc}
            q = lambda m, x="base": 100 * (boot(T[m], T[x], 1)[0] - 1); e = [100 * (x - 1) for x in boot(T["ALL"], T["D"])]
            print(f"{v:2s} {bn:5s} {g:5s} base/raw {q('base', 'raw'):+.2f} | vs base: " + " ".join(f"{m} {q(m):+.2f}" for m in MODELS) + f" | ALL vs D {e[0]:+.2f} [{e[1]:+.2f}, {e[2]:+.2f}]", flush=True)
