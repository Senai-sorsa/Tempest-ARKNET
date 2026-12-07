"""D7 follow-up: Antarctic (lat <= -60) T median at 12-18 km MSL by season, DEV 2023, place-matched RO vs balloon truth vs station climatology vs models.

    python scripts/global/ro_antarctic_season.py ARM [ARM ...] > data/kit/rebuild/exp_RO_antarctic_season.log
If the station climatology (balloons 1991-2020) is as warm as the model, the gap is 2023 being cold, not a model error.
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB  # noqa: E402
from ro_polar_tail_check import Z, to_msl, rT, rlat, r, keep  # noqa: E402
from ro_polar_match import km, rt, rlon  # noqa: E402

c, y, _, cl = RB.load()
mods = {"station clim 1991-2020": cl["T"], **{k: RB.load_model(k, c)["T"] for k in sys.argv[1:]}}
ct = pd.to_datetime(c.time_utc).to_numpy()
mon = pd.to_datetime(c.time_utc).dt.month.to_numpy()
lev = [i for i, z in enumerate(Z) if z in (12000, 14000, 16000, 18000)]
for name, months in (("Dec-May (no vortex)", (12, 1, 2, 3, 4, 5)), ("Jun-Nov (vortex)", (6, 7, 8, 9, 10, 11))):
    idx = np.flatnonzero((c.lat.to_numpy() <= -60) & (c.year.to_numpy() == 2023) & np.isin(mon, months))
    pairs, used = [], []
    for i in idx:
        near = (km(c.lat.iloc[i], c.lon.iloc[i], rlat, rlon) <= 500.0) & (np.abs((rt - ct[i]) / np.timedelta64(1, "D")) <= 5.0)
        if near.any():
            pairs.append(rT[near]); used.append(i)
    used = np.asarray(used)
    elev = c.elev.to_numpy()[used]
    print(f"\n### Antarctic 2023 {name}: {len(used)} of {len(idx)} cases matched, {sum(map(len, pairs))} RO profiles")
    print("T median (K) at MSL km:   ", "  ".join(f"{Z[i] / 1000:>6.0f}" for i in lev))
    row = lambda nm, a: print(f"{nm:>24}", "  ".join(f"{np.nanmedian(a[:, i]):6.1f}" for i in lev))
    row("RO matched", np.concatenate(pairs))
    row("balloon truth", to_msl(y["T"][used], elev))
    for k, mt in mods.items():
        row(k, to_msl(mt[used], elev).reshape(-1, len(Z)))
