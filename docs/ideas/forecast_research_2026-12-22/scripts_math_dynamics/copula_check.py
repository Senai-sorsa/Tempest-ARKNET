"""Why do members from the served copula have too much shear? Roughness = mean 1 - corr between neighbouring heights (x 1000), per variable x height band:
served table C against the residuals of the served net, pooled as the table is (own bin), per lead, and per zone. Two months of 2021 and 2022, a check of the inputs, no fit."""
import numpy as np, fclib as F
C = np.load("models/global/modeF_v2_full/tables.npz")["C"].astype(float); H = F.HEIGHTS
def rough(R):
    o = []
    for v in "uvT":
        s = F.VAR[v].start; d = 1 - np.array([R[s + i, s + i + 1] for i in range(43)]); o += [1000 * d[(H[:-1] >= lo) & (H[:-1] <= hi)].mean() for lo, hi in F.BANDS.values()]
    return " ".join(f"{x:6.1f}" for x in o)
print(" " * 24 + " ".join(f"{v}{b:>5s}" for v in "uvT" for b in F.BANDS))
for k, nm in enumerate(("d0", "d1-3", "d4-6", "d7-10")): print(f"table {nm:18s}", rough(C[k]))
for y, m in ((2021, 1), (2021, 7), (2022, 1), (2022, 7)):
    c = F.load(y, [m]); z = ((c["err"] + c["mu"]) / c["sd"])[..., :132]; zn = np.where(np.abs(c["lat"]) < 23.5, 0, np.where(c["lat"] > 0, 1, 2))
    f = lambda a: (lambda q: np.corrcoef(q[np.isfinite(q).all(1)].T))(a.reshape(-1, 132))
    print(f"{y}-{m:02d} finite {np.isfinite(z).all(-1).mean():.2f}, sd of z {np.nanstd(z[:, 0]):.2f} {np.nanstd(z[:, 4]):.2f} {np.nanstd(z[:, 8]):.2f}")
    for nm, sl in (("d1-3", slice(0, 3)), ("d4-6", slice(3, 6)), ("d7-10", slice(6, 10)), ("d9", slice(8, 9))):
        print(f"  pooled {nm:15s}", rough(f(z[:, sl])))
    for q, zz in enumerate(("tropics", "north", "south")): print(f"  d9 {zz:19s}", rough(f(z[:, 8][:, zn == q])))
