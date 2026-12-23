"""Stage 1 scores from the sums of telemap.py: squared error on unseen year groups (6 groups of 2-year blocks <= 2018, and 2019-21)."""
import sys, numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.stats import t as tt
z = np.load(sys.argv[1]); XY, YY, XX = z["XY"], z["YY"], z["XX"]; LEV = z["LEV"]; nl = len(LEV); nf = 3 * nl; ns = int(z["ns"]); lat = z["lat"]; P = len(lat); ix = {k: z["ix_" + k] for k in ("A", "S", "I", "I0", "P5", "P2", "P0")}
F = np.load(sys.argv[2])["F"].astype(float); F = np.clip((F - F.mean(0)) / (F.std(0) + 1e-9), -5, 5); F = F[:, F.std(0) > 1e-3]; rng = np.random.default_rng(0)
Phi = np.column_stack([np.ones(P), F / np.sqrt(F.shape[1]) * 1.5, np.tanh(F @ rng.normal(size=(F.shape[1], 160)) * 1.5 / np.sqrt(F.shape[1]) + rng.uniform(-1, 1, 160))])
HAT = [Phi @ np.linalg.solve(Phi.T @ Phi + r * np.eye(Phi.shape[1]), Phi.T) for r in (1., 10., 100.)]
ARMS = {"base": [], "I map": ["I"], "I0 map": ["I0"], "P5 map": ["P5"], "I+P5 map": ["I", "P5"], "P2 map": ["P2"], "P0 map": ["P0"]}; LAM = [300., 1000., 3000., 10000., 30000., 100000.]
def solve(tr, bl, lam):
    j = np.concatenate([ix["A"], ix["S"]] + [ix[b] for b in bl]); na, ns_ = len(ix["A"]), len(ix["S"]); pen = np.r_[np.full(na, 1.), np.full(ns_, 3000.), np.full(len(j) - na - ns_, lam)]
    h = np.zeros((len(j), XY.shape[2]), np.float32)
    for t in tr: h += XY[t][j]
    return j, cho_solve(cho_factor((XX[tr].sum(0)[np.ix_(j, j)] + np.diag(pen)).astype(np.float32)), h, overwrite_b=True)
def sse(f, j, b): return YY[f] - 2 * np.einsum("ij,ij->j", b, XY[f][j], dtype=float) + np.einsum("ij,ij->j", b, XX[f][np.ix_(j, j)] @ b, dtype=float)
E = {}
for f in range(7):
    tr = [t for t in range(7) if t != f]
    for a, bl in ARMS.items():
        for lam in (LAM if bl else [0.]):
            j, b = solve(tr, bl, lam); E.setdefault((a, lam), np.zeros((7, nf, P)))[f] = sse(f, j, b).reshape(nf, P)
            if a == "I map":
                m = len(ix["A"]) + len(ix["S"]); sl = b[m:].reshape(-1, P)
                for r, hat in enumerate(HAT): b2 = b.copy(); b2[m:] = (sl @ hat.T).reshape(b[m:].shape); E.setdefault(("I net form", lam, r), np.zeros((7, nf, P)))[f] = sse(f, j, b2).reshape(nf, P)
    print("fold", f, flush=True)
ref = E[("base", 0.)].sum(0); L = {"850-500": [0, 1, 2], "400-200": [3, 4, 5], "100": [6]}
def pick(arm):             # penalty chosen per field on the other groups, all points together
    ks = [k for k in E if k[0] == arm]; Q = np.stack([E[k] / ref for k in ks]); s = Q.sum(3); out = np.zeros((7, nf, P))
    for f in range(7):
        b = np.argmin(s.sum(1) - s[:, f], 0)
        for q in range(nf): out[f, q] = Q[b[q], f, q]
    return out
R = {a: pick(a) for a in dict.fromkeys(k[0] for k in E)}
def show(a, b, m, title):
    print(f"\n{title}: {a} vs {b}, squared error % [interval over the 7 year groups]")
    for vi, v in enumerate("uvT"):
        s = []
        for n, l in L.items():
            q = [vi * nl + i for i in l]; A, B = R[a][:, q][:, :, m].sum((1, 2)), R[b][:, q][:, :, m].sum((1, 2)); g = 100 * (A / B - 1); h = tt.ppf(.975, 6) * g.std(ddof=1) / 7 ** .5; s.append(f"{n} {100*(A.sum()/B.sum()-1):+.2f} [{g.mean()-h:+.2f},{g.mean()+h:+.2f}]")
        print("  " + v + " " + " | ".join(s), flush=True)
al = np.arange(P) >= ns; bs = ~al; zone = {"NH>20": al & (lat > 20), "tropics": al & (abs(lat) <= 20), "SH<-20": al & (lat < -20)}; print("points", al.sum(), "stations", bs.sum(), {k: int(v.sum()) for k, v in zone.items()})
for t, m in (("random points", al), ("bench stations", bs)):
    for a, b in (("I net form", "base"), ("I map", "base"), ("I map", "I net form"), ("I0 map", "base"), ("P5 map", "base"), ("P5 map", "I map"), ("I+P5 map", "I map"), ("P2 map", "base"), ("P0 map", "base")): show(a, b, m, t)
for t, m in zone.items(): show("I map", "I net form", m, t); show("I+P5 map", "I map", m, t)
