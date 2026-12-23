"""How many layers above 1 km are steeper than the dry limit in the recipe's members, by threshold, height and night/day, against DEV balloons (look only)? Is it the threshold or a real excess?"""
import sys, os; sys.path[:0] = [".", "scripts/global", os.path.dirname(os.path.abspath(__file__))]
import numpy as np, pandas as pd; from w1_pressure_spread import load, H
X, Y, c = load("dev"); g = lambda T: 1e3 * np.diff(T, axis=-1) / np.diff(H); a, b = g(X), g(Y); lo = H[:-1]
for l, h in ((0, 200), (200, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 12000), (12000, 18000)):
    k = (lo >= l) & (lo < h); print(f"{l:5d}-{h:5d} m per 1000 layers steeper than 9.0/9.5/9.8/9.9/10.0/10.2/10.5/11/12: members", " ".join(f"{1e3 * (a[..., k] < -t).mean():.1f}" for t in (9, 9.5, 9.8, 9.9, 10, 10.2, 10.5, 11, 12)), "| balloons", " ".join(f"{1e3 * (b[..., k] < -t).mean():.1f}" for t in (9, 9.5, 9.8, 9.9, 10, 10.2, 10.5, 11, 12)))
k = lo >= 1000; n = (a[..., k] < -9.8); print("share of members with at least one such layer", n.any(-1).mean().round(3), "balloons", (b[..., k] < -9.8).any(-1).mean().round(3)); al = c.lat.abs().to_numpy(); e = c.elev.to_numpy()
for nm, m in (("0-23", al < 23.5), ("23-50", (al >= 23.5) & (al < 50)), ("50-90", al >= 50), ("elev>800", e > 800), ("elev<800", e <= 800)): print(nm, "per 1000 members", round(1e3 * n[m].mean(), 1), "balloons", round(1e3 * (b[m][:, k] < -9.8).mean(), 1))
