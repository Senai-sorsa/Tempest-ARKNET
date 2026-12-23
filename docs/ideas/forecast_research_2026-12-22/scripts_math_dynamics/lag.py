"""Test B: Takens / bred vectors. Does yesterday's run (same valid time, lead + 24 h, and + 48 h) tell something about the served net's residual?
d1 = fc(L+24) - fc(L), d2 = fc(L+48) - fc(L). Fit 2021, look 2022. All scores against served net + dull (shift and scale per lead x height, fitted 2021).
KILL RULE (written before the run): mean (M) or spread (S) use must cut CRPS by >= 2 % (CI < 0) in >= 4 of 12 u, v, T cells at some lead of day 3-8, else dead.
Variants: M1 same height, one slope per lead x height; M2 ridge from 15+15 patterns of (d1, d2) to all heights; S scale = exp(a + b log q),
q = smoothed abs(d1)/sd per variable; B = M2 + S; P = M2 + S with d taken from another valid time of the month (placebo)."""
import numpy as np, sys
from scipy.ndimage import uniform_filter1d
from scipy.optimize import minimize
import fclib as F
D = 132; NL = 8   # u v T; days 1-8 have two older runs
def prep(y):
    C = F.load(y); err, mu, sd = (C[k][..., :D] for k in ("err", "mu", "sd"))
    z = (err + mu)[:, :NL] / sd[:, :NL]; s = sd[:, :NL]
    d1 = (err[:, 1:NL + 1] - err[:, :NL]) / s; d2 = (err[:, 2:NL + 2] - err[:, :NL]) / s
    ok = np.isfinite(z).all(-1) & np.isfinite(d1).all(-1) & np.isfinite(d2).all(-1)
    print(y, z.shape, "finite", ok.mean(), flush=True)
    perm = np.concatenate([np.roll(np.arange(k, min(k + 5, len(z))), 1) for k in range(0, len(z), 5)])
    return dict(z=z, s=s, d1=d1, d2=d2, ok=ok, perm=perm, valid=C["valid"])
def q_of(d):
    a = np.abs(d).reshape(*d.shape[:-1], 3, 44); return np.log(uniform_filter1d(a, 7, axis=-1).reshape(d.shape) + .1)
def nll_fit(z, q):   # per height: log scale = a + b q, Gaussian likelihood, Newton
    a = np.log(z.std(0)); b = np.zeros(z.shape[1]); m = q.mean(0); x = q - m
    for _ in range(12):
        w = z ** 2 * np.exp(-2 * (a + b * x)); g0 = (1 - w).mean(0); g1 = ((1 - w) * x).mean(0)
        h00 = 2 * w.mean(0); h01 = 2 * (w * x).mean(0); h11 = 2 * (w * x * x).mean(0); det = h00 * h11 - h01 ** 2
        a -= (h11 * g0 - h01 * g1) / det; b -= (h00 * g1 - h01 * g0) / det
    return a, b, m
A, B = prep(2021), prep(2022); out = {}
for l in range(NL):
    def flat(P, d1=None):
        o = P["ok"][:, l]; return o
    oa, ob = A["ok"][:, l], B["ok"][:, l]
    za, zb, sb = A["z"][:, l][oa], B["z"][:, l][ob], B["s"][:, l][ob]
    vi = np.repeat(np.arange(len(ob))[:, None], ob.shape[1], 1)[ob]
    sh, sc = za.mean(0), za.std(0)
    def pats(d, V=None):
        if V is None: V = np.linalg.eigh(d.T @ d / len(d))[1][:, -15:]
        return d @ V, V
    def features(P, o, roll):
        i = P["perm"] if roll else np.arange(len(o)); return P["d1"][i][:, l][o], P["d2"][i][:, l][o]
    res = {"dull": F.crps(zb - sh, sc)}; sl = None
    for tag, roll in (("", 0), ("P", 1)):
        a1, a2 = features(A, oa, roll); b1, b2 = features(B, ob, roll)
        fin = np.isfinite(a1).all(1) & np.isfinite(a2).all(1); finb = np.isfinite(b1).all(1) & np.isfinite(b2).all(1)
        a1, a2 = np.where(fin[:, None], a1, 0), np.where(fin[:, None], a2, 0); b1, b2 = np.where(finb[:, None], b1, 0), np.where(finb[:, None], b2, 0)
        y = za - sh
        s1 = (a1 * y).sum(0) / (a1 ** 2).sum(0); r1 = y - a1 * s1
        Xa1, V1 = pats(a1); Xa2, V2 = pats(a2 - a1); X = np.c_[Xa1, Xa2]; Xb = np.c_[pats(b1, V1)[0], pats(b2 - b1, V2)[0]]
        W = np.linalg.solve(X.T @ X + 300 * np.eye(30) * (X ** 2).mean(), X.T @ y); r2 = y - X @ W
        qa, qb = q_of(a1), q_of(b1); a, b, m = nll_fit(y, qa); a3, b3, m3 = nll_fit(r2, qa)
        yb = zb - sh
        if not roll:
            res["M1"] = F.crps(yb - b1 * s1, r1.std(0)); res["M2"] = F.crps(yb - Xb @ W, r2.std(0)); res["S"] = F.crps(yb, np.exp(a + b * (qb - m))); sl = s1, b
        res["B" + tag] = F.crps(yb - Xb @ W, np.exp(a3 + b3 * (qb - m3)))
    res["served"] = F.crps(zb, np.ones_like(zb))
    print(f"\nlead idx {l} (day {l+1})  slope M1 u/v/T {sl[0].reshape(3,44).mean(1).round(3)}  spread exponent {sl[1].reshape(3,44).mean(1).round(3)}")
    for k in ("served", "M1", "M2", "S", "B", "BP"):
        line = f"{k:7s}"; 
        for v in "uvT":
            for bn, (lo, hi) in F.BANDS.items():
                h = np.flatnonzero((F.HEIGHTS >= lo) & (F.HEIGHTS <= hi)) + F.VAR[v].start
                n = np.zeros(len(ob)); d = np.zeros(len(ob))
                np.add.at(n, vi, (res[k][:, h] * sb[:, h]).mean(1)); np.add.at(d, vi, (res["dull"][:, h] * sb[:, h]).mean(1))
                q = F.boot(n[:, None], d[:, None]); line += f" {100*(q[0]-1):+5.2f}{'*' if q[1] > 1 or q[2] < 1 else ' '}"
        print(line, flush=True)
print("columns: u 0-1 1-5 5-12 12-18, v ..., T ...; % CRPS against dull, minus = better, * = 95 % interval off 0")
