"""s1.145 / ft-no-splice: write a wider-input overlay again with its own fill_top_idx, in which only u and v end at the sounding's own top.

Why: build_balloon_ft.blend() fades u and v to ERA5 above the highest balloon level, but fill_top_idx says 18 km for almost every row, so
fill_mask = true hides nothing. T and RH keep their tops: in the T1k files T above about 3 km is ERA5 at every height, not only above the top.
Never overwrites; the input file is not changed.

    python scripts/global/wind_top_overlay.py SRC_overlay.npz DST.npz [--pairs data/train/balloon_pairs.npz]
"""
import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
from balloon_top import H, tops  # noqa: E402
from tempest.generator.train import _load, _load_one  # noqa: E402
from tempest.profiles.to_heights import PROFILE  # noqa: E402

UV = [PROFILE.index("u"), PROFILE.index("v")]


def wind_fill(fill, top):
    """fill (n, 4) old tops, top (n, 3) from balloon_top.tops -> new (n, 4): u, v end at the lower of the two; T and RH as before."""
    out = np.array(fill)
    out[:, UV] = np.minimum(out[:, UV], top[:, :2])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--pairs", default=os.path.join(ROOT, "data", "train", "balloon_pairs.npz"))
    a = ap.parse_args(argv)
    if os.path.exists(a.dst):
        raise SystemExit(f"{a.dst} exists: never overwritten")
    src = _load_one(a.src)
    if "base_npz" not in src or "fill_top_idx" in src:
        raise SystemExit(f"{a.src} is not an overlay without its own fill_top_idx; nothing written")
    full = _load(a.src)
    p = _load_one(a.pairs)
    rp = np.asarray(full["row_point"])
    t = tops(p["era"], p["obs"], np.asarray(p["point"]), np.asarray(p["time"]), rp, np.asarray(full["row_time"]), np.zeros(len(rp)))
    fill = wind_fill(full["fill_top_idx"], t)
    for i, v in zip(UV, "uv"):
        q = H[np.quantile(fill[:, i], [.05, .25, .5], method="lower").astype(int)]
        print(f"{v}: top reaches 18 km in {(fill[:, i] == len(H) - 1).mean():.1%} of rows; 5/25/50 % quantile {q[0]:.0f}/{q[1]:.0f}/{q[2]:.0f} m", flush=True)
    with open(a.dst, "xb") as fh:
        np.savez(fh, fill_top_idx=fill, **{k: np.asarray(v) for k, v in src.items()})
    print("wrote " + a.dst, flush=True)


if __name__ == "__main__":
    main()
