"""Does the balloons' own 10 -> 100 m wind gain change over the years at the 44 DEV stations? Mean gain and mean 10 m speed at equal station weight, per period (2022-23 look only)."""
import sys; sys.path[:0] = [".", "scripts/global"]; import numpy as np, pandas as pd, os
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
P = [(1990, 2000), (2001, 2009), (2010, 2014), (2015, 2018), (2019, 2021), (2022, 2023)]; O = []
for s in np.unique(st):
    p = f"data/igra_heights/{s}.npz"
    if not os.path.exists(p): continue
    with np.load(p, allow_pickle=True) as q:
        y = pd.DatetimeIndex(q["time"]).year.values; k = y <= 2023; y = y[k]; h = q["heights"]; j = [int(np.argmin(abs(h - v))) for v in (10, 100)]; a, b = (np.hypot(*(np.where(q[v][k][:, i] < -9000, np.nan, q[v][k][:, i] / 10.) for v in "uv")) for i in j)
    a = np.where((a > 25) & (a > 2.5 * b), np.nan, a); g = np.isfinite(a + b); O.append([(np.mean((b - a)[g & (y >= l) & (y <= u)]), np.mean(a[g & (y >= l) & (y <= u)])) if (g & (y >= l) & (y <= u)).sum() > 200 else (np.nan, np.nan) for l, u in P])
O = np.array(O); k = np.isfinite(O).all((1, 2)); print("stations with all periods", k.sum(), "of", len(O))
for i, q in enumerate(P): print(q, "gain %.2f  10 m speed %.2f" % tuple(O[k, i].mean(0)), "| all stations with data: gain %.2f speed %.2f n %d" % (*np.nanmean(O[:, i], 0), np.isfinite(O[:, i, 0]).sum()))
