import numpy as np, os, fclib as F
z = np.load(f"{os.environ['FC']}/cube_202207.npz"); b = np.isnan(z["mu"]).all(-1); e = np.isnan(z["err"]).any(-1); o = z["oro"]
print("net output wholly missing exactly where any forecast/truth level is missing:", float((b == e).mean()), "; missing output but complete column:", int((b & ~e).sum()))
print("missing at top levels only: lowest missing height", F.HEIGHTS[np.isnan(z["err"]).any((0, 1))[...] .reshape(4, 44).any(0)].min())
a = b.mean(0); print("places always / sometimes / never", (a == 1).sum(), ((a > 0) & (a < 1)).sum(), (a == 0).sum())
for lo, hi in ((-500, 200), (200, 500), (500, 1000), (1000, 1500), (1500, 6000)): k = (o >= lo) & (o < hi); print(lo, hi, "m: places", int(k.sum()), "share missing", round(float(a[k].mean()), 2) if k.any() else None)
