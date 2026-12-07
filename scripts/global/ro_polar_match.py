"""D7 test use, place-matched: each polar (|lat| >= 60) DEV 2023 balloon case vs the Metop RO profiles within R km and +-D days.

    python scripts/global/ro_polar_match.py ARM [ARM ...] > data/kit/rebuild/exp_RO_polar_match.log
Pools pairs per hemisphere: q10 / q50 of balloon truth, of the matched RO, and of each model's members over the same cases
(only cases with >= 1 RO match). RO sample days are the 1st / 11th / 21st, so D = 5 catches about one day per case. 2022 RO is not read.
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB  # noqa: E402
from ro_polar_tail_check import Z, H, to_msl, rT, rlat, r, keep  # noqa: E402  (shares the 2023 RO rows and the AGL -> MSL move)

R_KM, D_DAYS = 500.0, 5.0
rlon = r["lon"][keep]
rt = pd.to_datetime(dict(year=r["year"][keep], month=r["month"][keep], day=r["day"][keep])) + pd.to_timedelta(r["hour"][keep], unit="h")
rt = rt.to_numpy()
c, y, _, _ = RB.load()
mods = {k: RB.load_model(k, c)["T"] for k in sys.argv[1:]}


def km(la1, lo1, la2, lo2):
    p1, p2 = np.radians(la1), np.radians(la2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


assert abs(km(90, 0, 80, 0) - 1111.95) < 0.1

lev = [i for i, z in enumerate(Z) if z in (9000, 12000, 14000, 16000, 18000)]
ct = pd.to_datetime(c.time_utc).to_numpy()
for hemi, s in (("north", c.lat.to_numpy() >= 60), ("south", c.lat.to_numpy() <= -60)):
    idx = np.flatnonzero(s & (c.year.to_numpy() == 2023))
    pairs, used = [], []
    for i in idx:
        near = (km(c.lat.iloc[i], c.lon.iloc[i], rlat, rlon) <= R_KM) & (np.abs((rt - ct[i]) / np.timedelta64(1, "D")) <= D_DAYS)
        if near.any():
            pairs.append(rT[near]); used.append(i)
    if not used:
        continue
    used = np.asarray(used)
    ro = np.concatenate(pairs)
    elev = c.elev.to_numpy()[used]
    print(f"\n### polar {hemi} 2023, place-matched ({R_KM:.0f} km, +-{D_DAYS:.0f} d): {len(used)} of {len(idx)} cases matched, {len(ro)} RO profiles")
    print("T q10 / q50 (K) at MSL km:", "  ".join(f"{Z[i] / 1000:>12.0f}" for i in lev))
    row = lambda nm, a: print(f"{nm:>22}", "  ".join(f"{np.nanquantile(a[:, i], .1):6.1f}/{np.nanquantile(a[:, i], .5):5.1f}" for i in lev))
    row("RO matched", ro)
    row("balloon truth", to_msl(y["T"][used], elev))
    for k, mt in mods.items():
        row(k, to_msl(mt[used], elev).reshape(-1, len(Z)))
