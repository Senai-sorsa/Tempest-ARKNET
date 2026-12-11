"""RA78g (T59f idea): take the balloon departures of one variable out of their per-station, per-calendar-month mean, so the fine-tune
targets keep the balloon's day-to-day structure (inversions) but not its mean offset from ERA5 (RA78f: +0.1..+0.5 K warm at 10-750 m,
steady across 1991-2021 and 00/12 UTC). Linear in the target columns of that variable, so it works on two built datasets of the same
rows instead of a rebuild:

    ERA (variable from ERA5) + BAL (same rows, variable with balloon departures) -> OUT = BAL with
    target[:, cols] -= mean over the (station, month) group of (BAL - ERA)[:, cols]

Groups with fewer than --min-n rows use the all-rows mean of their column instead. Only rows <= 2021 exist in these files, so the mean
uses no DEV year. Never overwrites.

    python scripts/global/debias_departure.py ERA.npz BAL.npz OUT.npz [--var T] [--min-n 30]
"""
import argparse
import os

import numpy as np


def group_debias(dep, key, min_n):
    """dep (n, k) departures, key (n,) int group ids -> dep minus its group mean (columns of groups smaller than min_n use the global mean)."""
    _, g = np.unique(key, return_inverse=True)
    n = np.bincount(g)
    s = np.zeros((len(n), dep.shape[1]))
    np.add.at(s, g, dep)
    mean = s / n[:, None]
    mean[n < min_n] = dep.mean(0)
    return dep - mean[g]


def _check():
    rng = np.random.default_rng(0)
    key = np.repeat([0, 1, 2], [50, 50, 5])
    dep = rng.normal(size=(105, 3)) + np.where(key == 0, 1.0, -2.0)[:, None]
    out = group_debias(dep, key, 30)
    for k in (0, 1):
        assert np.abs(out[key == k].mean(0)).max() < 1e-12
    assert np.allclose(out[key == 2], dep[key == 2] - dep.mean(0))
    assert np.allclose(out[key == 0] - out[key == 0].mean(0), dep[key == 0] - dep[key == 0].mean(0))   # anomalies kept


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("era"); ap.add_argument("bal"); ap.add_argument("out")
    ap.add_argument("--var", default="T")
    ap.add_argument("--min-n", type=int, default=30)
    ap.add_argument("--allow", default="RH", help="variables whose columns may also differ (RH: the dpd target follows the balloon T); they are kept as in BAL")
    a = ap.parse_args(argv)
    _check()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    e, b = np.load(a.era), np.load(a.bal)
    for k in ("row_point", "row_time", "year", "cond"):
        if not np.array_equal(e[k], b[k]):
            raise SystemExit(f"{k} differs: not the same rows; nothing written")
    names = [str(x) for x in b["target_names"]]
    cols = np.array([i for i, n in enumerate(names) if n.startswith(a.var + "_")])
    te, tb = e["target"], b["target"].copy()
    free = tuple(v + "_" for v in a.allow.split(",") if v)
    other = np.array([i for i in np.setdiff1d(np.arange(len(names)), cols) if not (free and names[i].startswith(free))])
    moved = np.flatnonzero(np.abs(tb[:, other] - te[:, other]).max(0) > 1e-6)
    if len(moved):
        raise SystemExit(f"columns outside {a.var} differ ({[names[other[i]] for i in moved][:4]}): the two files are not one variable apart")
    if int(b["year"].max()) > 2021:
        raise SystemExit("rows after 2021: the group mean would use DEV years")
    month = b["row_time"].astype("datetime64[M]").astype(int) % 12
    key = b["row_point"].astype(np.int64) * 12 + month
    dep = (tb[:, cols] - te[:, cols]).astype(np.float64)
    tb[:, cols] = (te[:, cols] + group_debias(dep, key, a.min_n)).astype(tb.dtype)
    prof0 = np.cumsum(dep, 1).mean(0); prof1 = np.cumsum(tb[:, cols] - te[:, cols], 1).mean(0)
    print(f"{len(tb):,} rows, {len(np.unique(key)):,} station-months; mean {a.var} departure profile before "
          + " ".join(f"{x:+.2f}" for x in prof0[:8]) + " | after " + " ".join(f"{x:+.2f}" for x in prof1[:8]), flush=True)
    out = {k: b[k] for k in b.files}
    out["target"] = tb
    out["correction"] = np.array(str(b["correction"]) + f"; {a.var} departures minus their per-station, per-month mean (RA78g, min_n {a.min_n})")
    with open(a.out, "wb") as fh:
        np.savez(fh, **out)
    print(f"wrote {a.out}", flush=True)


if __name__ == "__main__":
    main()
