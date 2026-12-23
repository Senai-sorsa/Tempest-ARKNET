"""GX26b: is the GX26 warm balloon-minus-ERA5 T departure at 0-5 km (+0.3..+0.55 K) the station-vs-grid height
offset (dz = IGRA station elev - ERA5 grid orography)? Pairs <= 2021 only.
Rule (before run): FRAME if the per-station mean departure at 1-5 km regresses on dz with slope within
[-8, -4] K/km and the intercept (dz = 0) is within +-0.2 K; then the remaining bias is not a data error.
Else: report the dz=0 intercept as an unexplained instrument/reanalysis bias."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.profiles.to_heights import HEIGHTS, PROFILE
from tempest.geo import global_store as gs
from tempest.geo.statics import statics
from build_balloon_ft import st_elev
z = np.load("data/train/balloon_pairs.npz")
yr = z["time"].astype("datetime64[Y]").astype(int) + 1970
keep = yr <= 2021
pts = gs.points(); up = np.unique(z["point"][keep])
dz = st_elev(pts, up)[up] - statics(pts["lat"][up], pts["lon"][up])["oro_m"]
j = PROFILE.index("T"); k = (HEIGHTS > 1000) & (HEIGHTS <= 5000); k0 = HEIGHTS <= 1000
pt = z["point"][keep]; dep = (z["obs"][keep][:, j] - z["era"][keep][:, j])
dep = np.where(np.abs(dep) < 15, dep, np.nan)
m15 = np.array([np.nanmean(dep[pt == p][:, k]) for p in up]); m01 = np.array([np.nanmean(dep[pt == p][:, k0]) for p in up])
ok = np.isfinite(m15) & np.isfinite(dz)
b = np.polyfit(dz[ok] / 1000, m15[ok], 1)
print(f"stations {ok.sum()}; dz median {np.median(dz[ok]):+.0f} m, mean {dz[ok].mean():+.0f} m, IQR {np.percentile(dz[ok],[25,75]).round(0)}")
print(f"1-5 km dep = {b[1]:+.3f} K + {b[0]:+.2f} K/km * dz   (station-mean dep median {np.median(m15[ok]):+.3f})")
sm = ok & (np.abs(dz) < 50)
print(f"stations with abs(dz) < 50 m: {sm.sum()}, mean dep 1-5 km {m15[sm].mean():+.3f}, 0-1 km {np.nanmean(m01[sm]):+.3f}")
lat = pts["lat"][up]
for nm, s in (("S<-30", lat < -30), ("trop", abs(lat) <= 30), ("N30-60", (lat > 30) & (lat <= 60)), ("N>60", lat > 60)):
    s = s & sm; print(f"  {nm}: n {s.sum()} mean 1-5 km dep {m15[s].mean():+.3f}")
frame = -8 <= b[0] <= -4 and abs(b[1]) <= 0.2
print("GX26b", "FRAME (dz explains it)" if frame else "NOT FRAME: residual bias at dz=0 is", f"{b[1]:+.3f} K")
