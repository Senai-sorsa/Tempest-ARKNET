"""AUD-E1: copy a rebuild training npz with the vf50 input column (5-day mean ending 2 days back) replaced by vf50g5 (ending
5 days back, the ERA5T operational availability; audit S1-004). Same position, renamed, so rebuild_bench looks up the gap-5 table
for a model trained on it. Never overwrites.

    python scripts/global/aud_e1_swap_vf50.py data/train/rebuild_g4v3_1M_vfad.npz data/train/rebuild_g4v3_1M_vfad_g5.npz
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tempest.ingest.vortex import TABLES  # noqa: E402


def swapped(lat, t, table):
    """(n,) latitude, (n,) datetime64 -> (n,) float32 values of a day-keyed vortex table (0 = climatology before 1991-01-16)."""
    t = pd.DatetimeIndex(t)
    key = np.where(np.asarray(lat) >= 0, "N", "S").astype(object) + t.strftime("%Y-%m-%d").to_numpy(object)
    uk, inv = np.unique(key, return_inverse=True)
    vals = np.array([table.get((k[0], k[1:]), np.nan) for k in uk], np.float32)[inv]
    vals[np.isnan(vals) & (t < pd.Timestamp("1991-01-16"))] = 0.0   # as add_vortex_feature (T38): no full window yet
    return vals


def main(src, dst, old="vf50", new="vf50g5"):
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    z = np.load(src, allow_pickle=False)
    assert pd.DatetimeIndex(pd.to_datetime(z["row_time"])).max() < pd.Timestamp("2026-01-01"), "training rows must be <= 2025"   # audit AUD-113
    names = [str(x) for x in z["cond_names"]]
    assert old in names and new not in names, (old, new, names)
    cond = z["cond"].copy()
    j = names.index(old)
    vals = swapped(cond[:, names.index("lat")], z["row_time"], TABLES[new]())
    assert np.isfinite(vals).all(), f"{(~np.isfinite(vals)).sum()} rows with no {new} value"
    print(f"{old} -> {new}: corr {np.corrcoef(cond[:, j], vals)[0, 1]:.3f}, mean {vals.mean():+.3f} sd {vals.std():.3f}")
    cond[:, j] = vals
    out = {k: z[k] for k in z.files if k not in ("cond", "cond_names")}
    np.savez(dst, cond=cond, cond_names=np.array([new if n == old else n for n in names]), **out)
    print(f"wrote {dst}: {len(vals)} rows")


if __name__ == "__main__":
    _t = np.array(["1991-01-01T00", "2010-02-15T12"], "datetime64[h]")
    _v = swapped([10.0, -10.0], _t, {("S", "2010-02-15"): 1.5})
    assert _v[0] == 0.0 and _v[1] == np.float32(1.5)
    main(*sys.argv[1:3])
