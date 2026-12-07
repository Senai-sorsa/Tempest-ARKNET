"""Zone split of rebuild_t46_score (DEV 2022-23): |lat| < 30 trop, 30-60 mid, >= 60 polar. Same report, vs t43.
    python scripts/global/rebuild_zone_score.py ARM [ARM ...] > data/kit/rebuild/exp_zone_X.log"""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB, rebuild_exp as RE
c, y, m, cl = RB.load()
dev = c.year.isin([2022, 2023]).to_numpy()
alat = np.abs(c.lat.to_numpy())
mods = {k: RB.load_model(k, c) for k in ["t43_am_daily"] + sys.argv[1:]}
for nm, z in [("trop", alat < 30), ("mid", (alat >= 30) & (alat < 60)), ("polar", alat >= 60)]:
    RE.report(f"{nm} (n = {int((dev & z).sum())}) vs t43 - DEV 2022-23", mods, y, dev & z, c.station.to_numpy(), base="t43_am_daily", tw=True)
