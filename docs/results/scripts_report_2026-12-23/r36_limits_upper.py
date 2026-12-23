"""SUPERSEDED by r40 (heights here are above ground, not sea level).
Round 6: do the 95 % and 99 % limits hold at 18-30 km? Default tool (api.monte_carlo, 100 members) against balloons of 2022-23
(look only), random stations and days, locked stations left out. Each case uses its own seed. Argument: part number."""
import sys, glob, os, time
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from tempest.geo import holdout
from tempest_arknet import api
part = int(sys.argv[1]); rng = np.random.default_rng(100 + part); files = sorted(glob.glob("data/igra_heights/*.npz")); t0 = time.time(); rows = []
while time.time() - t0 < 85:
    f = files[rng.integers(len(files))]
    if os.path.getsize(f) < 200000: continue
    z = dict(np.load(f)); la, lo, el = (float(np.ravel(z[k])[0]) for k in ("lat", "lon", "elev"))
    if bool(np.any(holdout.locked_mask(np.array([la]), np.array([lo])))) or not np.isfinite(el): continue
    t = z["time"].astype("datetime64[h]"); hh = np.asarray(z["heights"], float); k = [int(np.argmin(abs(hh - q))) for q in (20000, 22000, 24000, 26000, 28000, 30000)]
    yr = (t >= np.datetime64("2022-01-01")) & (t < np.datetime64("2024-01-01")); good = yr & np.all([(z[c][:, k] > -9000).all(1) for c in "uvT"], 0)
    if good.sum() < 30: continue
    for i in rng.choice(np.flatnonzero(good), 2, replace=False):
        try: m = api.monte_carlo(api.LaunchSite("s", la, lo, max(el, 0.0)), str(pd.Timestamp(t[i])), "UTC", n=100, seed=int(rng.integers(1 << 30)), top_m=31000, step_m=500)
        except Exception as e: print("skip", type(e).__name__, str(e)[:80]); continue
        A = m.mean.alt_m.to_numpy(float); q = lambda c: np.array([np.interp(hh[k], A, r) for r in m.values(c)])
        u, v, T = q("u"), q("v"), q("temp"); y = {c: z[c][i, k] / 10. for c in "uvT"}; yT = y["T"] + (273.15 if y["T"].max() < 100 else 0)
        s, ys = np.hypot(u, v), np.hypot(y["u"], y["v"])
        rows.append([os.path.basename(f)[:11], la, pd.Timestamp(t[i]).month, *[(a >= b).sum() for a, b in ((s.max(1), ys.max()), (T.max(1), yT.max()), (-T.min(1), -yT.min()), (abs(v).max(1), abs(y["v"]).max()))]])
pd.DataFrame(rows, columns="st lat mon wind warm cold v".split()).to_csv(sys.argv[2], index=False); print("cases", len(rows))
