"""V3 depart-turn-nofade: copy a siteT10 departure bank and add each donor's ERA5 300 m wind (turn_angle = atan2(v, u) in rad, turn_speed in m/s).
The donor's flight comes from the row list of v3_mr45_flow_screen.py flow; every row is checked again against the bank's u, v departure. The old bank is not changed.
usage: depart_bank_turn.py --bank B.npz --rows F.npz --out O.npz"""
import argparse
import os
import sys

import numpy as np

sys.path[:0] = ["."]
from tempest.generator.train import _load_one, file_sha256
from tempest.profiles.to_heights import HEIGHTS

K = int(np.flatnonzero(np.asarray(HEIGHTS) == 300)[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", default="data/train/depart_bank_le2018_siteT10.npz")
    ap.add_argument("--rows", default="data/kit/v3/mr45/depart_flow10_le2018_siteT10.npz")
    ap.add_argument("--pairs", default="data/train/balloon_pairs.npz")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; give a new name")
    sha = file_sha256(a.bank)
    with np.load(a.rows) as f:
        assert str(f["site_bank_sha256"]) == sha, "row list belongs to another bank"
        rows = f["pair_row"]
    with np.load(a.bank) as d:
        B = {k: d[k] for k in d.files}
    assert len(rows) == len(B["depart"])
    pr, wind, worst = _load_one(a.pairs), np.empty((len(rows), 2)), 0.0
    for r in np.array_split(np.arange(len(rows)), 20):
        era = pr["era"][rows[r]][:, :2]
        x = pr["obs"][rows[r]][:, :2] - era
        f = np.isfinite(x)
        worst = max(worst, float(np.abs(x[f] - B["depart"][r][:, :2][f]).max()))
        wind[r] = era[:, :, K]
    assert worst < 1e-4, f"departures differ by {worst}"
    assert np.isfinite(wind).all(), "a donor has no ERA5 wind at 300 m"
    np.savez(a.out, **B, turn_angle=np.arctan2(wind[:, 1], wind[:, 0]).astype(np.float32), turn_speed=np.hypot(*wind.T).astype(np.float32), source_bank_sha256=sha)
    print(f"{len(rows)} donors, largest departure difference {worst:.1e}, median 300 m speed {np.median(np.hypot(*wind.T)):.2f} m/s -> {a.out}")


if __name__ == "__main__":
    main()
