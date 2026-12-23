"""Landing-point test on the DEV balloons (2022-23 only, 44 stations): a body under a parachute released at height top drifts with the wind,
displacement = sum (u,v)/w dz, w = 8 m/s * exp(z/14.4 km) (fall speed grows as density^-1/2). Members against the balloon itself.
Prints energy score ratio to the first arm (station bootstrap), share inside the drawn 90 % ellipse (Hotelling limit for M members), error/spread.
Look only, nothing fitted. Earth-GRAM only as a ratio."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd
from scipy.stats import f as Fd
import rebuild_bench as RB, earthgram_global as EG
c, y, m, cl = RB.load(); H = EG.heights(); yr = c.year.to_numpy(); dev = (yr == 2022) | (yr == 2023); st = c.station.to_numpy()[dev]
Y = np.stack([y["u"][dev], y["v"][dev]], -1); assert yr[dev].max() == 2023
TOPS = (1000, 3000, 5000, 12000, 18000); w = 8 * np.exp(H / 14400.); dz = np.gradient(H)
W = np.stack([np.where(H <= t, dz / w, 0) for t in TOPS]) / 1e3                     # km per (m/s)
def land(x): return np.einsum("...hk,th->...tk", x, W)
def es(x, t):                                                                       # fair energy score, x (n,M,2)
    a = np.linalg.norm(x - t[:, None], axis=-1).mean(1); M = x.shape[1]; s = np.zeros(len(x))
    for k in range(1, M): s += np.linalg.norm(x - np.roll(x, k, 1), axis=-1).mean(1)
    return a - .5 * s / (M - 1)
def inside(x, t, q=.9):
    M = x.shape[1]; mu = x.mean(1); d = x - mu[:, None]; C = np.einsum("nmi,nmj->nij", d, d) / (M - 1); e = t - mu
    r = np.einsum("ni,nij,nj->n", e, np.linalg.inv(C), e); return r < 2 * (M * M - 1) / (M * (M - 2)) * Fd.ppf(q, 2, M - 2), np.sum(e * e, 1), np.trace(C, axis1=1, axis2=2) * (1 + 1 / M), e
arms = sys.argv[1:]; fill = np.isfinite(Y).all(-1)
ok = np.stack([(fill | (H > t)).all(1) for t in TOPS], 1); yl = land(np.nan_to_num(Y)); us = np.unique(st); rng = np.random.default_rng(0); S = {}
print("cases per top", dict(zip(TOPS, ok.sum(0))))
for a in arms:
    z = np.load(f"data/kit/rebuild/{a}.npz"); assert list(z["case"]) == c.case.tolist()
    x = np.stack([z["u"][dev], z["v"][dev]], -1); good = np.isfinite(x).all((1, 2, 3)); xl = land(np.nan_to_num(x))
    for i, t in enumerate(TOPS):
        k = ok[:, i] & good; e = np.full(len(k), np.nan); e[k] = es(xl[k][:, :, i], yl[k][:, i]); S[a, t] = e; n, er, sp, ev = inside(xl[k][:, :, i], yl[k][:, i])
        cs = pd.Series(n).groupby(st[k]).mean(); line = f"{a[:44]:44s} top {t:6d} n {k.sum()} inside90 {n.mean():.3f} (stations 10-90 % {cs.quantile(.1):.2f}-{cs.quantile(.9):.2f}) err/spread {np.sqrt(er.sum() / sp.sum()):.2f} bias E {ev[:, 0].mean():+.2f} N {ev[:, 1].mean():+.2f} km"
        if a != arms[0]:
            b = S[arms[0], t]; q = np.isfinite(e) & np.isfinite(b); A = np.array([e[q & (st == s)].sum() for s in us]); B = np.array([b[q & (st == s)].sum() for s in us]); r = rng.integers(0, len(us), (2000, len(us)))
            g = 100 * (A[r].sum(1) / B[r].sum(1) - 1); line += f" | energy score vs first {100 * (A.sum() / B.sum() - 1):+.1f} % [{np.quantile(g, .025):+.1f},{np.quantile(g, .975):+.1f}]"
        print(line, flush=True)
