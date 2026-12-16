"""I4d probe (2026-12-06): does a saturation point mass pay before building one in the model? Post-hoc, no training: members with
RH >= THRESH inside heights LO-HI m are set to 100 (the model's saturation share is .031 vs obs .054 at 0-1 km, I1).

    python scripts/global/rh_snap.py ARM OUT THRESH LO HI [INFL]   # rh_ bench file -> data/kit/rebuild/OUT.npz, never overwrites
INFL (default 1 = off): first scale member deviations from the ensemble mean by INFL at LO-HI, clipped to 0-100
(RH 0-5 km is under-spread: sd/rmse 0.88, miss .153 vs .118 nominal). THRESH > 100 turns the snap off.
"""
import os
import sys

import numpy as np

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]


def snap(x, cols, thresh):
    """-> copy of x (case, member, level) with values >= thresh at cols set to 100."""
    out = x.copy()
    blk = out[..., cols]
    out[..., cols] = np.where(blk >= thresh, 100.0, blk)
    return out


def inflate(x, cols, f):
    """-> copy of x with member deviations about the ensemble mean scaled by f at cols, clipped to 0-100."""
    out = x.copy()
    blk = out[..., cols]
    mu = np.nanmean(blk, 1, keepdims=True)   # audit AUD-121: one NaN member must not blank the rest
    out[..., cols] = np.clip(mu + f * (blk - mu), 0.0, 100.0)
    return out


def main(arm, out, thresh, lo, hi, infl="1"):
    import earthgram_global as EG
    from rebuild_bench import OUT
    dst = os.path.join(OUT, out + ".npz")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    a = dict(np.load(os.path.join(OUT, arm + ".npz")))
    h = np.asarray(EG.heights())
    cols = np.flatnonzero((h >= float(lo)) & (h <= float(hi)))
    before = (a["RH"][..., cols] >= 99.5).mean()
    if float(infl) != 1:
        a["RH"] = inflate(a["RH"].astype(np.float64), cols, float(infl))
        print(f"  RH spread x{infl} at {lo}-{hi} m")
    a["RH"] = snap(a["RH"], cols, float(thresh)).astype(a["RH"].dtype)
    print(f"  RH >= {thresh} -> 100 at {lo}-{hi} m ({len(cols)} levels): share >= 99.5 {before:.4f} -> {(a['RH'][..., cols] >= 99.5).mean():.4f}")
    np.savez_compressed(dst, **a)
    print(f"wrote {dst} from {arm}")


if __name__ == "__main__":
    x = np.array([[[90.0, 96.0, 98.0]]])
    y = snap(x, np.array([1, 2]), 95.0)
    assert y.tolist() == [[[90.0, 100.0, 100.0]]] and x[0, 0, 1] == 96.0
    z = inflate(np.array([[[10.0], [30.0]], [[95.0], [99.0]]]), np.array([0]), 2.0)
    assert np.allclose(z[0, :, 0], [0.0, 40.0]) and np.allclose(z[1, :, 0], [93.0, 100.0])
    if len(sys.argv) > 1:
        main(*sys.argv[1:])
    else:
        print("selftest ok")
