"""Does averaging over two ERA5 bases lower the ensemble-mean error more than averaging two fine-tune seeds of one base?
DEV 2022-23 diagnostic on saved benches. Prints % change of mean-square error of the ensemble mean vs seed 100 alone."""
import os, sys
import numpy as np
R = r"."; os.chdir(R); sys.path[:0] = [R, R + "/scripts/global", R + "/data/kit/rebuild"]
import rebuild_bench as RB
from tempest.generator.train import HEIGHTS
c, y, *_ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); H = np.asarray(HEIGHTS, float)
case = None; Mn = {}
for n in ["gxs_lr4nf4k_s100", "gxs_lr4nf4k_s200", "gxs_lr4nf4k_s300", "gxs_lr4nf4kr8_s100", "gxs_lr4nf4kb16_s100", "gxs_lr4nf4kb16_s200"]:
    p = f"data/kit/rebuild/{n}.npz"
    if not os.path.exists(p): print("absent", n); continue
    z = np.load(p); assert case is None or (z["case"] == case).all(); case = z["case"]
    Mn[n[10:]] = {v: z[v][dev].astype("f4").mean(1) for v in "uvT"}
def mse(names):
    o = []
    for v in "uvT":
        e = (np.mean([Mn[k][v] for k in names], 0) - np.asarray(y[v])[dev]) ** 2
        o += [np.nanmean(e[:, (H >= a) & (H < b)]) for a, b in ((0, 1e3), (1e3, 5e3), (5e3, 12e3), (12e3, 18001))]
    return np.array(o)
K = list(Mn); print(K); r = mse([K[0]])
print("cols u v T x 0-1 1-5 5-12 12-18 km")
for g in [[k] for k in K[1:]] + [[a, b] for i, a in enumerate(K) for b in K[i + 1:]] + [K[:3], K]:
    print("%-34s" % "+".join(g), " ".join("%+5.2f" % t for t in 100 * (mse(g) / r - 1)))
def dis(a, b): return " ".join("%.2f" % np.sqrt(np.mean((Mn[a][v][:, H >= 12e3] - Mn[b][v][:, H >= 12e3]) ** 2)) for v in "uvT")
for i, a in enumerate(K):
    for b in K[i + 1:]: print("rms mean difference 12-18 km", a, b, dis(a, b))
