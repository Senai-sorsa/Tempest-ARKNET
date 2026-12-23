"""Afternoon (00 UTC) mixed-layer depth from balloons, July, years <= 2021, desert south-west: first height where potential temperature is 1 K (and 2 K) above the 100 m value."""
import sys, csv, pathlib; sys.path[:0] = ["."]
import numpy as np
from tempest.geo.holdout import locked_mask
for i, nm, la, lo in (("USM00072364", "Santa Teresa", 31.87, -106.7), ("USM00072365", "Albuquerque", 35.04, -106.62), ("USM00072274", "Tucson", 32.23, -110.96), ("USM00072357", "Norman", 35.18, -97.44)):
    f = pathlib.Path(f"data/igra_heights/{i}.npz")
    if np.any(locked_mask(np.array([la]), np.array([lo]))) or not f.exists(): print(nm, "locked or no file: skipped"); continue
    z = dict(np.load(f, allow_pickle=True))
    if nm == "Santa Teresa" or "-v" in sys.argv: print({k: (v.shape, str(v.dtype)) for k, v in z.items()})
    H = z["heights"].astype(float); j0 = int(abs(H - 100).argmin()); tk = next(k for k in ("time", "t", "times") if k in z); t = z[tk].astype("datetime64[h]"); T = z["T"].astype(float); T[T < -9000] = np.nan; T /= 10
    if np.nanmedian(T[:, 0]) < 100: T += 273.15
    y = t.astype("datetime64[Y]").astype(int) + 1970; mo = t.astype("datetime64[M]").astype(int) % 12; hr = t.astype(int) % 24
    s = (y >= 2010) & (y <= 2021) & (mo == 6) & ((hr == 0) | (hr == 23)); th = T[s] + 9.8e-3 * H   # dry static energy / cp
    r = []
    for q in th:
        if not np.isfinite(q[j0]): continue
        k = [next((H[j] for j in range(j0 + 1, len(H)) if np.isfinite(q[j]) and q[j] > q[j0] + d), np.nan) for d in (1., 2.)]; r.append(k)
    r = np.array(r); print(f"{nm}: {len(r)} soundings, median depth {np.nanmedian(r[:, 0]):.0f} m (1 K) / {np.nanmedian(r[:, 1]):.0f} m (2 K); share deeper than 1500 m {np.nanmean(r[:, 0] > 1500):.2f} / {np.nanmean(r[:, 1] > 1500):.2f}")
