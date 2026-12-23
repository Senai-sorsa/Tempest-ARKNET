"""x9: the re-pairing of x3 (s1.207) wipes out the weak near-ground links between wind and T, and balloons have far stronger ones than the members (10 m speed / T gain to 300 m at 23-50 deg: balloons -.41, members -.06). Here the pairing cost gets a near-ground term:
minus the sum over the five pairs of x9 of weight x rank of wind i x rank of T column k (unit variance). One weight per pair and belt, moved in 30 small steps until the members' within-case link equals the balloons'. Weights for a station come only from OTHER stations (two halves by station), so every case is out of sample.
Whole columns only: no single wind or T column changes. Usage as x3 (b5 only).
First run (logs *_step_too_big): step 50 times larger, weights swung from side to side and never settled; only the step was changed.
Rule set before the run: x3's rules 1, 1b, 2, 3 as printed below, and x9's rule (mean near-ground |link error| not larger than before by > .02, no single one by > .05); as a repair of the new fault: mean near-ground |link error| at least halved."""
import sys, os
import pandas as pd
F_ = os.path.dirname(os.path.abspath(__file__)); assert sys.argv[1] == "b5", "2022-23 belongs to the judge"; print("form", sys.argv[1:])
sx = open(os.path.join(F_, "x3_pair_columns.py"), encoding="utf8").read()
a_, b_ = "for i in range(len(X)):\n    Q = X0[i]", "linear_sum_assignment(C_ - WW * t_)"; assert sx.count(a_) == 1 and sx.count(b_) == 1
pre = '''ixg = lambda h: int(np.argmin(abs(H - h)))
def gfeats(Q):
    u, v, T = (Q[..., j, :].astype(float) for j in range(3)); s = np.hypot(u[..., 0], v[..., 0]); d = lambda a, b: np.hypot(u[..., ixg(b)] - u[..., ixg(a)], v[..., ixg(b)] - v[..., ixg(a)]); g = lambda a, b: T[..., ixg(b)] - T[..., ixg(a)]
    return np.stack([s, d(10, 300), d(300, 1000), s, s], -1), np.stack([g(10, 300), g(10, 300), g(300, 1000), g(1000, 3000), T[..., 0]], -1)
def grk(x, ref): return np.sqrt(12) * ((x[:, :, None] > ref[:, None]).mean(2) + .5 * (x[:, :, None] == ref[:, None]).mean(2) - .5)
gw, gt = gfeats(X0); yw, yt = gfeats(Y); RW, RT = grk(gw, gw), grk(gt, gt); TG = (grk(yw[:, None], gw) * grk(yt[:, None], gt))[:, 0]
def cost0(i):
    Q = X0[i].astype(float); S2 = ((np.diff(Q[:, 0], axis=-1) ** 2 + np.diff(Q[:, 1], axis=-1) ** 2)[:, hi_] / dz_ ** 2).clip(1e-10); N2 = (9.80665 / Q[:, 2, 1:] * (np.diff(Q[:, 2], axis=-1) / np.diff(H) + .0098))[:, hi_]
    return (1 / (1 + (np.maximum(N2[None], 0) / S2[:, None] / .5) ** 2)).mean(-1)
C0 = np.stack([cost0(i) for i in range(len(X))]); half = pd.factorize(GSTA)[0] % 2; bel = np.digitize(al, [23.5, 50]); GWT = np.zeros((2, 3, 5))
def glink(i, w): r, k = linear_sum_assignment(C0[i] - np.einsum("p,mp,np->mn", w, RW[i], RT[i])); return (RW[i][r] * RT[i][k]).mean(0)
for h_ in (0, 1):
    for b in range(3):
        I_ = np.flatnonzero((half != h_) & (bel == b)); tg = np.nanmean(TG[I_], 0)
        for it in range(30): LK = np.mean([glink(i, GWT[h_, b]) for i in I_], 0); GWT[h_, b] += .0012 / (1 + it / 8) * (tg - LK)
        print("weights half", h_, "belt", b, "cases", len(I_), np.round(GWT[h_, b], 5), "left", np.round(tg - LK, 2))
'''
sx = sx.replace(a_, pre.replace("\\", "\\\\") + a_).replace(b_, 'linear_sum_assignment(C_ - np.einsum("p,mp,np->mn", GWT[half[i], bel[i]], RW[i], RT[i]))')
KG = pd.read_csv("data/kit/rebuild/b5_cases.csv"); print(list(KG.columns))
GSTA = None
sx = sx.replace("exec(s0_)", "s0_ = s0_.replace('RX0 = rich(X)[0];', 'GSTA = c[[k for k in c.columns if k in (\"station\", \"id\", \"sid\", \"stn\")][0]].to_numpy(); RX0 = rich(X)[0];'); exec(s0_)")
exec(sx)
# x9's table, members before and after
gz, gzt = gfeats(Z); L0 = (RW * RT).mean(1); L1 = (grk(gz, gw) * grk(gzt, gt)).mean(1); nm = ["10 m speed / T gain to 300 m", "wind change / T gain 10-300 m", "wind change / T gain 300-1000 m", "10 m speed / T gain 1-3 km", "10 m speed / 10 m T"]; e0, e1 = [], []
for p in range(5):
    for b in range(3): m = bel == b; q = [np.nanmean(a[m, p]) for a in (L0, L1, TG)]; e0.append(abs(q[0] - q[2])); e1.append(abs(q[1] - q[2])); print(f"  ground link {nm[p]:32s} belt {b}: before {q[0]:+.2f} after {q[1]:+.2f} balloons {q[2]:+.2f}")
e0, e1 = np.array(e0), np.array(e1); print(f"near-ground |link error| {e0.mean():.3f} -> {e1.mean():.3f}, largest single rise {(e1 - e0).max():+.3f}; x9 rule", "PASS" if e1.mean() - e0.mean() <= .02 and (e1 - e0).max() <= .05 else "FAIL", "; halved", "PASS" if e1.mean() <= e0.mean() / 2 else "FAIL")
