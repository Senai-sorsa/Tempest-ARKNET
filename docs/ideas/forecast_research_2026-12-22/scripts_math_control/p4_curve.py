"""P4. The ten leads as a term structure (yield curve): do a few shared factors carry z = (forecast + shift - truth) / sd over the leads?
Object: z(lead 1..10) at one valid time, place, level (every 4th level, u, v, T). These leads are TEN DIFFERENT RUNS that aim at one time, not one run through time.
Fit 2021: leading eigenvectors of the 10 x 10 correlation; 2022: share of variance they carry; same for level + slope + curve (1, t, t^2: a fixed Nelson-Siegel-like basis).
Second check, 'forward rates carry news': regress z at lead L on z at leads L+1..L+3 - what an older run's error would tell. It is NOT usable live (the error is known only at the valid time), so it only sizes the shared part.
RULE (before the run): three factors must carry >= 90 % in 2022 to call the curve low-dimensional. No skill claim follows from a pass, since the mean of older runs is already known to add almost nothing. One variant."""
import numpy as np
from fclib import load
ks = np.arange(0, 44, 4); V = {"u": ks, "v": 44 + ks, "T": 88 + ks}; M = {}
for y in (2021, 2022):
    for m in range(1, 13):
        d = load(y, [m]); 
        for v, k in V.items():
            z = ((d["err"][..., k] + d["mu"][..., k]) / d["sd"][..., k]).transpose(0, 2, 3, 1).reshape(-1, 10); z = z[np.isfinite(z).all(1)].astype(float); A = M.setdefault((y, v), np.zeros((10, 10))); A += z.T @ z
P = np.linalg.qr(np.vander(np.arange(10.), 3, increasing=True))[0]
for v in V:
    a, b = M[2021, v], M[2022, v]; s = 1 / np.sqrt(np.diag(a)); a, b = a * s[:, None] * s, b * s[:, None] * s; w, U = np.linalg.eigh(a); U = U[:, ::-1]
    print(v, "share 2022 of 1..5 factors", [round(float(np.trace(U[:, :n].T @ b @ U[:, :n]) / np.trace(b)), 3) for n in range(1, 6)], "| level, slope, curve", round(float(np.trace(P.T @ b @ P) / np.trace(b)), 3))
    r = b / np.sqrt(np.diag(b))[:, None] / np.sqrt(np.diag(b)); print("   corr with next lead", np.diag(r, 1).round(2), "three leads on", np.diag(r, 3).round(2)); print("   r2 of z(L) on z(L+1..L+3), fit 2021:", end=" ")
    for L in range(7): q = [L + 1, L + 2, L + 3]; c = np.linalg.solve(a[np.ix_(q, q)], a[q, L]); print(round(float(1 - (b[L, L] - 2 * c @ b[q, L] + c @ b[np.ix_(q, q)] @ c) / b[L, L]), 2), end=" ")
    print()
