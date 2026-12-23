"""Bank of real balloon profiles (training points only, <= 2021) with complete u, v, T at all 44 heights, 10 m to 18 km. <out>.npz goes to scratch, not the repo."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
import numpy as np
from tempest.profiles.to_heights import PROFILE
from tempest.geo import global_store as gs
out = sys.argv[1]; assert not os.path.exists(out)
p = np.load("data/train/balloon_pairs.npz"); t = p["time"]; pt = p["point"]; yr = t.astype("datetime64[Y]").astype(int) + 1970
seen = np.unique(np.load("data/train/rebuild_balloon_ft_uvrhT1kdb_c8x.npz")["row_point"]); assert yr.max() <= 2021
o = p["obs"]; o = np.stack([o[:, PROFILE.index(v)] for v in ("u", "v", "T")], 1)
k = np.isin(pt, seen) & np.isfinite(o).all((1, 2)); pts = gs.points("data/raw/global_store") if os.path.exists("data/raw/global_store") else gs.points()
print("complete", k.sum(), "of", len(k), "years", yr[k].min(), yr[k].max(), "points", len(np.unique(pt[k])), "T range", o[k][:, 2].min(), o[k][:, 2].max())
h = t[k].astype("datetime64[h]"); lat, lon = np.asarray(pts["lat"])[pt[k]], np.asarray(pts["lon"])[pt[k]]
np.savez(out, obs=o[k].astype(np.float32), lat=lat, lon=lon, year=yr[k], doy=(h.astype("datetime64[D]") - h.astype("datetime64[Y]").astype("datetime64[D]")).astype(int) + 1, lst=((h.astype(int) % 24) + lon / 15.) % 24)
