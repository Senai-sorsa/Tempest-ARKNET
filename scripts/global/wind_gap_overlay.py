"""iss.54: write a fine-tune overlay again with its own target, in which u and v at 100-300 m get the bend of ERA5 where the balloon
reported no wind there (wind_gap_fill.py, fitted 2006-18, judged once 2020-21, 0x9c). Everything else is the same bit for bit.
Same result as build_balloon_ft.py --wind-gap-fill, without building the whole chain of files again. Never overwrites.

    python scripts/global/wind_gap_overlay.py SRC_overlay.npz DST.npz --gaps data/train/balloon_wind_gaps.npz [--pairs ...]
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
import wind_gap_fill as gf  # noqa: E402
from tempest.generator.train import _load, _load_one  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS, PROFILE  # noqa: E402

LV = [int(np.flatnonzero(np.asarray(HEIGHTS, float) == h)[0]) for h in gf.Q]   # filled levels (100, 150, 200, 300 m)


def step_change(d, L):
    """d (n, L) change of the profile -> change of its layout (value at 10 m, then steps upward)."""
    out = d.copy()
    out[:, 1:L] -= d[:, :L - 1]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--gaps", required=True)
    ap.add_argument("--pairs", default=os.path.join(ROOT, "data", "train", "balloon_pairs.npz"))
    a = ap.parse_args(argv)
    if os.path.exists(a.dst):
        raise SystemExit(f"{a.dst} exists: never overwritten")
    src, full, p = _load_one(a.src), _load(a.src), _load_one(a.pairs)
    if "base_npz" not in src:
        raise SystemExit(f"{a.src} is not an overlay; nothing written")
    P, T = np.asarray(p["point"]), np.asarray(p["time"]).astype("datetime64[h]")
    g = gf.load(a.gaps, P, T)
    key = pd.MultiIndex.from_arrays([P, T])
    rows = pd.MultiIndex.from_arrays([np.asarray(full["row_point"]), np.asarray(full["row_time"]).astype("datetime64[h]")])
    first = np.flatnonzero(~key.duplicated())
    j = key[first].get_indexer(rows)
    if (j < 0).any():
        raise SystemExit(f"{(j < 0).sum()} rows have no balloon pair; nothing written")
    j = first[j]
    twin = rows.isin(key[key.duplicated()])                  # two launches at one point and hour: which one is unknown, so never filled
    print(f"{int(twin.sum())} of {len(j):,} rows share point and hour with another launch: left as they are", flush=True)
    names, L = [str(x) for x in full["target_names"]], len(HEIGHTS)
    tgt = np.array(full["target"], np.float32)
    done = {}
    for v in ("u", "v"):
        i = PROFILE.index(v)
        c = names.index(f"{v}_sfc10")
        assert names[c + 1] == f"{v}_d50", names[c:c + 3]
        d, far, seen = np.zeros((len(j), L), np.float64), 0.0, 0
        for s in range(0, len(j), 20000):                    # pieces: the pairs file does not fit twice in memory
            k = np.sort(j[s:s + 20000]); back = np.searchsorted(k, j[s:s + 20000])
            era, obs = np.asarray(p["era"][k, i], np.float64)[back], np.asarray(p["obs"][k, i], np.float64)[back]
            jj, tw = j[s:s + 20000], twin[s:s + 20000]
            obs[np.abs(obs - era) > 30.0] = np.nan           # MAX_DEP of build_balloon_ft: such a value never entered the target
            now = np.cumsum(tgt[s:s + 20000, c:c + L].astype(np.float64), 1)[:, LV]
            ok = np.isfinite(obs[:, LV]) & ~tw[:, None]
            far, seen = max(far, float(np.abs(now - obs[:, LV])[ok].max())), seen + int(ok.sum())
            new, n = gf.fill(obs, era, g["lo"][jj], g["hi"][jj], np.where(tw[:, None], 255, g["gap"][jj]), HEIGHTS, g["heights"])
            d[s:s + 20000] = np.nan_to_num(new - obs)
            done[v] = done.get(v, 0) + n
        print(f"{v}: target against the stored balloon wind at {seen:,} values: largest difference {far:.4f} m/s; {done[v]:,} values changed, "
              f"rms change at 100/150/200/300 m {np.round(np.sqrt((d[:, LV] ** 2).mean(0)), 3).tolist()}", flush=True)
        if far > 0.02:
            raise SystemExit("the target does not hold the stored balloon wind: nothing written")
        tgt[:, c:c + L] += step_change(d, L).astype(np.float32)
    with open(a.dst, "xb") as fh:
        np.savez(fh, target=tgt, **{k: np.asarray(v) for k, v in src.items() if k != "target"})
    print("wrote " + a.dst, flush=True)


if __name__ == "__main__":
    main()
