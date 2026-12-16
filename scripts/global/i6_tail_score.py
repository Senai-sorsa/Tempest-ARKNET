"""I6 v2 tail scores for the H9a lag-pair runs saved with --save-diffs (MASTER_PLAN I6 gate: 12 h difference twCRPS).
twCRPS with weight 1{|z| > t} via the chaining function v(z) = z - clip(z, -t, t) (proper; Allen et al. 2023), t = q90 of
the observed |difference| per variable and band (pooled over pairs and heights). Also the 2-98 % interval miss rate on the
pairs whose |obs| > t (arm-vs-arm only: a calibrated ensemble misses up to ~0.4 there, since nearly all 4 % misses fall in that top decile).
    python scripts/global/i6_tail_score.py BASE_diffs.npz ARM_diffs.npz [ARM2_diffs.npz ...]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h9a_lag_pairs import BANDS, crps_ens

VARS = ["u", "v", "T"]


def chain(z, t):
    return z - np.clip(z, -t, t)


def scores(path):
    z = np.load(path)
    obs, D, H, rhos = z["obs"], z["D"], z["H"], z["rhos"]            # obs (P, 3, nh); D (R, P, m, 3, nh)
    out = {}
    for vi, v in enumerate(VARS):
        for lo, hi in BANDS:
            b = (H >= lo) & (H < hi)
            o = obs[:, vi, b]
            t = np.nanquantile(np.abs(o), 0.9)
            big = np.isfinite(o) & (np.abs(o) > t)
            for r, rho in enumerate(rhos):
                X = D[r][:, :, vi, b].transpose(1, 0, 2)               # (m, P, nb)
                tw = crps_ens(chain(X, t), chain(o, t))
                lo_q, hi_q = np.nanquantile(X, [0.02, 0.98], axis=0)
                miss = ((o < lo_q) | (o > hi_q))[big]
                out[(v, f"{lo // 1000}-{hi // 1000} km", float(rho))] = (float(np.nanmean(tw[np.isfinite(o)])), float(miss.mean()), int(big.sum()))
    return out


def main(paths):
    S = [scores(p) for p in paths]
    names = [os.path.basename(p).replace("_diffs.npz", "") for p in paths]
    keys = sorted({k[:2] for k in S[0]}, key=lambda k: (VARS.index(k[0]), k[1]))
    print("twCRPS (|diff| > q90) at each arm's best rho, % vs base at its best rho; miss = 2-98 % miss on big changes (compare arms only: conditioning on |obs| > q90 makes even a calibrated ensemble miss up to ~0.4)")
    for v, band in keys:
        best = []
        for s in S:
            rr = [k[2] for k in s if k[:2] == (v, band)]
            r = min(rr, key=lambda r: s[(v, band, r)][0])
            best.append((r, *s[(v, band, r)]))
        b0 = best[0][1]
        print(f"{v} {band:9s} " + " | ".join(f"{n}: rho {r:.2f} tw {tw:.4f} ({100 * (tw / b0 - 1):+.1f}%) miss {m:.3f}" for n, (r, tw, m, _) in zip(names, best)), flush=True)


if __name__ == "__main__":
    assert np.allclose(chain(np.array([-3.0, 0.5, 2.0]), 1.0), [-2.0, 0.0, 1.0])
    main(sys.argv[1:]) if len(sys.argv) > 1 else print("selftest ok")
