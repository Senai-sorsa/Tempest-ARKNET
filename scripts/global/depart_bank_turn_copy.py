"""V3 depart-turn-nofade, option B of D-35: give a departure bank the 300 m wind (turn_angle, turn_speed) of the same donors in a bank that already has it.
Donors are matched by the exact bytes of their u, v departure; every one must be found, with the same month and latitude. Neither input is changed.
usage: depart_bank_turn_copy.py --bank B.npz --turned T.npz --out O.npz"""
import argparse
import os
import sys

import numpy as np

sys.path[:0] = ["."]
from tempest.generator.train import file_sha256


def keys(x):
    return [r.tobytes() for r in np.ascontiguousarray(x[:, :2])]


def main():
    ap = argparse.ArgumentParser()
    for k in ("bank", "turned", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; give a new name")
    with np.load(a.bank) as d:
        A = {k: d[k] for k in d.files}
    with np.load(a.turned) as d:
        T = {k: d[k] for k in ("depart", "month", "lat", "turn_angle", "turn_speed")}
    at = {k: i for i, k in enumerate(keys(T["depart"]))}
    m = np.array([at.get(k, -1) for k in keys(A["depart"])])
    assert (m >= 0).all(), f"{(m < 0).sum()} donors are not in the turned bank"
    assert np.array_equal(A["month"], T["month"][m]) and np.array_equal(A["lat"], T["lat"][m]), "month or latitude differs"
    ang, spd = T["turn_angle"][m], T["turn_speed"][m]
    assert np.isfinite(ang).all() and np.isfinite(spd).all()
    A["source_bank_sha256"] = file_sha256(a.bank)
    np.savez(a.out, **A, turn_angle=ang, turn_speed=spd)
    print(f"{len(m)} donors, {len(T['depart']) - len(at)} doubled profiles in the turned bank, median 300 m speed {np.median(spd):.2f} m/s -> {a.out}")


if __name__ == "__main__":
    main()
