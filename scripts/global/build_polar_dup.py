"""PR2 (REBUILD_LOCAL_EXPERIMENTS 2026-12-06): oversample polar balloon rows. Writes a full uncompressed dataset (overlays
resolved via tempest.generator.train._load) with every |lat| >= LATMIN row repeated K times in all per-row arrays.
With balance_groups (Koppen groups) this raises the polar share of each batch (K=4: about 21% -> 30%).
Duplicates of validation-block rows stay in validation (blocks are by row_time), so val totals are not comparable to the source.

    python scripts/global/build_polar_dup.py SRC DST K [LATMIN=60]    # never overwrites
"""
import os
import sys

import numpy as np

ROOT = os.getcwd(); sys.path.insert(0, ROOT)


def dup_index(lat, k, latmin):
    """-> row index: every row once, then rows with |lat| >= latmin k-1 more times."""
    pol = np.flatnonzero(np.abs(lat) >= latmin)
    return np.concatenate([np.arange(len(lat))] + [pol] * (k - 1))


def main(src, dst, k, latmin="60"):
    from tempest.generator.train import _load
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    k, latmin = int(k), float(latmin)
    assert k >= 2
    d = _load(src)
    n = len(d["year"])
    lat = np.asarray(d["cond"][:, list(d["cond_names"]).index("lat")])
    idx = dup_index(lat, k, latmin)
    out = {}
    for key, v in d.items():
        v = np.asarray(v) if not hasattr(v, "shape") else v
        out[key] = np.asarray(v[idx]) if v.ndim and v.shape[0] == n and key not in ("cond_names", "target_names") else np.asarray(v)
    assert out["cond"].shape[0] == len(idx) and out["target"].shape[0] == len(idx)
    np.savez(dst, **out)
    print(f"wrote {dst}: {n:,} -> {len(idx):,} rows ({(np.abs(lat) >= latmin).sum():,} polar rows x{k})")


if __name__ == "__main__":
    i = dup_index(np.array([0.0, 70.0, -65.0, 10.0]), 3, 60)
    assert list(i) == [0, 1, 2, 3, 1, 2, 1, 2]
    if len(sys.argv) > 3:
        main(*sys.argv[1:])
    else:
        print("selftest ok")
