"""D26: GEFS v12 reforecast at the 7,483 global store points, paired 1:1 with the local HRES archive records.

For every HRES record (data/raw/wb2_hres_global/YYYYMM.npz) with a 00 UTC start and lead <= 240 h, fetch the same
(start, lead) from the GEFS v12 reforecast (AWS noaa-gefs-retrospective, 00 UTC daily, 2000-2019 only) by byte range
from the .idx files: u v t q z on the HRES 13 levels + u10 v10 t2m sp. Only the store points are kept, packed with
the HRES month's own int16 code, so global_store.hres(name, store=OUT) reads the result.

  python -I scripts/global/fetch_d26_gefs.py [--member c00] [--first 2016-01] [--last 2019-12] [--every 1]

Writes OUT/<member>/YYYYMM.npz via .part + os.replace; finished months are skipped. --every N keeps every N-th start
day (spread members on a subsample).
"""
import argparse, datetime as dt, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

import eccodes
import numpy as np

B = "https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast"
HRES, OUT = "data/raw/wb2_hres_global", "data/raw/gefs_rf_global"
G = 9.80665
# store name -> GEFS file stem; upper-air fields split at 700 hPa into two files
UA = {"u": "ugrd", "v": "vgrd", "t": "tmp", "q": "spfh", "z": "hgt"}
SFC = {"u10": ("ugrd_hgt", "10 m above ground"), "v10": ("vgrd_hgt", "10 m above ground"),
       "t2m": ("tmp_2m", "2 m above ground"), "sp": ("pres_sfc", "surface")}


def get(url, rng=None, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={rng[0]}-{rng[1] if rng[1] is not None else ''}"} if rng else {})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(10 * (k + 1))


def idx(key):
    """[(start byte, end byte or None, level text, step text)] from the .idx file."""
    rows = [l.split(":") for l in get(f"{B}/{key}.idx").decode().strip().splitlines()]
    return [(int(r[1]), int(rows[i + 1][1]) - 1 if i + 1 < len(rows) else None, r[4], r[5]) for i, r in enumerate(rows)]


def step_text(L):
    return f"{L} hour fcst"


def decode(msg, il, jl):
    """Field at the store points (0.25 deg grid indices il, jl), bilinear on the message's own global grid
    (GEFS reforecast: 0.25 deg up to 700 hPa and at the surface, 0.5 deg above 700 hPa)."""
    h = eccodes.codes_new_from_message(msg)
    try:
        ni, nj = eccodes.codes_get(h, "Ni"), eccodes.codes_get(h, "Nj")
        res = eccodes.codes_get(h, "iDirectionIncrementInDegrees")
        assert eccodes.codes_get(h, "latitudeOfFirstGridPointInDegrees") == 90.0 and ni * res == 360 and (nj - 1) * res == 180,             f"unexpected grid {ni}x{nj} at {res}"
        f = eccodes.codes_get_values(h).reshape(nj, ni)
    finally:
        eccodes.codes_release(h)
    fi, fj = il * 0.25 / res, jl * 0.25 / res
    i0, j0 = np.minimum(np.floor(fi).astype(int), nj - 2), np.floor(fj).astype(int) % ni
    wi, wj = fi - i0, fj - np.floor(fj)
    j1 = (j0 + 1) % ni
    return ((1 - wi) * ((1 - wj) * f[i0, j0] + wj * f[i0, j1]) + wi * ((1 - wj) * f[i0 + 1, j0] + wj * f[i0 + 1, j1])).astype(np.float32)


def one_start(s, leads, member, levels, il, jl):
    """{lead: {name: array}} for one start (all wanted leads, one idx read per file)."""
    tag = f"{s:%Y}/{s:%Y%m%d%H}/{member}/Days:1-10"
    jobs = []  # (name, level index or None, lead, key, byte range)
    for name, stem in UA.items():
        for part in ("pres", "pres_abv700mb"):
            key = f"{tag}/{stem}_{part}_{s:%Y%m%d%H}_{member}.grib2"
            for a, b, lev, st in idx(key):
                if lev.endswith(" mb") and int(lev[:-3]) in levels:
                    for L in leads:
                        if st == step_text(L):
                            jobs.append((name, levels.index(int(lev[:-3])), L, key, (a, b)))
    for name, (stem, want) in SFC.items():
        key = f"{tag}/{stem}_{s:%Y%m%d%H}_{member}.grib2"
        for a, b, lev, st in idx(key):
            for L in leads:
                if lev == want and st == step_text(L):
                    jobs.append((name, None, L, key, (a, b)))
    q_miss = [lv for lv in levels if lv < 100]  # spfh files stop at 100 hPa
    want = len(leads) * (5 * len(levels) + 4 - len(q_miss))
    if len(jobs) != want:  # archive gap for this start (e.g. 2016-04-05): caller drops the start
        raise LookupError(f"{s}: {len(jobs)} records, want {want}")
    with ThreadPoolExecutor(4) as ex:
        msgs = list(ex.map(lambda j: get(f"{B}/{j[3]}", j[4]), jobs))
    vals = [decode(m, il, jl) for m in msgs]  # eccodes is not thread-safe: decode in this thread only
    out = {L: {} for L in leads}
    P = len(il)
    for (name, li, L, _, _), x in zip(jobs, vals):
        d = out[L]
        if li is None:
            d[name] = x
        else:
            d.setdefault(name, np.full((len(levels), P), np.nan, np.float32))[li] = x * G if name == "z" else x
    i100 = levels.index(100)
    for d in out.values():
        for lv in q_miss:  # shortcut: q above 100 hPa = q at 100 hPa (stratosphere is near-uniformly dry, ~3e-6 kg/kg)
            d["q"][levels.index(lv)] = d["q"][i100]
    return out


def month(name, member, every, il, jl):
    with np.load(f"{HRES}/{name}.npz") as h:
        start, lead, valid, level, code = h["start"], h["lead_h"], h["valid"], h["level"], h["code"]
    keep = [i for i, (s, L) in enumerate(zip(start.astype("datetime64[h]").astype(dt.datetime), lead))
            if s.hour == 0 and 0 < L <= 240 and L % 3 == 0 and (s.timetuple().tm_yday - 1) % every == 0]
    if not keep:
        return None
    cd = {c.split()[0]: (float(c.split()[1]), float(c.split()[2])) for c in code.astype(str)}
    levels = [int(x) for x in level]
    by_start = {}
    for i in keep:
        by_start.setdefault(start[i].astype("datetime64[h]").astype(dt.datetime), []).append(int(lead[i]))
    fields = {}
    for s, Ls in sorted(by_start.items()):
        assert s.year <= 2019, "GEFS v12 reforecast ends 2019"
        try:
            got = one_start(s, Ls, member, levels, il, jl)
        except LookupError as e:
            print(f"skip start {e}", flush=True); continue
        for L, d in got.items():
            fields[(s, L)] = d
    keep = [i for i in keep if (start[i].astype("datetime64[h]").astype(dt.datetime), int(lead[i])) in fields]
    rows = [(start[i].astype("datetime64[h]").astype(dt.datetime), int(lead[i])) for i in keep]
    out = {"start": start[keep], "lead_h": lead[keep], "valid": valid[keep], "level": level, "code": code}
    clipped = 0
    for n in list(UA) + list(SFC):
        x = np.stack([fields[r][n] for r in rows])
        assert np.isfinite(x).all(), f"{name} {n}: missing values"
        sc, of = cd[n]
        q = np.round((x - of) / sc)
        clipped += int(((q < -32768) | (q > 32767)).sum())
        out[n] = np.clip(q, -32768, 32767).astype(np.int16)
    return out, clipped


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--member", default="c00"); a.add_argument("--first", default="2016-01")
    a.add_argument("--last", default="2019-12"); a.add_argument("--every", type=int, default=1)
    a = a.parse_args()
    from tempest.geo import global_store as gs
    p = gs.points()
    il, jl = p["ilat"].astype(int), p["ilon"].astype(int)
    assert np.allclose(90 - 0.25 * il, p["lat"]) and np.allclose((0.25 * jl - p["lon"] + 180) % 360 - 180, 0, atol=1e-6), "store grid != GEFS 0.25 grid"
    od = os.path.join(OUT, a.member if a.every == 1 else f"{a.member}_every{a.every}")
    os.makedirs(od, exist_ok=True)
    names = sorted(f[:6] for f in os.listdir(HRES) if len(f) == 10 and f.endswith(".npz"))
    names = [n for n in names if a.first.replace("-", "") <= n <= a.last.replace("-", "")]
    for n in names:
        fn = os.path.join(od, f"{n}.npz")
        if os.path.exists(fn):
            continue
        t0 = time.time()
        try:
            r = month(n, a.member, a.every, il, jl)
        except Exception as e:
            print(f"FAIL {n}: {e!r}", flush=True); continue
        if r is None:
            continue
        out, clipped = r
        with open(fn + ".part", "wb") as f:
            np.savez(f, **out)
        os.replace(fn + ".part", fn)
        print(f"{a.member} {n}: {len(out['start'])} records, {clipped} clipped values, {time.time()-t0:.0f} s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
