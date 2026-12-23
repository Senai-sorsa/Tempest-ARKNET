import numpy as np, os, fclib as F
for m in ("202101", "202207"):
    z = np.load(f"{os.environ['FC']}/cube_{m}.npz")
    for k in ("err", "mu", "sd", "obs"):
        a = z[k]; b = np.isnan(a); ax = tuple(range(a.ndim - 1)); p = b.mean(ax)
        print(m, k, a.dtype, a.shape, "share", round(float(b.mean()), 4), "by 4 levels u", np.round(p[:44:4], 2), "RH", np.round(p[132::4], 2))
    e = np.isnan(z["err"]).any(-1); print("  by place: places with any", int(e.any(0).sum()), "; by lead", np.round(np.isnan(z["err"]).reshape(len(z["valid"]), 10, -1).mean((0, 2)), 3))
