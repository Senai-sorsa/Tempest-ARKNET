"""Item 1a, analysis of the saved ensemble means. Two-way random effects: base member k (shared by all seeds) and seed-by-member rest.
Units: excess squared error of a pooled mean as % of the squared error (CRPS change is about half of it). Bootstrap over stations. Usage: s1b_components.py IN.npz"""
import sys; sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_open_checks")
from oc import *
z = np.load(sys.argv[1]); y = z["y"]; g = np.unique(np.c_[z["lat"], z["lon"]].round(3), axis=0, return_inverse=True)[1].ravel(); nu = g.max() + 1
print("rows", len(y), "stations", nu, "years", z["yr"].min(), z["yr"].max()); BV = np.zeros((len(y), nu), np.float32)
R = np.random.default_rng(0).integers(0, nu, (1000, nu)); cnt = np.stack([np.bincount(r, minlength=nu) for r in R])
def rows(P):                                                       # per-row unbiased components (row, var, level)
    A, B = P[:, :, 0].astype(float), P[:, :, 1].astype(float); ns, nk = A.shape[:2]
    if ns == 1: a, b = A[0], B[0]; return ((a - a.mean(0)) * (b - b.mean(0))).sum(0) / (nk - 1), None
    vf = ((A - A.mean(0)) * (B - B.mean(0))).sum(0).mean(0) / (ns - 1); a, b = A.mean(0), B.mean(0)
    return ((a - a.mean(0)) * (b - b.mean(0))).sum(0) / (nk - 1) - vf / ns, vf
agg = lambda q, m: np.bincount(g, q[:, m].mean(1), nu)
f = lambda n, d: "%.2f [%.2f,%.2f]" % (100 * n.sum() / d.sum(), *np.percentile(100 * (cnt @ n) / (cnt @ d), [2.5, 97.5]))
for s in ("lr4nf", "k4", "k4b16", "base8", "base16"):
    P = z[s]; vb, vf = rows(P); e = (P.mean((0, 1, 2)) - y) ** 2
    print(f"\n{s} {P.shape[:2]} | base share of variance | 1 file: base part, seed part | gain, squared error: 3 seeds on 3 bases against 3 seeds on 1 base")
    for i, v in enumerate(V):
        for b, m in BAND.items():
            E_, B_ = agg(e[:, i], m), agg(vb[:, i], m)
            if vf is None: print(f"  {v} {b:6s} base part of 1 file {f(B_/4, E_)}"); continue
            F_ = agg(vf[:, i], m); print(f"  {v} {b:6s} share {f(B_/100*1, (B_+F_)/100)} | {f(B_/4, E_)}  {f(F_/4, E_)} | {f(B_/6, E_)}")
print("\n16k against 8k: squared distance of the pooled means (3 seeds x 4 members), noise-free, against what base and seed luck alone give")
P, Q = z["k4"], z["k4b16"]; d = (Q - P).astype(float)                # paired by seed and member (same initial weights and batch order)
A, B = d[:, :, 0], d[:, :, 1]; a, b = A.mean(0), B.mean(0); tot = a.mean(0) * b.mean(0); lk = ((a - a.mean(0)) * (b - b.mean(0))).sum(0) / 3 / 4   # luck of the pooled difference: member variance / 4
for i, v in enumerate(V):
    for b_, m in BAND.items(): print(f"  {v} {b_:6s} distance^2 {f(agg(tot[:, i], m), agg((P.mean((0,1,2))-y)[:, i]**2, m))} % of squared error; luck share {f(agg(lk[:, i], m)/1, agg(tot[:, i], m))} %")
