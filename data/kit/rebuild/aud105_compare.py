"""AUD-105: compare the v2 (next_level) tropopause climatology with v1 by latitude band and month (read-only)."""
import sys
import numpy as np

B = np.load("models/global/bundle_v3/tropo_clim.npz")
R = np.load("data/kit/rebuild/aud105/tropo_clim_v1_refit.npz")
V = np.load("data/kit/rebuild/aud105/tropo_clim_v2.npz")
same = np.array_equal(B["lat"], R["lat"]) and np.array_equal(B["lon"], R["lon"]) and np.allclose(B["ztrop"], R["ztrop"], atol=0.5, equal_nan=True)
print("v1 refit == bundle:", same, "max |diff|", float(np.nanmax(np.abs(B["ztrop"] - R["ztrop"]))))
lat = np.abs(R["lat"])
d = V["ztrop"] - R["ztrop"]
bands = [("tropics 0-15", 0, 15), ("subtropics 15-35", 15, 35), ("mid 35-60", 35, 60), ("polar 60-90", 60, 91)]
print("band             | share of points moved >250 m (Jan..Dec) | median shift of movers (m) | largest |shift| (m)")
for nm, lo, hi in bands:
    k = (lat >= lo) & (lat < hi)
    dd = d[k]
    mv = np.abs(dd) > 250
    med = [np.median(dd[:, m][mv[:, m]]) if mv[:, m].any() else 0 for m in range(12)]
    print(f"{nm:16s} | " + " ".join(f"{x:3.0%}" for x in mv.mean(0)) + " | " + " ".join(f"{x:+5.0f}" for x in med) + f" | {np.nanmax(np.abs(dd)):.0f}")
    print(f"{'':16s}   v1 median {np.nanmedian(R['ztrop'][k]):.0f} m -> v2 {np.nanmedian(V['ztrop'][k]):.0f} m; all-month share moved {mv.mean():.0%}")
print("all points: share moved", f"{(np.abs(d) > 250).mean():.1%}", "median shift of movers", f"{np.median(d[np.abs(d) > 250]):+.0f} m")
