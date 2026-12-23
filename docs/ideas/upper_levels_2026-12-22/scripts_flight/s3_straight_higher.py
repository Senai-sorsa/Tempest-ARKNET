"""Same check higher up in the training pairs (up to 2021): share of rows whose u AND v lie on a straight line (within .16 m/s) over four grid steps (2 km above 1.5 km), by period and height, against what chance gives in 2018-21,
and how much of the 1 km wind change is missing in those rows (mean 1 km change inside the window, straight / other rows)."""
import numpy as np, pandas as pd
q = np.load("data/train/balloon_pairs.npz", allow_pickle=True); t = q["time"].astype("datetime64[Y]").astype(int) + 1970; o = q["obs"]; H = np.r_[10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, np.arange(2000, 18001, 500)].astype(float); assert len(H) == 44
P = [(1991, 2000), (2001, 2009), (2010, 2014), (2015, 2017), (2018, 2021)]; print("window         ", P, "| 1 km change, straight against other rows")
for a in (0, 5, 8, 10, 14, 18, 22, 26, 30, 34, 39):
    b = a + 4 if a else 5; z = H[a:b + 1]; f = (z - z[0]) / (z[-1] - z[0]); u, v = o[:, 0, a:b + 1].astype("f4"), o[:, 1, a:b + 1].astype("f4"); g = np.isfinite(u + v).all(1)
    s = np.maximum(*(abs(w - (w[:, :1] + (w[:, -1:] - w[:, :1]) * f)).max(1) for w in (u, v))) < .16; c = np.hypot(u[:, -1] - u[:, 0], v[:, -1] - v[:, 0]) / (z[-1] - z[0]) * 1e3
    print(f"{z[0]:6.0f}-{z[-1]:5.0f} m ", [round(float(s[g & (t >= l) & (t <= h)].mean()), 3) for l, h in P], f"| {c[g & s].mean():.2f} against {c[g & ~s].mean():.2f} m/s per km")
