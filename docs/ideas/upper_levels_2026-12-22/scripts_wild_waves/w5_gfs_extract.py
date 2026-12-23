"""T3 (idea 24), step 1: read archived open GFS forecasts (leads 24, 120, 240 h; levels to 1 Pa) at the places of MLS, SABER and lidar profiles.
Only valid dates in 2021 (fit years). Files of later years are never opened: the date is checked in the file name first."""
import sys, os, glob, re, datetime as dt, numpy as np, eccodes as ec
OUT = sys.argv[1]; R = np.random.default_rng(0)
LID = np.load("data/kit/ndacc_lidar_T.npz" if os.path.exists("data/kit/ndacc_lidar_T.npz") else "data/raw/ndacc_lidar_T.npz")
lt = LID["time"]
TAI = np.datetime64("1993-01-01T00:00:00", "s")
def points(day, hh):
    """profiles within 3 h (satellites) or 9 h (lidar) of the valid time -> lat, lon, kind, index"""
    x = dt.date(int(day[:4]), int(day[4:6]), int(day[6:])); vt = np.datetime64(f"{x}T{hh}:00:00", "s"); k = f"{x.year}_{x.timetuple().tm_yday:03d}"; o = []
    p = f"data/raw/sat_d8/mls/{k}.npz"
    if os.path.exists(p):
        z = np.load(p); s = (z["gph_status"] % 2 == 0) & (z["gph_quality"] > .7) & (z["status"] % 2 == 0) & (z["convergence"] < 1.03) & np.isfinite(z["lat"]) & (abs(TAI + z["time_tai93"].astype("timedelta64[s]") - vt) < np.timedelta64(3, "h"))
        i = np.flatnonzero(s); o.append((z["lat"][i], z["lon"][i], np.zeros(len(i), int), i))
    p = f"data/raw/sat_d8/saber/{k}.npz"
    if os.path.exists(p):
        z = np.load(p); yd = np.array([int(k.replace("_", ""))]); s = (z["yyyyddd"] == yd) & np.isfinite(z["lat"]) & (abs(np.datetime64(f"{x}T00:00:00", "s") + z["sec"].astype("timedelta64[s]") - vt) < np.timedelta64(3, "h"))
        i = np.flatnonzero(s); o.append((z["lat"][i], z["lon"][i], np.ones(len(i), int), i))
    i = np.flatnonzero(abs(lt - vt.astype("datetime64[m]")) < np.timedelta64(9, "h")); o.append((LID["lat"][i], LID["lon"][i], np.full(len(i), 2), i))
    return [np.concatenate(c) for c in zip(*o)]
for p in sorted(glob.glob("data/raw/dl_gfs_d28/gfs_*.grib2")):
    m = re.search(r"_f(\d+)_valid(\d{8})(\d\d)", p); lead, day, hh = m[1], m[2], m[3]
    if day[:4] != "2021": continue
    o = f"{OUT}/gfs_{day}{hh}_{lead}.npz"
    if os.path.exists(o): continue
    la, lo, kind, idx = points(day, hh)
    if not len(la): print(day, hh, "no truth", flush=True); continue
    D = {}; ij = None
    with open(p, "rb") as f:
        while (g := ec.codes_grib_new_from_file(f)) is not None:
            s, tl = ec.codes_get(g, "shortName"), ec.codes_get(g, "typeOfLevel")
            if (s in ("t", "u", "v", "gh") and tl in ("isobaricInhPa", "isobaricInPa")) or s == "orog":
                if ij is None:
                    ni, nj = ec.codes_get(g, "Ni"), ec.codes_get(g, "Nj"); a0, o0, da = (ec.codes_get(g, q) for q in ("latitudeOfFirstGridPointInDegrees", "longitudeOfFirstGridPointInDegrees", "iDirectionIncrementInDegrees"))
                    ij = np.clip(np.rint((a0 - la) / da), 0, nj - 1).astype(int) * ni + (np.rint(((lo - o0) % 360) / da).astype(int) % ni)
                D[(s, 0. if s == "orog" else ec.codes_get(g, "level") * (1. if tl == "isobaricInhPa" else .01))] = ec.codes_get_values(g)[ij].astype(np.float32)
            ec.codes_release(g)
    P = sorted({q for s, q in D if s == "t"}, reverse=True)
    np.savez(o, p=P, orog=D[("orog", 0.)], lat=la, lon=lo, kind=kind, idx=idx, **{s: np.stack([D.get((s, q), np.full(len(la), np.nan, np.float32)) for q in P], 1) for s in ("t", "u", "v", "gh")})
    print(day, hh, lead, "levels", len(P), P[-3:], "mls/saber/lidar", *np.bincount(kind, minlength=3), flush=True)
