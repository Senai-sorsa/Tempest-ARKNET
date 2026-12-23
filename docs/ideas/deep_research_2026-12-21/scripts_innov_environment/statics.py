"""Place inputs like the net's, at the test points: terrain / coast statics plus 24 scores of the local climatology (mean, seasonal and hourly terms of
u, v, T at 7 levels, years <= 2018) and 8 scores of the anomaly SD. No lat, no lon."""
import os, sys; sys.path[:0] = [os.getcwd()]
import numpy as np
from tempest.geo.statics import statics
z = np.load(sys.argv[1]); la, lo = z["lat"], z["lon"]; P = len(la); XX, XY, YY = z["XX"][:6].sum(0), z["XY"][:6].sum(0), z["YY"][:6].sum(0); j = z["ix_A"]
b = np.linalg.solve(XX[np.ix_(j, j)] + np.eye(len(j)), XY[j]); v = (YY - (b * XY[j]).sum(0)) / XX[0, 0]; B = b.reshape(len(j), -1, P).reshape(-1, P).T; V = np.log(np.maximum(v, 1e-3)).reshape(-1, P).T
nl = 21; sc = np.tile(np.repeat([V[:, k:k + 7].mean() for k in (0, 7, 14)], 7), len(j)); B = B / np.exp(sc / 2)
pc = lambda q, n: (lambda u: u[0][:, :n] * u[1][:n])(np.linalg.svd(q - q.mean(0), full_matrices=False))
s = statics(la, lo); k = [n for n in s if np.asarray(s[n]).shape == (P,) and np.issubdtype(np.asarray(s[n]).dtype, np.number) and n not in ("lat", "lon")]; print("statics used:", k)
F = np.column_stack([np.nan_to_num(np.asarray(s[n], float)) for n in k] + [pc(B, 24), pc(V, 8)]); print(F.shape); np.savez(sys.argv[2], F=F)
