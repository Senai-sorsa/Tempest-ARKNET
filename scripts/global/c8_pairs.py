"""C8 (opt-in, new, 0oe): a balloon-pairs file whose rows are those of data/train/balloon_pairs.npz (same rows, same order, so
build_balloon_ft.py --pairs gives the same rows and the control's feature overlays still apply via rebase_overlay.py), with the
obs of every row <= --last-year re-read from another IGRA heights store (e.g. data/igra_heights_c8, WGS84 latitude-aware
heights, or data/igra_heights_cur, g0 heights from the current converter). Each row takes the store's sounding of the same
station nearest its time within --tol-min; u, v, T, RH are replaced only where both values are finite, so the validity mask (and
the kept rows) stay the same. Rows after --last-year keep their obs. Holdout stations never (checked). Never overwrites.

    python scripts/global/c8_pairs.py --igra data/igra_heights_c8 --out data/train/balloon_pairs_c8.npz
"""
import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
from gruan_pairs import twin  # noqa: E402
from tempest.geo import global_store as gs  # noqa: E402
from tempest.geo import holdout  # noqa: E402
from tempest.ingest.igra_to_heights import load as load_igra  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS, PROFILE  # noqa: E402

NH = len(HEIGHTS)


def swap(obs, new):
    """(n, 4, NH) old obs, (n, 4, NH) new obs (NaN = no twin) -> copy with new values where both are finite."""
    out = obs.copy()
    take = np.isfinite(obs) & np.isfinite(new)
    out[take] = new[take]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pairs", default=os.path.join(ROOT, "data", "train", "balloon_pairs.npz"))
    ap.add_argument("--igra", required=True, help="IGRA heights store to read the obs from")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tol-min", type=int, default=60)
    ap.add_argument("--last-year", type=int, default=2021)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    pr = dict(np.load(a.pairs))
    pts = gs.points()
    yr = pr["time"].astype("datetime64[Y]").astype(int) + 1970
    new = np.full_like(pr["obs"], np.nan)
    frame = set()
    for p in np.unique(pr["point"]):
        rows = np.flatnonzero((pr["point"] == p) & (yr <= a.last_year))
        f = os.path.join(a.igra, f"{pts['igra'][p]}.npz")
        if not len(rows) or not os.path.exists(f):
            continue
        holdout.check(lat=pts["lat"][p:p + 1], lon=pts["lon"][p:p + 1], times=pr["time"][rows], what=f"C8 {pts['igra'][p]}", max_year=2023)
        d = load_igra(f)
        frame.add(str(d.get("height_frame", "g0")))
        o = np.argsort(d["time"], kind="stable")
        k = twin(pr["time"][rows], np.asarray(d["time"])[o], a.tol_min)
        hit = rows[k >= 0]
        new[hit] = np.stack([np.asarray(d[v])[o[k[k >= 0]], :NH] for v in PROFILE], 1)
    obs = swap(pr["obs"], new)
    assert (yr[np.isfinite(new).any((1, 2))] <= a.last_year).all()
    assert np.array_equal(np.isfinite(obs), np.isfinite(pr["obs"])), "validity mask changed"
    with open(a.out, "wb") as fh:
        np.savez(fh, obs=obs.astype(np.float32), era=pr["era"], point=pr["point"], time=pr["time"])
    n = np.isfinite(new).any((1, 2)).sum()
    m = (yr <= a.last_year).sum()
    print(f"store frame(s) {sorted(frame)}; {n:,} of {m:,} rows <= {a.last_year} have a twin ({n / max(m, 1):.1%})")
    for v in PROFILE:
        i = PROFILE.index(v)
        dd = (obs - pr["obs"])[:, i]
        print(f"  {v}: mean (new - old) {np.nanmean(dd):+.4f}, mean |new - old| {np.nanmean(np.abs(dd)):.4f}, "
              f"share changed {np.mean(np.abs(dd[np.isfinite(dd)]) > 1e-6):.3f}")
    print(f"{len(pr['point']):,} rows -> {a.out}", flush=True)


if __name__ == "__main__":
    ob = np.full((2, 4, NH), np.nan); ob[0, :, :3] = 1.0
    nw = np.full((2, 4, NH), 2.0); nw[1] = np.nan
    s = swap(ob, nw)
    assert (s[0, :, :3] == 2).all() and np.isnan(s[0, :, 3:]).all() and np.isnan(s[1]).all()
    if len(sys.argv) > 1:
        main()
    else:
        print("selftest ok")
