"""PC2 b1 / V3 dr.20: training file for a sonde fine-tune over the full column. Two changes to a balloon target file BAL (T already in the grid frame,
frame_departure.py), same rows:
  1. fill_top_idx of u, v and T = the lower of the ERA5 top and the sounding's own highest good level, so that fill_mask = true leaves the levels
     above the burst out of the loss (there the target is only ERA5 plus the last departure). RH keeps its ERA5 top, as in mr16.
  2. the RH target comes from RHSRC (balloon RH), because frame_departure starts from a file whose RH is plain ERA5.

--overlay SRC DST (opt-in) also writes DST = the wider-input overlay SRC (its cond and names) on top of OUT. Never overwrites.

    python scripts/global/balloon_top.py BAL.npz RHSRC.npz --out OUT.npz [--pairs balloon_pairs.npz] [--overlay SRC.npz DST.npz]
"""
import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
import build_balloon_ft as B  # noqa: E402
from tempest.generator.train import _load_one  # noqa: E402
from tempest.profiles.to_heights import PROFILE  # noqa: E402

VARS = ("u", "v", "T")
H = np.asarray(B.HEIGHTS, float)
TOL = 50.0       # m: a grid level this little above the sounding's top still counts (a tenth of a step; the pairs end at 18 km, so without it
                 # every station a few metres below the grid orography would lose its 18 km temperature)


def _key(point, time):
    return (np.asarray(point, np.int64) << 32) + np.asarray(time).astype("datetime64[h]").astype(np.int64)


def tops(era, obs, point, time, row_point, row_time, dz, chunk=100000):
    """era, obs (P, 4, 44) balloon pairs on heights above the station; point, time (P,); rows (n,), dz (n,) = station - grid orography (m)
    -> (n, 3) int8: highest good level of u, v (station frame) and T (grid frame). No good level = 0; two soundings of one hour = the lower top."""
    iv = [PROFILE.index(v) for v in VARS]
    lim = np.array([B.MAX_DEP[v] for v in VARS])[None, :, None]
    top = np.zeros((len(obs), 3), np.int64)
    for i in range(0, len(obs), chunk):
        o, e = np.asarray(obs[i:i + chunk])[:, iv], np.asarray(era[i:i + chunk])[:, iv]
        with np.errstate(invalid="ignore"):
            ok = np.abs(o - e) <= lim                                        # NaN -> False
        top[i:i + chunk] = np.where(ok.any(-1), len(H) - 1 - ok[..., ::-1].argmax(-1), 0)
    k = _key(point, time)
    order = np.argsort(k, kind="stable")
    uk, start = np.unique(k[order], return_index=True)
    top = np.minimum.reduceat(top[order], start, axis=0)
    rk = _key(row_point, row_time)
    j = np.minimum(np.searchsorted(uk, rk), len(uk) - 1)
    if not (uk[j] == rk).all():
        raise SystemExit(f"{int((uk[j] != rk).sum()):,} rows have no balloon pair: wrong pairs file; nothing written")
    out = top[j]
    out[:, 2] = np.clip(np.searchsorted(H, H[out[:, 2]] + np.asarray(dz, float) + TOL, side="right") - 1, 0, len(H) - 1)
    return out.astype(np.int8)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bal"); ap.add_argument("rhsrc"); ap.add_argument("--out", required=True)
    ap.add_argument("--pairs", default=os.path.join(ROOT, "data", "train", "balloon_pairs.npz"))
    ap.add_argument("--overlay", nargs=2, metavar=("SRC", "DST"))
    a = ap.parse_args(argv)
    for f in [a.out] + (a.overlay[1:] if a.overlay else []):
        if os.path.exists(f):
            raise SystemExit(f"{f} exists: never overwritten")
    b, r = _load_one(a.bal), _load_one(a.rhsrc)
    for k in ("row_point", "row_time", "year", "target_names"):
        if not np.array_equal(b[k], r[k]):
            raise SystemExit(f"{k} differs: not the same rows; nothing written")
    if int(b["year"].max()) > 2021:
        raise SystemExit("rows after 2021: DEV years do not belong in a target")
    if a.overlay:
        src = _load_one(a.overlay[0])
        if os.path.basename(str(np.asarray(src["base_npz"])).replace("\\", "/")) != os.path.basename(a.bal) or len(src["cond"]) != len(b["year"]):
            raise SystemExit(f"{a.overlay[0]} is not an overlay on {a.bal}; nothing written")
        if "fill_top_idx" in src:
            raise SystemExit(f"{a.overlay[0]} has its own fill_top_idx, which would hide the new one; nothing written")
    names = [str(x) for x in np.asarray(b["cond_names"])]
    rp = np.asarray(b["row_point"])
    dz = B.st_elev(B.gs.points(B.gs.STORE), np.unique(rp))[rp] - np.asarray(b["cond"][:, names.index("elev_grid")], float)
    if not np.isfinite(dz).all():
        raise SystemExit("a row without a station elevation; nothing written")
    p = _load_one(a.pairs)
    t = tops(p["era"], p["obs"], np.asarray(p["point"]), np.asarray(p["time"]), rp, np.asarray(b["row_time"]), dz)
    iv = [PROFILE.index(v) for v in VARS]
    fill = np.array(b["fill_top_idx"])
    fill[:, iv] = np.minimum(fill[:, iv], t)
    tn = np.asarray(b["target_names"]).astype(str)
    rh = np.flatnonzero(np.char.startswith(tn, "RH_") | (tn == "rh2m"))
    tgt = np.array(b["target"])
    moved = float((np.abs(tgt[::97][:, rh] - r["target"][::97][:, rh]) > 1e-6).any(1).mean())
    tgt[:, rh] = r["target"][:, rh]
    for i, v in zip(iv, VARS):
        q = H[np.quantile(fill[:, i], [.05, .25, .5], method="lower").astype(int)]
        print(f"{v}: top reaches 18 km in {(fill[:, i] == len(H) - 1).mean():.1%} of rows; 5/25/50 % quantile {q[0]:.0f}/{q[1]:.0f}/{q[2]:.0f} m", flush=True)
    print(f"{len(tgt):,} rows; RH columns taken from the second file change {moved:.1%} of sampled rows", flush=True)
    out = {k: v for k, v in b.items() if k not in ("target", "fill_top_idx")}
    out["correction"] = np.array(str(np.asarray(b["correction"])) + "; balloon RH; fill_top_idx of u, v, T cut at the sounding's top (balloon_top)")
    with open(a.out, "xb") as fh:
        np.savez(fh, target=tgt, fill_top_idx=fill, **out)
    if a.overlay:
        src["base_npz"] = np.array(os.path.abspath(a.out))
        with open(a.overlay[1], "xb") as fh:
            np.savez(fh, **src)
    print("wrote " + ", ".join([a.out] + (a.overlay[1:] if a.overlay else [])), flush=True)


if __name__ == "__main__":
    main()
