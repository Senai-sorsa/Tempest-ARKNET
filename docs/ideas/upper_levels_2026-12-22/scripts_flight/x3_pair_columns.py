"""Which wind column goes with which temperature column? x1: inside a case the pairing is close to random, balloons have strong shear where air is stable. Here whole wind columns are dealt anew to whole T columns of the same case by an optimal one-to-one assignment, so every single wind column and every single T column stays as it was. Then x2 (own steep-layer limit and Ri limit per member).
Cost of wind i with T k = mean over layers above 1 km of a soft step in Ri, 1 / (1 + (max(Ri,0) / .5)^2), + w x the lost u-T and v-T anomaly products of the original pairing (keeps the large-scale link the model already has).
Usage: <b5|dev> <bank> <work.npz or -> <kNf> <top> <q> <w>. b5 first; dev once, only if b5 passes.
Rule set before the first run: (1) shares Ri < .25 and < 1 in five bands: summed |log ratio| at least halved, no cell worse; (1b) steep-layer sum at least halved; (2) no score line worse by > .1 % with range above 0; (3) mean |link error| of u-T and v-T at one height (member rank link minus balloon link over the bands) not larger than before by > .02.
Runs: w 0 / .1 / .5 with top .5, q .9 on b5: w 0 passes all, .1 and .5 fail (3). w 0 judged once on dev: (1), (1b), (3) pass, (2) narrow FAIL, ln p 10-18 km +.13 % [+.06, +.20]. Gentler forms afterwards on b5 only: top .25, q .75 passes all (5.50 against 5.81 allowed, ln p +.03 %); pairing with s1.206 alone (top .05) removes 41 %, not half.
Only for single-place ensembles: a new pairing per case breaks a member's identity along a corridor or launch window."""
import sys, os
import numpy as np
from scipy.optimize import linear_sum_assignment
F_ = os.path.dirname(os.path.abspath(__file__)); W = float(sys.argv[7])
s0_ = open(os.path.join(F_, "x2_shear_aware_cap.py"), encoding="utf8").read()
o = "RX, TS = rich(X);"; assert s0_.count(o) == 1
new = '''RX0 = rich(X)[0]; X0 = X.copy(); hi_ = lo >= 1000; dz_ = np.diff(H)[hi_]
for i in range(len(X)):
    Q = X0[i].astype(float); S2_ = ((np.diff(Q[:, 0], axis=-1) ** 2 + np.diff(Q[:, 1], axis=-1) ** 2)[:, hi_] / dz_ ** 2).clip(1e-10); N2_ = (9.80665 / Q[:, 2, 1:] * (np.diff(Q[:, 2], axis=-1) / np.diff(H) + .0098))[:, hi_]
    C_ = (1 / (1 + (np.maximum(N2_[None], 0) / S2_[:, None] / .5) ** 2)).mean(-1)
    A_ = (Q - Q.mean(0)) / Q.std(0).clip(1e-6); P_ = np.stack([A_[:, v_, hz_].T @ A_[:, 2, hz_] / len(Q) for v_ in (0, 1) for hz_ in HB_]) if False else None
    t_ = sum((np.einsum("ml,nl->mnl", A_[:, v_], A_[:, 2]) * (A_[:, v_] * A_[:, 2]).mean(0)).mean(-1) for v_ in (0, 1))
    r_, k_ = linear_sum_assignment(C_ - WW * t_); inv_ = np.empty(len(Q), int); inv_[k_] = r_; X[i, :, :2] = X0[i, inv_, :2]
Z = X.copy(); RX, TS = rich(X);'''
new = new.replace("; P_ = np.stack([A_[:, v_, hz_].T @ A_[:, 2, hz_] / len(Q) for v_ in (0, 1) for hz_ in HB_]) if False else None", "").replace("WW", repr(W))
s0_ = s0_.replace(o, new.replace("\\", "\\\\")).replace("for Q in (RX, RZ, RY)", "for Q in (RX0, RZ, RY)")
sys.argv = sys.argv[:7]; exec(s0_)
mu, sd = X0.astype(float).mean(1), X0.astype(float).std(1).clip(1e-6); e = [np.zeros(0), np.zeros(0)]
for v, n in ((0, "u-T"), (1, "v-T")):
    yb = ((Y[:, v] - mu[:, v]) / sd[:, v]) * ((Y[:, 2] - mu[:, 2]) / sd[:, 2]); lk = [(((Q[:, :, v] - mu[:, None, v]) / sd[:, None, v]) * ((Q[:, :, 2] - mu[:, None, 2]) / sd[:, None, 2])).mean(1) for Q in (X0, Z)]
    for l, h in BL:
        m = (al >= l) & (al < h)
        for p, r in ((0, 1000), *bnd): k = (H >= p) & (H < r); q = [np.nanmean(a[m][:, k]) for a in (*lk, np.clip(yb, -6, 6))]; e = [np.append(e[0], abs(q[0] - q[2])), np.append(e[1], abs(q[1] - q[2]))]; print(f"  link {n} belt {l}-{h} {p}-{r} m: before {q[0]:+.2f} after {q[1]:+.2f} balloons {q[2]:+.2f}")
print(f"rule 3: mean |link error| {e[0].mean():.3f} -> {e[1].mean():.3f}")
