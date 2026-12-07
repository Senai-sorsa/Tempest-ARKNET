"""D7 test use: polar (|lat| >= 60) T cold tail at 8-18 km MSL, Metop RO vs DEV balloon truth vs model members, 2023 only.

    python scripts/global/ro_polar_tail_check.py ARM [ARM ...] > data/kit/rebuild/exp_RO_polar.log
Run from the repo root (reads data/kit/rebuild/ro_metop_T_8_18.npz from ro_parse_d7.py). Profiles are on heights above ground; each case
is moved to MSL with its station elevation before the comparison. RO is month-matched to the balloon cases (same hemisphere, same months)
but not place-matched, so RO-vs-balloon gaps mix truth error with sampling (RO covers the whole cap, balloons a few stations).
2022 RO rows are not read (Mode F's once-only test year).
"""
import os
import sys

import numpy as np

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS  # noqa: E402

r = np.load(os.path.join(ROOT, "data", "kit", "rebuild", "ro_metop_T_8_18.npz"))
Z = r["z"]
keep = r["year"] == 2023
rT, rlat, rmon = r["T"][keep], r["lat"][keep], r["month"][keep]
H = np.asarray(HEIGHTS, float)


def to_msl(prof, elev):
    """(n, [M,] 44) AGL -> (n, [M,] len(Z)) at the Z MSL levels; NaN where the AGL column does not reach."""
    out = np.full(prof.shape[:-1] + (len(Z),), np.nan)
    for i in range(len(prof)):
        zz = H + elev[i]
        p = prof[i].reshape(-1, len(H))
        out[i] = np.stack([np.interp(Z, zz, q, left=np.nan, right=np.nan) for q in p]).reshape(out[i].shape)
    return out


assert np.allclose(to_msl(np.tile(H, (1, 1)), np.array([100.0]))[0], Z - 100.0)

if __name__ == "__main__":
    c, y, _, _ = RB.load()
    mods = {k: RB.load_model(k, c)["T"] for k in sys.argv[1:]}
    lev = [i for i, z in enumerate(Z) if z in (9000, 12000, 14000, 16000, 18000)]
    for hemi, sel_c, sel_r in (("north", c.lat.to_numpy() >= 60, rlat >= 60), ("south", c.lat.to_numpy() <= -60, rlat <= -60)):
        sc = sel_c & (c.year.to_numpy() == 2023)
        if not sc.any():
            continue
        months = np.asarray([int(t[5:7]) for t in c.time_utc.to_numpy()[sc]])
        sr = sel_r & np.isin(rmon, np.unique(months))
        elev = c.elev.to_numpy()[sc]
        yt = to_msl(y["T"][sc], elev)
        print(f"\n### polar {hemi} 2023: {sc.sum()} balloon cases ({len(np.unique(c.station.to_numpy()[sc]))} stations, months {sorted(set(months))}), {sr.sum()} RO profiles in those months")
        print("T q10 / q50 (K) at MSL km:", "  ".join(f"{Z[i] / 1000:>12.0f}" for i in lev))
        row = lambda nm, a: print(f"{nm:>22}", "  ".join(f"{np.nanquantile(a[:, i], .1):6.1f}/{np.nanquantile(a[:, i], .5):5.1f}" for i in lev))
        row("RO (Metop, dry T)", rT[sr])
        row("balloon truth", yt)
        for k, mt in mods.items():
            row(k, to_msl(mt[sc], elev).reshape(-1, len(Z)) if mt.ndim == 3 else to_msl(mt[sc], elev))
