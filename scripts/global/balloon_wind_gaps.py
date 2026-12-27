"""iss.54: where did the balloon report no wind near the ground? One row per row of balloon_pairs.npz.

For each height HB the file holds the two reported wind heights around it (lo, hi; m above the first level) and
gap = 1 (no report within max(15 m, 0.2 H)), 0 (reported) or 255 (not known: no raw report, no level on one side, or the
two levels are farther apart than MAX_GAP). Read from the raw IGRA reports, unlocked places, up to 2021 only.
Use: build_balloon_ft.py --wind-gap-fill OUT. Rule and judge: V3_SPRINT_PLAN s1.145 (0x9c).
  python scripts/global/balloon_wind_gaps.py --out data/train/balloon_wind_gaps.npz [--limit 20]
"""
import argparse
import os
import time
import zipfile
from multiprocessing import Pool

import numpy as np

from tempest.calibrate.station import MAX_GAP
from tempest.geo import global_store as gs, holdout
from tempest.ingest.igra_to_heights import G0, geometric_height, heights_gph, magnus_rh, parse

RAW, LAST = "data/raw/dl_igra2_c8", 2021
HB = np.array([50.0, 100.0, 150.0, 200.0, 300.0])


def raw_text(path, want, size=50):
    """Report text of the wanted hours, `size` flights at a time (the file is in time order; nothing after LAST is kept)."""
    with zipfile.ZipFile(path) as z, z.open(z.namelist()[0]) as fh:
        out, keep, n = [], False, 0
        for l in fh:
            if l[:1] == b"#":
                if int(l[13:17]) > LAST:
                    break
                keep = f"{l[13:17].decode()}-{l[18:20].decode()}-{l[21:23].decode()}T{l[24:26].decode()}" in want
                if keep:
                    n += 1
                    if n > size:
                        yield b"".join(out).decode("ascii", "replace")
                        out, n = [], 1
            if keep:
                out.append(l)
    if out:
        yield b"".join(out).decode("ascii", "replace")


def brackets(h, HB=HB):
    """h: sorted reported wind heights (m) -> lo, hi (NaN if not usable) and gap (0 / 1 / 255) at the heights HB."""
    lo, hi, gap = np.full(len(HB), np.nan, np.float32), np.full(len(HB), np.nan, np.float32), np.full(len(HB), 255, np.uint8)
    for m, H in enumerate(HB):
        n = np.searchsorted(h, H)
        if n == 0 or n == len(h) or h[n] - h[n - 1] > MAX_GAP:
            continue
        lo[m], hi[m], gap[m] = h[n - 1], h[n], np.abs(h - H).min() > max(15.0, 0.2 * H)
    return lo, hi, gap


def wind_heights(a):
    """One parsed report -> sorted heights (m above the first level) that carry a wind, or None."""
    lt2, p, gph, tc, rh, dpd, wd, ws = a.T[1:]
    tk = tc / 10 + 273.15
    z = heights_gph(lt2, p, gph, tk, np.where(np.isfinite(rh), rh / 10, magnus_rh(tk, tk - dpd / 10)))
    s = np.flatnonzero(lt2 == 1)
    if not len(s) or not np.isfinite(z[s[0]]):
        return None
    h = geometric_height(z * G0, None) - geometric_height(z[s[0]] * G0, None)
    h = np.unique(h[np.isfinite(h) & np.isfinite(wd) & np.isfinite(ws) & (h >= 0)])
    return h if len(h) >= 2 else None


def station(job):
    """(id, pair rows, pair hours) -> rows found, lo, hi, gap; the report nearest in time (at most 1 h away) counts."""
    sid, row, t = job
    path = f"{RAW}/{sid}-data.txt.zip"
    if not os.path.exists(path):
        return sid, None
    o = np.argsort(t)
    row, t = row[o], t[o].astype("datetime64[h]")
    want = {str(x) for d in (-1, 0, 1) for x in t + np.timedelta64(d, "h")}
    best = {}
    for tx in raw_text(path, want):
        for hd, a in parse(tx):
            r = np.datetime64(f"{hd[13:17]}-{hd[18:20]}-{hd[21:23]}T{hd[24:26]}", "h")
            i = np.searchsorted(t, r)
            j = min((k for k in (i - 1, i) if 0 <= k < len(t)), key=lambda k: abs(int((t[k] - r).astype(int))))
            dt = abs(int((t[j] - r).astype(int)))
            if dt > 1 or (j in best and best[j][0] <= dt):
                continue
            h = wind_heights(a)
            if h is not None:
                best[j] = (dt, *brackets(h))
    if not best:
        return sid, None
    k = sorted(best)
    return sid, (row[k], *(np.stack([best[j][q] for j in k]) for q in (1, 2, 3)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pairs", default="data/train/balloon_pairs.npz")
    ap.add_argument("--limit", type=int, default=0, help="smoke test: only this many stations")
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    t0 = time.time()
    pts = gs.points()
    with np.load(a.pairs) as z:
        P, T = z["point"], z["time"].astype("datetime64[h]")
    use = ~holdout.locked_mask(pts["lat"], pts["lon"])[P] & (T < np.datetime64(f"{LAST + 1}-01-01"))
    lo, hi = (np.full((len(P), len(HB)), np.nan, np.float32) for _ in range(2))
    gap = np.full((len(P), len(HB)), 255, np.uint8)
    o = np.flatnonzero(use)
    o = o[np.argsort(P[o], kind="stable")]
    jobs = [(str(pts["igra"][P[g[0]]]), g, T[g]) for g in np.split(o, np.flatnonzero(np.diff(P[o])) + 1)]
    if a.limit:
        jobs = jobs[::max(1, len(jobs) // a.limit)][:a.limit]
    none = 0
    with Pool(2) as pool:
        for n, (sid, r) in enumerate(pool.imap_unordered(station, jobs), 1):
            if r is None:
                none += 1
            else:
                k = r[0]; lo[k], hi[k], gap[k] = r[1:]
            if n % 50 == 0 or n == len(jobs):
                print(f"{n}/{len(jobs)} stations, {none} without a report, {time.time() - t0:.0f} s", flush=True)
    known = gap != 255
    rows = sum(len(j[1]) for j in jobs)
    print(f"{rows:,} pair rows read; known / gap share by height:", {int(H): (round(float(known[:, m].sum() / rows), 3), round(float((gap[:, m] == 1).sum() / max(1, known[:, m].sum())), 3)) for m, H in enumerate(HB)})
    tmp = a.out + ".tmp.npz"
    np.savez(tmp, lo=lo, hi=hi, gap=gap, heights=HB, point=P, time=T)
    os.replace(tmp, a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
