"""GX-I17c: copy an overlay store (base_npz + cond + cond_names) and append the daily teleconnection columns
ixnao, ixpna, ixrmm1, ixrmm2 (tempest/ingest/vortex.py ix_table: 5-day mean ending 2 days back, standardised 1991-2020).
Row times come from the base store. Never overwrites.

    python scripts/global/add_index_features.py SRC_OVERLAY.npz DST.npz
"""
import os
import sys

import numpy as np
import pandas as pd

from tempest.ingest.vortex import TABLES

COLS = ("ixnao", "ixpna", "ixrmm1", "ixrmm2")


def columns(lat, t, cols=COLS):
    day = pd.DatetimeIndex(t).strftime("%Y-%m-%d").to_numpy(object)
    uk, inv = np.unique(day, return_inverse=True)   # global index: one value per day, both hemispheres
    out = []
    for c in cols:
        tab = TABLES[c]()
        v = np.array([tab.get(("N", k), np.nan) for k in uk], np.float32)[inv]
        v[np.isnan(v) & (t < pd.Timestamp("1991-01-16"))] = 0.0   # no full window yet: 0 = climatology (as T38)
        out.append(v)
    return np.stack(out, 1)


def main(src, dst):
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    z = np.load(src, allow_pickle=False)
    names = [str(x) for x in z["cond_names"]]
    assert not set(COLS) & set(names), f"index columns already in {src}"
    cond = z["cond"]
    base = str(z["base_npz"]) if "base_npz" in z.files else src
    t = pd.DatetimeIndex(pd.to_datetime(np.load(base, allow_pickle=False)["row_time"]))
    assert len(t) == len(cond), "base row count differs from overlay"
    assert t.max() < pd.Timestamp("2022-01-01"), "training rows must be <= 2021 (fit lock)"
    v = columns(cond[:, names.index("lat")], t)
    assert np.isfinite(v).all(), f"{(~np.isfinite(v)).sum()} values missing"
    out = {k: z[k] for k in z.files}
    out["cond"] = np.concatenate([cond, v], 1).astype(cond.dtype)
    out["cond_names"] = np.array(names + list(COLS))
    np.savez(dst, **out)
    print(f"wrote {dst}: {len(v)} rows; " + ", ".join(f"{c} mean {v[:, i].mean():+.2f} sd {v[:, i].std():.2f}" for i, c in enumerate(COLS)))


if __name__ == "__main__":
    main(*sys.argv[1:3])
