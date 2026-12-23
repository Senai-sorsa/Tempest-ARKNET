"""Impossible surface winds in the balloon library (rows up to 2021 plus the DEV years 2022-23 counted apart; locked stations left out): 10 m wind above 25 m/s AND more than 2.5 times the stronger of the 100-300 m winds."""
import sys, glob, os; sys.path.insert(0, "."); import numpy as np
from tempest.geo.holdout import locked_mask
n = b = nd = bd = 0; bad = {}; big = {}
for f in sorted(glob.glob("data/igra_heights/*.npz")):
    with np.load(f, allow_pickle=True) as z:
        if not len(z["lat"]): continue
        la, lo = float(np.ravel(z["lat"])[0]), float(np.ravel(z["lon"])[0])
        if bool(np.ravel(locked_mask(np.array([la]), np.array([lo])))[0]): continue
        yr = np.asarray(z["time"]).astype("datetime64[Y]").astype(int) + 1970 if "time" in z.files else np.asarray(z["year"]); k = yr <= 2023; yr = yr[k]; u, v = (np.where(z[q][k][:, :6] < -9000, np.nan, z[q][k][:, :6] / 10.) for q in "uv")
    s = np.hypot(u, v); up = np.nanmax(np.where(np.isfinite(s[:, 2:]), s[:, 2:], -1), 1) if len(s) else np.array([]); g = np.isfinite(s[:, 0]) & (up >= 0) if len(s) else np.array([], bool)
    w = g & (s[:, 0] > 25) & (s[:, 0] > 2.5 * up); e = yr <= 2021; n += (g & e).sum(); b += (w & e).sum(); nd += (g & ~e).sum(); bd += (w & ~e).sum()
    if (w & e).sum(): bad[os.path.basename(f)[:-4]] = (int((w & e).sum()), round(float(s[w & e, 0].max()), 1))
print(f"up to 2021: {b} of {n} ({1e6 * b / n:.0f} per million); 2022-23: {bd} of {nd} ({1e6 * bd / max(nd, 1):.0f} per million)")
print("stations with most:", sorted(bad.items(), key=lambda q: -q[1][0])[:15], "stations hit", len(bad))
