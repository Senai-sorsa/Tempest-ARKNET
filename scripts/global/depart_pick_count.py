"""dr.25, idea depart-pick-own-stability: number of low-Ri layers (Ri < .25 or N2 <= 0, layer mid-height 1-12 km) each donor balloon of a departure bank had itself.
Written beside the bank in the bank's row order, so the bank file and its checksum stay as they are. Read by train.py `depart_pick_count`.
usage: depart_pick_count.py --bank B.npz --rows R.npz --out O.npz      (R: `pair_row`, `lat`, `month` in bank order, from v3_mr45_flow_screen.py flow)"""
import argparse
import os
import sys

import numpy as np

sys.path[:0] = [".", "scripts/global"]
from tempest.generator.train import _load_one, file_sha256
from tempest.profiles.to_heights import HEIGHTS
from v3_layerstab_read import layers


def main():
    p = argparse.ArgumentParser()
    for k in ("bank", "rows", "out"):
        p.add_argument("--" + k, required=True)
    a = p.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; give a new name")
    H = np.asarray(HEIGHTS, float); mid = .5 * (H[1:] + H[:-1]); w = (mid >= 1000) & (mid < 12000)
    pr, r = _load_one("data/train/balloon_pairs.npz"), np.load(a.rows)
    with np.load(a.bank) as b:
        if not (np.array_equal(b["lat"], r["lat"]) and np.array_equal(b["month"], r["month"])):
            raise SystemExit("the row file is not in the order of this bank")
    year = np.asarray(pr["time"])[r["pair_row"]].astype("datetime64[Y]").astype(int) + 1970
    n = np.concatenate([np.nansum(layers(*(pr["obs"][q][:, i].astype(float) for i in range(3)), H)[0][:, w], 1) for q in np.array_split(r["pair_row"], 20)])
    np.savez(a.out, nlow=n.astype(np.int16), heights=H, lat=r["lat"], month=r["month"], bank_sha256=file_sha256(a.bank), year_max=int(year.max()))
    print(f"{len(n):,} donors through {year.max()}, mean {n.mean():.3f} low-Ri layers, none in {(n == 0).mean():.3f}")


if __name__ == "__main__":
    main()
