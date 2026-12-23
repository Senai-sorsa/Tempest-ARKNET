"""Diagnostic (no rule, nothing adopted): at which stage do members lose the u-v-T tie? Pooled within-case member correlation between band means (v poleward), |lat| zones,
for files given as arguments, against balloon residuals (truth - member mean) of the same file. Also the largest correlation expected by chance is ~0.01 (100 members x > 200 cases). DEV 2022-23."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_verify_post_stack"))
from common import *
G3 = np.kron(np.eye(3), G); P = [("v0-1 T0-1", 4, 8), ("v1-5 T0-1", 5, 8), ("u5-12 T1-5", 2, 9), ("u0-1 v0-1", 0, 4), ("u5-12 v5-12", 2, 6), ("T1-5 T12-18", 9, 11), ("u1-5 u5-12", 1, 2)]
for f in sys.argv[1:]:
    c, Y, X = load("dev_cases.csv", "dev_truth.npz", f, 2023); s = np.sign(c.lat.to_numpy(float)); l = c.lat.abs().to_numpy(); X["v"] *= s[:, None, None]; Y["v"] *= s[:, None]
    e = np.concatenate([std(X[v]) for v in RE.V], -1) @ G3; r = np.concatenate([(Y[v] - X[v].mean(1)) / X[v].std(1, ddof=1) for v in RE.V], -1) @ G3; ok = np.isfinite(r).all(1); print(f)
    for a, b in ((0, 25), (25, 55), (55, 91)):
        k = (l >= a) & (l < b); M = np.corrcoef(e[k].reshape(-1, 12).T); T = np.corrcoef(r[k & ok].T); print("  |lat| %d-%d" % (a, b), "  ".join(f"{n}: members {M[i, j]:+.2f} balloons {T[i, j]:+.2f}" for n, i, j in P), flush=True)
