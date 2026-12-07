"""T34: copy a rebuild training npz and append one input column, vx50 = the polar-cap (60-90 deg) 50 hPa T anomaly (K) of the row's
hemisphere for the row's month, vs its 1991-2020 calendar-month mean (scripts/global/vortex_index.py). Same-month value, like the QBO/ONI
inputs. Never overwrites.

    python scripts/global/add_vortex_feature.py data/train/rebuild_g4v3_1M.npz data/train/rebuild_g4v3_1M_vx.npz
"""
import os
import sys

import numpy as np
import pandas as pd

from tempest.ingest.vortex import DAILY, TABLES, parse  # noqa: E402


def main(src, dst, lag="0"):  # lag months: 0 -> column vx50 (T34), 1 -> vx50_l1 (T34b); or a column name (T37: ux50_l1, am_l1)
    col = lag if not lag.isdigit() else ("vx50" if lag == "0" else f"vx50_l{lag}")
    base, lag = parse(col)
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    z = np.load(src, allow_pickle=False)
    names = [str(x) for x in z["cond_names"]]
    assert col not in names, f"{col} already in {src}"
    cond = z["cond"]
    lat = cond[:, names.index("lat")]
    t = pd.to_datetime(z["row_time"])
    tab = TABLES[base]()
    # per (hemisphere, month) lookup instead of per row: 1M rows
    when = pd.DatetimeIndex(t).strftime("%Y-%m-%d") if base in DAILY else (pd.DatetimeIndex(t).to_period("M") - lag).strftime("%Y-%m")
    key = np.where(lat >= 0, "N", "S").astype(object) + when.to_numpy(object)
    uk, inv = np.unique(key, return_inverse=True)
    vals = np.array([tab.get((k[0], k[1:]), np.nan) for k in uk], np.float32)[inv]
    if base in DAILY:  # T38: the first 15 days of 1991 have no full window: 0 = climatology
        vals[np.isnan(vals) & (t < pd.Timestamp("1991-01-16"))] = 0.0
    if lag:  # the index starts 1991-01, so a lag has no value for the first `lag` months: use 0 = climatology there
        vals[np.isnan(vals) & (t < pd.Timestamp("1991-01-01") + pd.DateOffset(months=lag))] = 0.0
    assert np.isfinite(vals).all(), f"{(~np.isfinite(vals)).sum()} rows with no vortex value"
    out = {k: z[k] for k in z.files}
    out["cond"] = np.concatenate([cond, vals[:, None]], 1)
    out["cond_names"] = np.array(names + [col])
    np.savez(dst, **out)
    print(f"wrote {dst}: {len(vals)} rows, {col} mean {vals.mean():+.2f} sd {vals.std():.2f}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
