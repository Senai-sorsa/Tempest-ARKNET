"""WT2 (REBUILD_LOCAL_EXPERIMENTS 2026-12-05 18:5x): the balloon fine-tune over-spreads wind (SD > RMSE, speed +0.36 m/s fast in tropical
1-5 km), which costs the strong-wind tail score vs Earth-GRAM 2026. Post-hoc test without training: shrink each member's u/v deviation from
the ensemble mean by F inside height band LO-HI m and |lat| zone ZLO-ZHI deg (F = 1 leaves the file unchanged).

    python scripts/global/spread_shrink.py ARM OUT F LO HI ZLO ZHI [LO HI ZLO ZHI ...]   # writes data/kit/rebuild/OUT.npz, never overwrites
"""
import os
import sys

import numpy as np

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG  # noqa: E402
from rebuild_bench import OUT  # noqa: E402


def shrink(x, rows, cols, f):
    """-> copy of x (case, member, level) with member deviations about the ensemble mean scaled by f at rows x cols."""
    out = x.copy()
    blk = out[np.ix_(rows, np.arange(x.shape[1]), cols)]
    mu = np.nanmean(blk, 1, keepdims=True)
    out[np.ix_(rows, np.arange(x.shape[1]), cols)] = mu + f * (blk - mu)
    return out


def main(arm, out, f, *cells):
    import rebuild_bench as RB
    dst = os.path.join(OUT, out + ".npz")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    assert len(cells) % 4 == 0 and cells, "cells come in LO HI ZLO ZHI groups"
    a = dict(np.load(os.path.join(OUT, arm + ".npz")))
    import pandas as pd
    # WT4: b5_ / sel_ bench files take their case lats from that set's case file (DEV path unchanged)
    c = pd.read_csv(RB.case_files(arm[:arm.index("_")])[0]) if arm.split("_")[0] in ("b5", "sel") else RB.load()[0]
    lat = c.set_index("case").loc[list(a["case"]), "lat"].to_numpy() if "case" in c else None
    assert lat is not None and len(lat) == len(a["case"]), "cases must map to latitudes"
    h = np.asarray(EG.heights())
    for i in range(0, len(cells), 4):
        lo, hi, zlo, zhi = map(float, cells[i:i + 4])
        rows = np.flatnonzero((np.abs(lat) >= zlo) & (np.abs(lat) < zhi)); cols = np.flatnonzero((h >= lo) & (h <= hi))
        assert len(rows) and len(cols)
        for v in ("u", "v"):
            a[v] = shrink(a[v], rows, cols, float(f))
        print(f"  u, v x{f} at {lo:.0f}-{hi:.0f} m, |lat| {zlo:.0f}-{zhi:.0f}: {len(rows)} cases, {len(cols)} levels")
    np.savez_compressed(dst, **a)
    print(f"wrote {dst} from {arm}")


if __name__ == "__main__":
    x = np.arange(24.).reshape(2, 3, 4)
    s = shrink(x, np.array([0]), np.array([1, 2]), 0.5)
    assert np.allclose(s[1], x[1]) and np.allclose(s[0][:, 0], x[0][:, 0]) and np.allclose(s[0][:, 1], [3, 5, 7]) and x[0, 0, 1] == 1
    assert np.allclose(shrink(x, np.array([0, 1]), np.array([0, 1, 2, 3]), 1.0), x)
    if len(sys.argv) > 1:
        main(*sys.argv[1:])
    else:
        print("selftest ok")
