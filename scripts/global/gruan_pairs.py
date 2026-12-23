"""GR1 (opt-in, new): a balloon-pairs file whose rows are those of data/train/balloon_pairs.npz, with the obs of every row that
has a GRUAN GDP twin (data/gruan_heights, same station, launch within --tol-min of the row's store hour) replaced by GRUAN.
Same rows, same order, so build_balloon_ft.py --pairs gives the same rows as the control and the control's feature overlays
(cond) still apply. u, v, T are replaced only where the IGRA value is finite (the low-level validity mask, and so the kept
rows, stay the same); RH is replaced wherever GRUAN is finite (GRUAN RH is corrected for the sonde's dry bias and is
trusted above 5 km, where IGRA RH is often missing or biased). Years <= 2021 only; holdout stations never (gruan_to_heights
already skips them; checked again here). Never overwrites.

    python scripts/global/gruan_pairs.py --out data/train/balloon_pairs_gruB.npz

GR1 A/B (opt-in, --out-a, as scripts/global/bufr_pairs.py): also add a new row for every GRUAN flight (<= last-year, with an
IGRA report within --tol-min) whose rounded launch hour lies within 1 h of the daily store hour at a point not already paired
then. --out-a gets IGRA obs on every row (the control), --out the same rows with GRUAN substituted. The added rows have
era = NaN: these files are only for build_balloon_ft.py --pairs, never balloon_cov bank / fit / cv.

    python scripts/global/gruan_pairs.py --out-a data/train/balloon_pairs_gruA2.npz --out data/train/balloon_pairs_gruB2.npz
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
from tempest.ingest.gruan_to_heights import load  # noqa: E402
from tempest.ingest.igra_to_heights import load as load_igra  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS, PROFILE  # noqa: E402

NH = len(HEIGHTS)


def site_point(wmo, igra_ids):
    """GRUAN wmo string -> the store point whose IGRA id ends with the 5-digit WMO number, else -1."""
    w = str(wmo)[-5:]
    if not w.isdigit():
        return -1
    m = np.flatnonzero(np.char.endswith(np.asarray(igra_ids).astype(str), w))
    return int(m[0]) if len(m) == 1 else -1


def twin(row_t, launch_t, tol_min):
    """For each row time (datetime64) the index of the nearest launch within tol_min minutes, else -1 (launch_t sorted)."""
    a = np.asarray(row_t, "datetime64[m]").astype(np.int64)
    b = np.asarray(launch_t, "datetime64[m]").astype(np.int64)
    if not len(b):
        return np.full(len(a), -1)
    j = np.searchsorted(b, a).clip(1, max(len(b) - 1, 1)) if len(b) > 1 else np.zeros(len(a), int)
    if len(b) > 1:
        j = np.where(np.abs(b[j - 1] - a) <= np.abs(b[j] - a), j - 1, j)
    return np.where(np.abs(b[j] - a) <= tol_min, j, -1)


def substitute(obs, gru):
    """(n, 4, NH) IGRA, (n, 4, NH) GRUAN -> copy: u, v, T where both finite, RH wherever GRUAN is finite."""
    out = obs.copy()
    rh = PROFILE.index("RH")
    take = np.isfinite(gru) & np.isfinite(obs)
    take[:, rh] = np.isfinite(gru[:, rh])
    out[take] = gru[take]
    return out


def new_rows(launch_t, store_t, igra_t, tol_min):
    """Sorted launches, sorted daily store hours, sorted IGRA times -> (launch idx, store idx, IGRA idx) for the launches whose
    rounded hour is within 1 h of a store hour and that have an IGRA report within tol_min minutes."""
    lh = (np.asarray(launch_t, "datetime64[m]") + np.timedelta64(30, "m")).astype("datetime64[h]")
    i, j = _match(lh, store_t) if len(store_t) > 1 else (np.array([], int), np.array([], int))
    g = twin(np.asarray(launch_t)[i], igra_t, tol_min)
    ok = g >= 0
    return i[ok], j[ok], g[ok]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pairs", default=os.path.join(ROOT, "data", "train", "balloon_pairs.npz"))
    ap.add_argument("--gruan", default=os.path.join(ROOT, "data", "gruan_heights"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--tol-min", type=int, default=90, help="launch within this many minutes of the row's store hour")
    ap.add_argument("--last-year", type=int, default=2021)
    ap.add_argument("--out-a", help="GR1 A/B: also add new rows (see above); this file gets IGRA obs on every row")
    ap.add_argument("--igra", default=os.path.join(ROOT, "data", "igra_heights"))
    a = ap.parse_args(argv)
    for f in (a.out, a.out_a):
        if f and os.path.exists(f):
            raise SystemExit(f"{f} exists: never overwritten")
    pr = dict(np.load(a.pairs))
    pts = gs.points()
    gru = np.full_like(pr["obs"], np.nan)
    files = sorted(glob.glob(os.path.join(a.gruan, "RS41*.npz"))) + sorted(glob.glob(os.path.join(a.gruan, "RS92*.npz")))   # RS41 first: it wins a tie
    for f in files:
        d = load(f)
        p = site_point(d["wmo"], pts["igra"])
        if p < 0:
            continue
        yr = d["time"].astype("datetime64[Y]").astype(int) + 1970
        o = np.flatnonzero(yr <= a.last_year)
        o = o[np.argsort(d["time"][o], kind="stable")]
        rows = np.flatnonzero((pr["point"] == p) & ~np.isfinite(gru).any((1, 2)))
        if not len(o) or not len(rows):
            continue
        holdout.check(lat=pts["lat"][p:p + 1], lon=pts["lon"][p:p + 1], times=pr["time"][rows], what=f"GRUAN {os.path.basename(f)}", max_year=2023)
        k = twin(pr["time"][rows], d["time"][o], a.tol_min)
        hit = rows[k >= 0]
        src = o[k[k >= 0]]
        gru[hit] = np.stack([d[v][src, :NH] for v in PROFILE], 1)
        print(f"  {os.path.basename(f)[:-4]}: point {p}, {len(hit)} rows", flush=True)
    assert (pr["time"][np.isfinite(gru).any((1, 2))].astype("datetime64[Y]").astype(int) + 1970 <= a.last_year).all()
    obs_b = substitute(pr["obs"], gru)
    if a.out_a:
        key = set(zip(pr["point"].tolist(), pr["time"].astype(np.int64).tolist()))
        nw = []                                            # (point, store hour, IGRA obs, GRUAN obs)
        for f in files:
            d = load(f)
            p = site_point(d["wmo"], pts["igra"])
            fi = os.path.join(a.igra, f"{pts['igra'][p]}.npz") if p >= 0 else ""
            if p < 0 or not os.path.exists(fi):
                continue
            yr = d["time"].astype("datetime64[Y]").astype(int) + 1970
            o = np.flatnonzero(yr <= a.last_year)
            o = o[np.argsort(d["time"][o], kind="stable")]
            months = sorted({str(x) for x in d["time"][o].astype("datetime64[M]")})
            st = []
            for name in months:
                fn = os.path.join(gs.STORE, f"{name}.npz")
                if os.path.exists(fn):
                    with np.load(fn) as z:
                        st.append(z["valid_time"].astype("datetime64[h]"))
            if not st:
                continue
            st = np.sort(np.concatenate(st))
            g = load_igra(fi)
            go = np.argsort(g["time"], kind="stable")
            i, j, gi = new_rows(d["time"][o], st, np.asarray(g["time"])[go], a.tol_min)
            holdout.check(lat=pts["lat"][p:p + 1], lon=pts["lon"][p:p + 1], times=st[j], what=f"GRUAN {os.path.basename(f)}", max_year=2023)
            n = 0
            for li, sj, ii in zip(o[i], j, go[gi]):
                k = (p, int(st[sj].astype(np.int64)))
                if k in key:
                    continue
                key.add(k)
                ig = np.stack([np.asarray(g[v])[ii, :NH] for v in PROFILE]).astype(np.float32)
                nw.append((p, st[sj], ig, np.stack([d[v][li, :NH] for v in PROFILE]).astype(np.float32)))
                n += 1
            print(f"  {os.path.basename(f)[:-4]}: point {p}, {n} new rows", flush=True)
        ia = np.array([x[2] for x in nw], np.float32).reshape(-1, 4, NH)
        ib = substitute(ia, np.array([x[3] for x in nw], np.float32).reshape(-1, 4, NH))
        point = np.concatenate([pr["point"], np.array([x[0] for x in nw], np.int32)]).astype(np.int32)
        time = np.concatenate([pr["time"], np.array([x[1] for x in nw], "datetime64[h]")])
        assert (time[len(pr["point"]):].astype("datetime64[Y]").astype(int) + 1970 <= a.last_year).all()
        era = np.concatenate([pr["era"], np.full((len(nw), 4, NH), np.nan, np.float32)])
        with open(a.out_a, "wb") as fh:
            np.savez(fh, obs=np.concatenate([pr["obs"], ia]).astype(np.float32), era=era, point=point, time=time)
        pr = dict(obs=np.concatenate([pr["obs"], ia]), era=era, point=point, time=time)
        obs_b = np.concatenate([obs_b, ib])
        gru = np.concatenate([gru, np.where(np.isfinite(ib), ib, np.nan)])
        print(f"{len(nw):,} new rows -> {a.out_a}", flush=True)
    with open(a.out, "wb") as fh:
        np.savez(fh, obs=obs_b.astype(np.float32), era=pr["era"], point=pr["point"], time=pr["time"])
    n = np.isfinite(gru).any((1, 2)).sum()
    for v in PROFILE:
        k = PROFILE.index(v)
        d = (obs_b - pr["obs"])[:, k]
        d = d[np.isfinite(gru).any((1, 2))]                # only the rows with a GRUAN twin
        add = (np.isfinite(obs_b[:, k]) & ~np.isfinite(pr["obs"][:, k])).sum()
        print(f"  {v}: |GRUAN - IGRA| mean {np.nanmean(np.abs(d)):.2f} on {np.isfinite(d).sum():,} values, {add:,} values added")
    print(f"{len(pr['point']):,} rows, {n:,} with a GRUAN twin -> {a.out}", flush=True)


if __name__ == "__main__":
    t = np.array(["2020-01-01T12", "2020-01-01T00", "2020-01-02T12"], "datetime64[h]")
    L = np.array(["2020-01-01T10:45", "2020-01-02T09:00"], "datetime64[m]")
    assert twin(t, L, 90).tolist() == [0, -1, -1]
    ob = np.full((1, 4, NH), np.nan); ob[0, :3, 0] = 1.0; ob[0, 3, 0] = 50.0
    gr = np.full((1, 4, NH), 2.0)
    s = substitute(ob, gr)
    assert s[0, 0, 0] == 2 and np.isnan(s[0, 0, 1]) and (s[0, 3] == 2).all()
    assert site_point("10393", np.array(["GMM00010393", "USM00072469"])) == 0 and site_point("nil", np.array(["X"])) == -1
    lt = np.array(["2020-01-01T11:20", "2020-01-02T08:00", "2020-01-03T23:40"], "datetime64[m]")
    sh = np.array(["2020-01-01T12", "2020-01-02T12", "2020-01-04T00"], "datetime64[h]")
    ig = np.array(["2020-01-01T12:00", "2020-01-04T00:00"], "datetime64[m]")
    i, j, g = new_rows(lt, sh, ig, 90)                     # day 2: 08 h is 4 h off the store hour; day 3: IGRA 20 min off
    assert i.tolist() == [0, 2] and j.tolist() == [0, 2] and g.tolist() == [0, 1], (i, j, g)
    if len(sys.argv) > 1:
        main()
    else:
        print("selftest ok")
