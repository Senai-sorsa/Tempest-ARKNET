"""AUD-112 scan (0mb): every data/train/rebuild_obsop_mix*.npz must hold only years <= 2021,
0 rows at or after holdout.CUTOFF and 0 locked-station rows; _ee overlays must match their base lat/lon.
PASS rule (set before, 2026-12-11): all of the above on every file. Read-only."""
import glob, os, sys, numpy as np
sys.path.insert(0, ".")
from tempest.geo import holdout
for p in sorted(glob.glob("data/train/rebuild_obsop_mix*.npz")):
    d = np.load(p, allow_pickle=True)
    n = [str(x) for x in d["cond_names"]]
    lat, lon = d["cond"][:, n.index("lat")], d["cond"][:, n.index("lon")]
    m = int(holdout.locked_mask(lat, lon).sum())
    if "base_npz" in d.files:
        b = np.load(str(d["base_npz"]), allow_pickle=True)
        same = len(b["cond"]) == len(d["cond"]) and np.array_equal(b["cond"][:, [n.index("lat"), n.index("lon")]], d["cond"][:, [n.index("lat"), n.index("lon")]])
        print(p, "overlay of", os.path.basename(str(d["base_npz"])), "rows", len(lat), "lat/lon match base:", same, "locked:", m); continue
    t, y = d["row_time"], d["year"]
    print(p, "rows", len(y), "years", int(y.min()), int(y.max()), ">2021:", int((y > 2021).sum()),
          "t>=CUTOFF:", int((t >= np.datetime64(holdout.CUTOFF)).sum()), "max t:", t.max(), "locked:", m)
