"""AUD-105 retrain (0mg), step 3: the GX22k fine-tune table with ztrop_clim from the v2 (next_level) climatology.

Writes an overlay of the GX22k table (same base_npz, same cond / cond_names / ple_edges) in which ONLY the ztrop_clim column is
re-looked-up from a new tropopause table (nearest point, calendar month of row_time). Never overwrites (refuses an existing out).
Self-check (must hold or nothing is written): the v1 bundle table reproduces the source column exactly (so the lookup path is the
one that built it); every other column is bit-equal to the source; all rows <= 2021 come from the base (training reads <= 2021).

  python -W ignore data/kit/rebuild/aud105_tp2_table.py --table data/kit/rebuild/aud105/tropo_clim_v2_le2021.npz \
      --out data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tp2.npz
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from tempest.geo.tropo_clim import lookup  # noqa: E402

SRC = "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz"
V1 = "models/global/bundle_v3/tropo_clim.npz"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--table", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    z = np.load(a.src, allow_pickle=True)
    names = [str(x) for x in z["cond_names"]]
    cond = z["cond"]
    base = np.load(str(z["base_npz"]), allow_pickle=True)
    t = pd.to_datetime(base["row_time"])
    assert len(t) == len(cond), "overlay rows != base rows"
    j, la, lo = names.index("ztrop_clim"), cond[:, names.index("lat")], cond[:, names.index("lon")]
    mon = t.month.to_numpy()
    old = lookup(dict(np.load(V1)), la, lo, mon).astype(np.float32)
    d1 = float(np.nanmax(np.abs(old - cond[:, j])))
    print(f"v1 bundle reproduces the source ztrop_clim: max |diff| {d1}", flush=True)
    assert d1 == 0.0, "the source column was not built by the v1 bundle lookup: stop"
    new = lookup(dict(np.load(a.table)), la, lo, mon).astype(np.float32)
    out = cond.copy()
    out[:, j] = new
    keep = np.ones(len(names), bool); keep[j] = False
    assert np.array_equal(out[:, keep], cond[:, keep]), "other columns changed"
    mv = np.abs(new - cond[:, j]) > 250
    yr = t.year.to_numpy()
    print(f"rows {len(out)}; years {yr.min()}-{yr.max()} (training reads <= 2021 via --max-year); ztrop moved > 250 m: {mv.mean():.1%}, "
          f"median shift of movers {np.median((new - cond[:, j])[mv]) if mv.any() else 0:+.0f} m", flush=True)
    arrs = {k: z[k] for k in z.files if k != "cond"}
    np.savez(a.out, cond=out, **arrs)
    print(f"wrote {a.out}", flush=True)


if __name__ == "__main__":
    main()
