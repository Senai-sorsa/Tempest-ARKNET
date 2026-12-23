"""BUFR step-1 experiment (opt-in, new): two balloon-pairs files that differ ONLY in where the 0-2 km values come from.

    python scripts/global/bufr_pairs.py --out-a data/train/balloon_pairs_bufrA.npz --out-b data/train/balloon_pairs_bufrB.npz

Rows: data/train/balloon_pairs.npz plus every IGRA sounding that has a high-resolution BUFR twin (scripts/global/bufr_to_heights.py,
same station, same nominal hour) and lies within 1 h of a store hour, at a store point not already paired at that hour.
A: obs = IGRA everywhere (the control). B: the same rows, obs at heights <= 2 km from the BUFR sounding where it is finite,
IGRA above. Only for scripts/global/build_balloon_ft.py --pairs, which reads obs / point / time: the added rows have era = NaN,
so these files must NOT go to balloon_cov bank / fit / cv. Years <= 2021 only. Never overwrites.
"""
import argparse
import glob
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tempest.calibrate.balloon_cov import _match  # noqa: E402
from tempest.geo import global_store as gs  # noqa: E402
from tempest.geo import holdout  # noqa: E402
from tempest.ingest.igra_to_heights import load  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS, PROFILE  # noqa: E402

NH = len(HEIGHTS)


def nearest(t_from, t_to, tol_h):
    """For each t_from (datetime64[h]) the index of the nearest t_to within tol_h hours, else -1 (t_to sorted)."""
    a, b = np.asarray(t_from, "datetime64[h]").astype(np.int64), np.asarray(t_to, "datetime64[h]").astype(np.int64)
    if not len(b):
        return np.full(len(a), -1)
    j = np.searchsorted(b, a).clip(1, max(len(b) - 1, 1))
    j = np.where(np.abs(b[j - 1] - a) <= np.abs(b[j] - a), j - 1, j) if len(b) > 1 else np.zeros(len(a), int)
    return np.where(np.abs(b[j] - a) <= tol_h, j, -1)


def substitute(obs, bufr, max_h=2000.0):
    """(n, 4, NH) IGRA obs, (n, 4, NH) BUFR -> copy with heights <= max_h taken from BUFR where finite."""
    out = obs.copy()
    low = np.asarray(HEIGHTS) <= max_h
    take = np.isfinite(bufr) & low[None, None, :]
    out[take] = bufr[take]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pairs", default=os.path.join(ROOT, "data", "train", "balloon_pairs.npz"))
    ap.add_argument("--bufr", default=os.path.join(ROOT, "data", "bufr_heights"))
    ap.add_argument("--igra", default=os.path.join(ROOT, "data", "igra_heights"))
    ap.add_argument("--out-a", required=True)
    ap.add_argument("--out-b", required=True)
    a = ap.parse_args(argv)
    for f in (a.out_a, a.out_b):
        if os.path.exists(f):
            raise SystemExit(f"{f} exists: never overwritten")
    pr = dict(np.load(a.pairs))
    pts = gs.points()
    key = {(int(p), t) for p, t in zip(pr["point"], pr["time"].astype(np.int64))}
    pos = {k: i for i, k in enumerate(zip(pr["point"].tolist(), pr["time"].astype(np.int64).tolist()))}
    sub_i, sub_b, new = [], [], []                       # existing rows to substitute (index, bufr); new rows (point, time, igra obs, bufr)
    for f in sorted(glob.glob(os.path.join(a.bufr, "*.npz"))):
        sid = os.path.basename(f)[:-4]
        ps = np.flatnonzero(pts["igra"] == sid)
        if len(ps) != 1 or not os.path.exists(os.path.join(a.igra, f"{sid}.npz")):
            continue
        p = int(ps[0])
        b = load(f)
        assert (b["time"].astype("datetime64[Y]").astype(int) + 1970 <= 2021).all(), f"{sid}: BUFR after 2021"
        g = load(os.path.join(a.igra, f"{sid}.npz"))
        months = sorted({str(x) for x in b["time"].astype("datetime64[M]")})
        st = []
        for name in months:
            fn = os.path.join(gs.STORE, f"{name}.npz")
            if os.path.exists(fn):
                with np.load(fn) as d:
                    st.append(d["valid_time"].astype("datetime64[h]"))
        if not st:
            continue
        st = np.sort(np.concatenate(st))
        i, j = _match(b["time"], st)                      # BUFR nominal hour within 1 h of a store hour
        o = np.argsort(g["time"], kind="stable")
        gi = nearest(b["time"][i], g["time"][o], 0)       # the IGRA report of the same nominal hour
        ok = gi >= 0
        i, j, gi = i[ok], j[ok], o[gi[ok]]
        holdout.check(lat=pts["lat"][p:p + 1], lon=pts["lon"][p:p + 1], times=st[j], what=f"BUFR {sid}", max_year=2023)
        bo = np.stack([b[v][i, :NH] for v in PROFILE], 1)
        go = np.stack([g[v][gi, :NH] for v in PROFILE], 1)
        for k in range(len(i)):
            t = int(st[j[k]].astype(np.int64))
            if (p, t) in pos:
                sub_i.append(pos[(p, t)])
                sub_b.append(bo[k])
            elif (p, t) not in key:
                key.add((p, t))
                new.append((p, st[j[k]], go[k], bo[k]))
    n0 = len(pr["point"])
    obs_a = np.concatenate([pr["obs"], np.array([x[2] for x in new], np.float32).reshape(-1, 4, NH)])
    bufr = np.full_like(obs_a, np.nan)
    if sub_i:
        bufr[np.array(sub_i)] = np.array(sub_b, np.float32)
    if new:
        bufr[n0:] = np.array([x[3] for x in new], np.float32)
    obs_b = substitute(obs_a, bufr)
    point = np.concatenate([pr["point"], np.array([x[0] for x in new], np.int32)])
    time = np.concatenate([pr["time"], np.array([x[1] for x in new], "datetime64[h]")])
    assert (time.astype("datetime64[Y]").astype(int) + 1970 <= 2025).all()
    era = np.concatenate([pr["era"], np.full((len(new), 4, NH), np.nan, np.float32)])
    for f, obs in ((a.out_a, obs_a), (a.out_b, obs_b)):
        with open(f, "wb") as fh:
            np.savez(fh, obs=obs.astype(np.float32), era=era, point=point.astype(np.int32), time=time)
    low = np.asarray(HEIGHTS) <= 1000
    d = (obs_b - obs_a)[:, :2][:, :, low]
    print(f"{n0:,} pairs + {len(new):,} new rows; BUFR 0-2 km on {len(set(sub_i)):,} existing + {len(new):,} new rows; "
          f"u/v <= 1 km |B - A| mean {np.nanmean(np.abs(d)):.2f} m/s on {np.isfinite(d).sum():,} values -> {a.out_a}, {a.out_b}", flush=True)


if __name__ == "__main__":
    main()
