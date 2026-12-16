"""RA78f: point an existing overlay dataset (base_npz + wider cond) at a different base built from the same soundings, e.g.
the same balloon fine-tune rows with an extra balloon departure variable in the target. The new base must hold exactly the
same rows in the same order (row_point, row_time, year) and the same cond as the old base; the overlay's cond is kept.
Never overwrites.

    python scripts/global/rebase_overlay.py OVERLAY.npz NEW_BASE.npz DST.npz
"""
import os
import sys

import numpy as np


def main(argv=None):
    src, new_base, dst = argv or sys.argv[1:4]
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    ov = np.load(src, allow_pickle=False)
    if "base_npz" not in ov.files:
        raise SystemExit(f"{src} is not an overlay (no base_npz)")
    old = np.load(str(ov["base_npz"]), mmap_mode="r")
    new = np.load(new_base, mmap_mode="r")
    for k in ("row_point", "row_time", "year"):
        if old[k].shape != new[k].shape or not np.array_equal(np.asarray(old[k]), np.asarray(new[k])):
            raise SystemExit(f"rows differ in {k}: new base is not the same sounding set; nothing written")
    n = len(old["year"])
    if len(ov["cond"]) != n:
        raise SystemExit(f"overlay has {len(ov['cond'])} rows, base {n}")
    if not np.array_equal(np.asarray(old["cond"]), np.asarray(new["cond"])):
        raise SystemExit("base cond differs; nothing written")
    t_old, t_new = np.asarray(old["target"]), np.asarray(new["target"])
    ch = np.abs(t_new - t_old).max(0)
    names = [str(x) for x in new["target_names"]]
    moved = [names[i] for i in np.flatnonzero(ch > 1e-6)]
    print(f"{n:,} rows match; target columns changed: {len(moved)} ({', '.join(moved[:6])}{' ...' if len(moved) > 6 else ''})", flush=True)
    with open(dst, "wb") as fh:
        extra = {k: ov[k] for k in ov.files if k not in ("base_npz", "cond", "cond_names")}   # 0oi fix: keep the overlay's metadata (e.g. GX19 ple_edges), dropped before
        np.savez(fh, base_npz=np.array(os.path.abspath(new_base)), cond=ov["cond"], cond_names=ov["cond_names"], **extra)
    print(f"wrote {dst}", flush=True)


if __name__ == "__main__":
    main()
