"""Light converter: NCEI global upper-air BUFR months (Upperair-BUFR_dYYYYMM_*.tar.gz) -> high-resolution 0-2 km balloon
profiles on the model height grid, one small npz per store IGRA station (layout and int16 encoding as
tempest.ingest.igra_to_heights, so igra_to_heights.load() reads them). Opt-in, new; nothing existing reads it by default.

    python -E -P scripts/global/bufr_to_heights.py parts data/raw/dl_bufr_seasonal/*.tar.gz --out data/bufr_heights
    python -E -P scripts/global/bufr_to_heights.py merge --out data/bufr_heights

`parts`: one streaming pass per tar (nothing unpacked to disk), one data/bufr_heights/parts/<tar>.npz per tar (resumable:
an existing part is skipped). Kept: TEMP messages (data category 2), years <= 2021, header time within 3 h of a store hour
(the header hour is the nominal or the launch hour; a pair needs the nominal hour within 1 h), stations whose WMO number belongs to a store IGRA point that is not held out
and not within the locked holdout radius, soundings with >= --min-levels levels (high resolution), ascent levels only.
`merge`: parts -> <IGRA id>.npz per station (never overwrites).

Heights are geometric metres above the station ground height (heightOfStationGroundAboveMeanSeaLevel), as IGRA.
Run with -E -P (eccodes needs the user site, so not -I), from the repo root: neither the script dir nor the cwd is a download dir.
"""
import argparse
import glob
import math
import os
import sys
import tarfile
import time as _time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from inspect_bufr_trial import bufr_messages, gc_deg, holdout_places, unwrap  # noqa: E402
from tempest.calibrate.station import to_grid  # noqa: E402
from tempest.ingest.igra_to_heights import MISSING, enc  # noqa: E402
from tempest.profiles.to_heights import G0, HEIGHTS, geometric_height, magnus_rh  # noqa: E402

LAST_YEAR = 2021                       # training years only (2022-23 = DEV, never 2026)
KEYS = ("pressure", "nonCoordinateGeopotentialHeight", "airTemperature", "dewpointTemperature", "windDirection", "windSpeed")


def _f(x):
    """eccodes array -> float64 with the missing markers (-1e100, 2147483647) as NaN."""
    x = np.asarray(x, np.float64)
    return np.where((np.abs(x) > 1e9), np.nan, x)


def nominal(launch):
    """datetime64[m] launch -> datetime64[h] nominal synoptic hour: launch + 45 min, to the nearest 6 h (03:46 -> 06, 23:15 -> 00)."""
    m = (np.asarray(launch, "datetime64[m]") + np.timedelta64(45, "m")).astype(np.int64)
    return ((m + 180) // 360 * 360).astype("datetime64[m]").astype("datetime64[h]")


def to_profile(p, gph, tk, td, wdir, wspd, zsfc, grid, max_h=2000.0):
    """One sounding's levels -> ((4, H) u, v, T, RH on grid; (H,) ln p; [T, p, RH] at the lowest level) or None.
    Only ascent levels up to the first one above max_h + 500 m; levels below the ground (gph < zsfc) are dropped."""
    if not np.isfinite(zsfc):
        return None
    h = geometric_height(gph * G0) - geometric_height(zsfc * G0)
    ok = np.isfinite(h) & (h >= -5.0)
    above = np.flatnonzero(ok & (h > max_h + 500.0))
    n = above[0] if len(above) else len(h)
    sel = np.flatnonzero(ok[:n])
    if len(sel) < 2:
        return None
    h, p, tk, td, wdir, wspd = (a[sel] for a in (h, p, tk, td, wdir, wspd))
    rh = np.clip(magnus_rh(tk, td), 0, 100)
    d = np.deg2rad(np.where(wdir <= 360, wdir, np.nan))
    prof = np.stack([to_grid(h, -wspd * np.sin(d), grid), to_grid(h, -wspd * np.cos(d), grid), to_grid(h, tk, grid), to_grid(h, rh, grid)])
    prof[:, np.asarray(grid) > max_h] = np.nan
    lnp = to_grid(h, np.log(np.where(p > 0, p, np.nan)), grid)
    i0 = int(np.argmin(h))
    return prof, lnp, [tk[i0], p[i0], rh[i0]]


def station_map(points, holdout_toml, igra_list):
    """WMO 5-digit id -> (IGRA id, store lat, lon) for store IGRA points that are WMO stations, not held, not near a holdout place."""
    from tempest.geo.holdout import locked_mask
    pts = np.load(points)
    held = set(str(x) for x in pts["held_igra"])
    places, radius = holdout_places(holdout_toml, igra_list)
    out, dup = {}, set()
    for i, sid in enumerate(pts["igra"]):
        sid = str(sid)
        if len(sid) != 11 or sid[2] != "M" or sid[3:6] != "000" or sid in held:
            continue
        la, lo = float(pts["lat"][i]), float(pts["lon"][i])
        if locked_mask(np.array([la]), np.array([lo])).any() or any(gc_deg(la, lo, a, b) <= radius for _, a, b in places):
            continue
        if sid[-5:] in out:
            dup.add(sid[-5:])
        out[sid[-5:]] = (sid, la, lo)
    for w in dup:                                           # ambiguous WMO number: drop rather than guess
        out.pop(w)
    return out, places, radius


def store_hours(store, months):
    """Store valid times (datetime64[h]) of the given YYYY-MM months that exist."""
    t = []
    for name in months:
        f = os.path.join(store, f"{name}.npz")
        if os.path.exists(f):
            with np.load(f) as d:
                t.append(d["valid_time"].astype("datetime64[h]"))
    return np.sort(np.concatenate(t)) if t else np.array([], "datetime64[h]")


def parts(a):
    from tempest.geo import global_store as gs
    import eccodes as ec
    smap, places, radius = station_map(a.points, a.holdout, a.igra_list)
    print(f"{len(smap)} store WMO stations eligible", flush=True)
    grid = np.asarray(HEIGHTS, np.float64)
    os.makedirs(os.path.join(a.out, "parts"), exist_ok=True)
    for tar in a.tars:
        base = os.path.basename(tar)
        ym = base.split("_d")[1][:6]
        if int(ym[:4]) > LAST_YEAR:
            raise SystemExit(f"{base}: after {LAST_YEAR}, not read")
        dst = os.path.join(a.out, "parts", base.split(".")[0] + ".npz")
        if os.path.exists(dst):
            print(f"{base}: part exists, skipped", flush=True)
            continue
        y, m = int(ym[:4]), int(ym[4:])
        prev = f"{y - (m == 1)}-{(m - 2) % 12 + 1:02d}"
        nxt = f"{y + (m == 12)}-{m % 12 + 1:02d}"
        sh = store_hours(gs.STORE, [prev, f"{y}-{m:02d}", nxt]).astype(np.int64)
        assert len(sh), f"{base}: no store month"
        rows, n_msg, n_unp, n_bad, t0 = {}, 0, 0, 0, _time.time()
        with tarfile.open(tar, "r:*") as t:
            for mem in t:
                if not mem.isfile():
                    continue
                for _, data in unwrap(mem.name, t.extractfile(mem).read()):
                    for raw in bufr_messages(data):
                        n_msg += 1
                        h = ec.codes_new_from_message(raw)
                        try:
                            if ec.codes_get(h, "dataCategory") != 2:
                                continue
                            td = str(ec.codes_get(h, "typicalDate"))
                            th = np.datetime64(f"{td[:4]}-{td[4:6]}-{td[6:8]}T{ec.codes_get(h, 'typicalHour'):02d}", "h").astype(np.int64)
                            j = np.searchsorted(sh, th).clip(1, len(sh) - 1)
                            if min(abs(sh[j] - th), abs(sh[j - 1] - th)) > 3 or int(td[:4]) > LAST_YEAR:
                                continue
                            ec.codes_set(h, "unpack", 1)
                            n_unp += 1
                            ns = ec.codes_get(h, "numberOfSubsets")
                            for k in range(1, ns + 1):
                                pre = f"/subsetNumber={k}/" if ns > 1 else ""
                                try:
                                    wmo = f"{ec.codes_get_array(h, pre + 'blockNumber')[0]:02d}{ec.codes_get_array(h, pre + 'stationNumber')[0]:03d}"
                                except Exception:  # noqa: BLE001 - no station id in this subset
                                    continue
                                if wmo not in smap:
                                    continue
                                v = [_f(ec.codes_get_array(h, pre + key)) for key in KEYS]
                                if len(v[0]) < a.min_levels or len({len(x) for x in v}) != 1:
                                    continue
                                la, lo = (float(_f(ec.codes_get_array(h, pre + q))[0]) for q in ("latitude", "longitude"))
                                sid, sla, slo = smap[wmo]
                                if not (math.isfinite(la) and math.isfinite(lo)) or gc_deg(la, lo, sla, slo) > 1.0:
                                    continue                                  # position does not fit the store station: not this station
                                if any(gc_deg(la, lo, pa, pb) <= radius for _, pa, pb in places):
                                    continue
                                tt = [int(_f(ec.codes_get_array(h, pre + q))[0]) for q in ("year", "month", "day", "hour", "minute")]
                                if tt[0] > LAST_YEAR:
                                    continue
                                launch = np.datetime64(f"{tt[0]:04d}-{tt[1]:02d}-{tt[2]:02d}T{tt[3]:02d}:{tt[4]:02d}", "m")
                                zs = float(_f(ec.codes_get_array(h, pre + "heightOfStationGroundAboveMeanSeaLevel"))[0])
                                r = to_profile(v[0], v[1], v[2], v[3], v[4], v[5], zs, grid, a.max_h)
                                if r is None:
                                    continue
                                key = (sid, launch)
                                if key not in rows or rows[key][-1] < len(v[0]):   # duplicates / corrections: keep the most levels
                                    rows[key] = (la, lo, zs, r[0], r[1], r[2], len(v[0]))
                        except Exception as e:  # noqa: BLE001 - one malformed message is counted, not fatal
                            n_bad += 1
                            if n_bad <= 5:
                                print(f"  skipped message: {type(e).__name__}: {e}", flush=True)
                        finally:
                            ec.codes_release(h)
        keys = sorted(rows)
        q = [rows[k] for k in keys]
        launch = np.array([k[1] for k in keys], "datetime64[m]")
        tmp = dst + ".part.npz"
        np.savez_compressed(tmp, sid=np.array([k[0] for k in keys]), launch=launch, time=nominal(launch),
                            lat=np.float32([x[0] for x in q]), lon=np.float32([x[1] for x in q]), elev=np.float32([x[2] for x in q]),
                            prof=np.float32([x[3] for x in q]).reshape(-1, 4, len(grid)), lnp=np.float32([x[4] for x in q]).reshape(-1, len(grid)),
                            sfc=np.float32([x[5] for x in q]).reshape(-1, 3), nlev=np.int32([x[6] for x in q]))
        os.replace(tmp, dst)
        print(f"{base}: {n_msg:,} messages, {n_unp:,} unpacked, {n_bad} bad, {len(keys):,} soundings at {len(set(k[0] for k in keys))} stations, "
              f"{(_time.time() - t0) / 60:.1f} min", flush=True)


def merge(a):
    files = sorted(glob.glob(os.path.join(a.out, "parts", "*.npz")))
    if not files:
        raise SystemExit("no parts")
    d = [dict(np.load(f)) for f in files]
    allp = {k: np.concatenate([x[k] for x in d]) for k in d[0]}
    for sid in np.unique(allp["sid"]):
        dst = os.path.join(a.out, f"{sid}.npz")
        if os.path.exists(dst):
            raise SystemExit(f"{dst} exists: never overwritten")
        i = np.flatnonzero(allp["sid"] == sid)
        i = i[np.argsort(allp["launch"][i], kind="stable")]
        q = enc(allp["prof"][i], 10)
        np.savez_compressed(dst, time=allp["time"][i], launch=allp["launch"][i], lat=allp["lat"][i], lon=allp["lon"][i],
                            elev=allp["elev"][i], heights=np.asarray(HEIGHTS), u=q[:, 0], v=q[:, 1], T=q[:, 2], RH=q[:, 3],
                            lnp=enc(allp["lnp"][i], 2000), sfc=allp["sfc"][i], nlev=allp["nlev"][i])
    print(f"merged {len(allp['sid']):,} soundings -> {len(np.unique(allp['sid']))} station files in {a.out}", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("parts")
    p.add_argument("tars", nargs="+")
    p.add_argument("--points", default=os.path.join(ROOT, "data", "raw", "era5_global", "points.npz"))
    p.add_argument("--holdout", default=os.path.join(ROOT, "configs", "global_holdout.toml"))
    p.add_argument("--igra-list", default=os.path.join(ROOT, "data", "raw", "igra_list", "igra2-station-list.txt"))
    p.add_argument("--min-levels", type=int, default=300, help="keep only high-resolution soundings (IGRA-style reports have ~20-100 levels)")
    p.add_argument("--max-h", type=float, default=2000.0)
    for q in (p, sp.add_parser("merge")):
        q.add_argument("--out", default=os.path.join(ROOT, "data", "bufr_heights"))
    a = ap.parse_args(argv)
    parts(a) if a.cmd == "parts" else merge(a)


if __name__ == "__main__":
    main()
