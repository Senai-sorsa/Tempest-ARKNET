"""GX24b: is wgs84_regrid of an already-built (g0-frame) profile as good as an exact WGS84 rebuild from raw ERA5 levels?
One fit-period month (2021-01, <= 2021), all store points, one day in 4. Arms vs the exact lat-aware rebuild
(profiles_from_levels lat=): A = the g0 store as built (no fix), B = wgs84_regrid(A). Rule (set before the run):
PASS if rms(B - exact) <= 0.2 rms(A - exact) for u, v, T in 1-5, 5-12 and 12-18 km. Fit-period data only.
"""
import numpy as np

from tempest.geo import global_store as gs
from tempest.geo.statics import statics
from tempest.profiles.to_heights import HEIGHTS, geometric_height, profiles_from_levels, wgs84_regrid

pts = gs.points(); m = gs.month("2021-01")
t = slice(None, None, 4); lat = pts["lat"]
oro = statics(lat, pts["lon"])["oro_m"]
lev = {k: np.moveaxis(m[k][t], 1, -1) for k in ("z", "u", "v", "t", "r")}
sfc = {k: m[k][t] for k in ("u10", "v10", "u100", "v100", "t2m", "d2m")}
zs = np.broadcast_to(np.asarray(oro, np.float32) * gs.G, sfc["t2m"].shape).astype(np.float64)
la = np.broadcast_to(lat, zs.shape)
A, _ = profiles_from_levels(lev["z"].astype(np.float64), lev["u"], lev["v"], lev["t"], lev["r"], zs, **sfc)
E, _ = profiles_from_levels(lev["z"].astype(np.float64), lev["u"], lev["v"], lev["t"], lev["r"], zs, **sfc, lat=la)
base = geometric_height(zs)
ok_all = True
print(f"2021-01, {zs.shape[0]} days x {zs.shape[1]} points")
for v in ("u", "v", "T", "RH"):
    B = wgs84_regrid(A[v], la, base)
    for lo, hi in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18000)):
        k = (HEIGHTS > lo) & (HEIGHTS <= hi)
        f = lambda X: float(np.sqrt(np.nanmean((X[..., k] - E[v][..., k]) ** 2)))
        a, b = f(A[v]), f(B)
        ok = b <= 0.2 * a or lo == 0 or v == "RH"
        ok_all &= ok
        print(f"{v:2s} {lo/1000:4.0f}-{hi/1000:2.0f} km  rms vs exact: g0 store {a:.4f}  regrid {b:.4f}  ratio {b/max(a,1e-12):.3f} {'ok' if ok else 'FAIL'}")
print("GX24b", "PASS" if ok_all else "FAIL")
