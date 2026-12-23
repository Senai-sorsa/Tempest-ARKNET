"""Killing test for a conditional anchor. The fine-tune target above 11 km is today an unconditional base draw + taper.
Arms: raw (random base member, data below), taper (shipped rule), kriged (Matheron: upper += G (obs_low - member_low),
G = pooled regression of the BASE's own member anomalies, no observations used), pick (nearest-weighted 1 of 32 members).
DEV 2022-23 as a diagnostic, nothing fitted to observations. CPU, saved i5e_base bench (75 MB)."""
import os, sys
import numpy as np
R = r"."; os.chdir(R)
sys.path[:0] = [R, R + "/scripts/global", R + "/data/kit/rebuild"]
import rebuild_bench as RB
from tempest.generator.train import HEIGHTS
c, y, *_ = RB.load()
dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
H = np.asarray(HEIGHTS, float); s = int(np.searchsorted(H, 11000.)); V = "uvT"
b = np.load("data/kit/rebuild/i5e_base.npz")
X = np.stack([b[v] for v in V], 2)[dev].astype("f4")            # case, member, var, height
Y = np.stack([np.asarray(y[v]) for v in V], 1)[dev].astype("f4")   # case, var, height
ok = np.isfinite(Y).all((1, 2)) & np.isfinite(X).all((1, 2, 3)); X, Y = X[ok], Y[ok]; n, M = X.shape[:2]
print("cases", n, "members", M, "seam", H[s])
mu, sd = X.mean(1), X.std(1)
if "pooled" in sys.argv: sd = np.broadcast_to(sd.mean(0), sd.shape)
A = (X - mu[:, None]) / sd[:, None]; O = (Y - mu) / sd
rng = np.random.default_rng(0); r = np.arange(n)
low = np.flatnonzero((H >= 1000) & (H < 11000))[::2]; low = np.unique(np.r_[low, s - 1])
F = lambda Z: Z[..., low].reshape(*Z.shape[:-2], -1)            # predictors: u, v, T at low levels
L, U = F(A).reshape(n * M, -1), A[..., s:].reshape(n * M, -1)
C = L.T @ L / len(L); G = np.linalg.solve(C + .05 * np.eye(len(C)), L.T @ U / len(L)).T   # ridge 0.05
j = rng.integers(M, size=n); P = A[r, j]
w = np.clip(1 - (H - H[s]) / 4500., 0, 1)
def build(up): Z = O.copy(); Z[..., s:] = up; return Z
arms = {"obs": O, "raw": build(P[..., s:])}
off = (O[..., s - 1:s] * sd[..., s - 1:s] - P[..., s - 1:s] * sd[..., s - 1:s])
arms["taper"] = build(P[..., s:] + w[s:] * off / sd[..., s:])
arms["kriged"] = build((P[..., s:].reshape(n, -1) + (F(O) - F(P)) @ G.T).reshape(n, 3, -1))
sub = A[:, :32]; d2 = np.stack([((F(sub[i]) - F(O[i])) @ np.linalg.inv(C + .05 * np.eye(len(C))) * (F(sub[i]) - F(O[i]))).sum(-1) for i in range(n)])
q = np.exp(-(d2 - d2.min(1, keepdims=True)) / 4); q /= q.sum(1, keepdims=True)
k = np.array([rng.choice(32, p=q[i] / q[i].sum()) for i in range(n)]); arms["pick32"] = build(sub[r, k][..., s:])
B = lambda Z, a, t: Z[..., (H >= a) & (H < t)].mean(-1)
cor = lambda a, b_: np.corrcoef(a, b_)[0, 1]
print("base member corr 5-11/12-18:", *["%s %+.2f" % (V[i], cor(B(A, 5e3, 11e3)[:, :, i].ravel(), B(A, 12e3, 18001)[:, :, i].ravel())) for i in range(3)])
print("arm     | corr 5-11/12-18 u v T | corr 1-5/12-18 u v T | sd 12-18 u v T (z units) | bias z | RMSE of target to obs 12-18 u v T | step sd at seam/obs u v T")
for a, Z in arms.items():
    hi, mi, lo = B(Z, 12e3, 18001), B(Z, 5e3, 11e3), B(Z, 1e3, 5e3); P_ = Z * sd + mu
    st = [np.std(P_[:, i, s] - P_[:, i, s - 1]) / np.std(Y[:, i, s] - Y[:, i, s - 1]) for i in range(3)]
    e = [np.sqrt(np.mean((P_[:, i, H >= 12e3] - Y[:, i, H >= 12e3]) ** 2)) for i in range(3)]
    f = lambda x: " ".join("%+.2f" % t for t in x)
    print("%-7s |" % a, f(cor(mi[:, i], hi[:, i]) for i in range(3)), "|", f(cor(lo[:, i], hi[:, i]) for i in range(3)), "|", f(Z[..., H >= 12e3].std((0, 2))), "|", f(Z[..., H >= 12e3].mean((0, 2))), "|", f(e), "|", f(st))
