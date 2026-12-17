"""V3 stage 2 D8 (0pz): satellite temperature truth 15-110 km. Days 1 / 11 / 21 of each month, years <= 2023 only.

    python scripts/global/fetch_d8_satT.py --test                     # selftest + one day of each source to a temp folder
    python scripts/global/fetch_d8_satT.py --source saber|mls [--out data/raw/sat_d8] [--min-free-gb 32]

saber: TIMED/SABER Level 2A v2.0 (data.gats-inc.com, public), files *_02.07.nc (02.08 where a day has no 02.07, 2020 on; 0q9), 2002-02 .. 2023. Each orbit file
  is read in memory; ktemp, ln pressure and ln density are put on Z = 15..110 km every 1 km (linear in height, NaN
  outside the profile). Per event: lat / lon / time taken at the level closest to 50 km, date, mode (0 = down, 1 = up
  scan), orbit. Fill -999 is dropped.
mls: Aura MLS v5 Temperature (ML2T) + geopotential height (ML2GPH) from GES DISC (Earthdata token in
  ~/.earthdata_token, Bearer), 2004-08 .. 2023, kept on MLS's own 55 pressure levels: T, T precision, GPH, Status,
  Quality, Convergence, lat, lon, Time (s since 1993-01-01 TAI), local solar time. NO screening is applied here:
  screen at use per the MLS v5 data quality document (Status even, precision > 0, Quality / Convergence thresholds,
  recommended pressure range).

Out: <out>/<source>/<yyyy>_<ddd>.npz. Existing days are skipped (resume); .part then rename; failures retried in up
to 3 passes. Nothing after 2023 is requested.
"""
import argparse
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.request
from datetime import date

import numpy as np

LAST_YEAR = 2023
Z = np.arange(15.0, 110.0 + 0.5, 1.0)              # km
SABER = "https://data.gats-inc.com/saber/Version2_0/Level2A"
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json?short_name={sn}&version=005&temporal={d}T00:00:00Z,{d}T23:59:59Z&page_size=10"


def day_list(source):
    y0, m0 = (2002, 2) if source == "saber" else (2004, 8)
    return [(y, m, d) for y in range(y0, LAST_YEAR + 1) for m in range(1, 13) for d in (1, 11, 21) if (y, m) >= (y0, m0)]


def interp_event(alt, fields, z=Z):
    """alt (L,) km with -999 fill; fields list of (L,) arrays -> list of (len(z),) NaN outside the valid range."""
    ok = (alt > -900) & np.isfinite(alt)
    for f in fields:
        ok &= (f > -900) & np.isfinite(f)
    if ok.sum() < 10:
        return None
    a = alt[ok]
    o = np.argsort(a)
    return [np.interp(z, a[o], f[ok][o], left=np.nan, right=np.nan) for f in fields]


def saber_orbit(blob):
    import scipy.io
    f = scipy.io.netcdf_file(io.BytesIO(blob), "r", mmap=False)
    v = {k: np.asarray(f.variables[k][:], np.float64) for k in
         ("date", "time", "tplatitude", "tplongitude", "tpaltitude", "pressure", "ktemp", "density", "mode")}
    ob = f._attributes.get("Orbitnumber", -1)
    try:
        orbit = int(ob.decode() if isinstance(ob, bytes) else np.asarray(ob).ravel()[0])
    except (ValueError, IndexError):
        orbit = -1
    out = []
    for e in range(v["ktemp"].shape[0]):
        alt = v["tpaltitude"][e]
        p, d = v["pressure"][e], v["density"][e]
        r = interp_event(alt, [v["ktemp"][e], np.where(p > 0, np.log(np.maximum(p, 1e-30)), -999.0),
                               np.where(d > 0, np.log(np.maximum(d, 1e-30)), -999.0)])
        if r is None:
            continue
        good = (alt > -900) & (v["tplatitude"][e] > -900) & (v["time"][e] > -900)
        if not good.any():
            continue
        k = np.flatnonzero(good)[np.argmin(np.abs(alt[good] - 50.0))]
        yd = int(v["date"][e])
        if yd // 1000 > LAST_YEAR:
            continue
        out.append((r, (v["tplatitude"][e, k], v["tplongitude"][e, k], yd, v["time"][e, k] / 1000.0, v["mode"][e], orbit)))
    return out


def _req(u):
    return urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (data fetch)"})   # the GATS server refuses urllib's default agent


def fetch_saber_day(y, doy, dest):
    lst = urllib.request.urlopen(_req(f"{SABER}/{y}/{doy:03d}/"), timeout=120).read().decode("latin-1")
    ver = "02.07"
    names = sorted(set(re.findall(r'href="(SABER_L2A_\d{7}_\d+_02\.07\.nc)"', lst)))
    if not names:                                     # 0q9: from 2020 the server holds 02.08 (and older 02.02) only
        ver = "02.08"
        names = sorted(set(re.findall(r'href="(SABER_L2A_\d{7}_\d+_02\.08\.nc)"', lst)))
    if not names:
        return "none"
    T, LP, LD, meta = [], [], [], []
    for n in names:
        for tr in range(3):
            try:
                blob = urllib.request.urlopen(_req(f"{SABER}/{y}/{doy:03d}/{n}"), timeout=300).read()
                break
            except Exception:                         # noqa: BLE001 - 3 tries, then the day fails
                if tr == 2:
                    raise
                time.sleep(30)
        for r, m in saber_orbit(blob):
            T.append(r[0]); LP.append(r[1]); LD.append(r[2]); meta.append(m)
    meta = np.asarray(meta, np.float64).reshape(-1, 6)
    part = dest[:-4] + ".part.npz"
    np.savez_compressed(part, T=np.asarray(T, np.float32).reshape(-1, Z.size), lnp_hpa=np.asarray(LP, np.float32).reshape(-1, Z.size),
                        lnrho_cm3=np.asarray(LD, np.float32).reshape(-1, Z.size), z_km=Z, lat=meta[:, 0], lon=meta[:, 1],
                        yyyyddd=meta[:, 2].astype(int), sec=meta[:, 3], mode=meta[:, 4].astype(int), orbit=meta[:, 5].astype(int),
                        note=f"SABER L2A v2.0 ({ver}) ktemp K, ln pressure (hPa), ln density (molecules/cm3) on z_km")
    os.replace(part, dest)
    return f"{len(meta)} events, {len(names)} orbits, {ver}"


def _token():
    return open(os.path.expanduser("~/.earthdata_token")).read().strip()


def _mls_file(sn, d, tok):
    e = json.load(urllib.request.urlopen(CMR.format(sn=sn, d=d), timeout=120))["feed"]["entry"]
    links = [l["href"] for g in e for l in g["links"] if l["href"].startswith("https://data.gesdisc") and l["href"].endswith(".he5")]
    if not links:
        return None
    import requests
    r = requests.get(links[0], headers={"Authorization": "Bearer " + tok}, timeout=300)
    r.raise_for_status()
    if r.content[:4] != b"\x89HDF":
        raise ValueError(f"{sn} {d}: not HDF5 (login page?)")
    return r.content


def mls_arrays(tblob, gblob):
    import h5py
    with h5py.File(io.BytesIO(tblob), "r") as ft, h5py.File(io.BytesIO(gblob), "r") as fg:
        t, g = ft["HDFEOS/SWATHS/Temperature"], fg["HDFEOS/SWATHS/GPH"]
        tt, gt = t["Geolocation Fields/Time"][:], g["Geolocation Fields/Time"][:]
        if tt.shape != gt.shape or np.abs(tt - gt).max() > 1.0:
            raise ValueError("T and GPH profiles do not line up")
        return dict(T=t["Data Fields/Temperature"][:], T_prec=t["Data Fields/TemperaturePrecision"][:],
                    status=t["Data Fields/Status"][:], quality=t["Data Fields/Quality"][:], convergence=t["Data Fields/Convergence"][:],
                    gph_m=g["Data Fields/GPH"][:], gph_status=g["Data Fields/Status"][:], gph_quality=g["Data Fields/Quality"][:],
                    lat=t["Geolocation Fields/Latitude"][:], lon=t["Geolocation Fields/Longitude"][:], time_tai93=tt,
                    lst=t["Geolocation Fields/LocalSolarTime"][:], p_hpa=t["Geolocation Fields/Pressure"][:])


def fetch_mls_day(y, m, d, dest, tok):
    ds = f"{y}-{m:02d}-{d:02d}"
    tb = _mls_file("ML2T", ds, tok)
    gb = _mls_file("ML2GPH", ds, tok) if tb else None
    if tb is None or gb is None:
        return "none"
    arr = mls_arrays(tb, gb)
    part = dest[:-4] + ".part.npz"
    np.savez_compressed(part, **arr, note="Aura MLS v5 ML2T + ML2GPH, unscreened (fill -999.99); screen per v5 DQ doc at use")
    os.replace(part, dest)
    return f"{arr['T'].shape[0]} profiles"


def _selftest():
    alt = np.r_[np.linspace(120, 10, 300), -999.0 * np.ones(100)]
    t = np.r_[200 + 0.5 * np.linspace(120, 10, 300), -999.0 * np.ones(100)]
    r = interp_event(alt, [t])[0]
    assert np.allclose(r, 200 + 0.5 * Z)
    alt2 = alt.copy(); alt2[:150] = -999.0                     # top missing -> NaN above the profile
    r2 = interp_event(alt2, [t])[0]
    assert np.isnan(r2[Z > alt2[150] + 1e-9]).all() and np.isfinite(r2[Z < alt2[150] - 1e-9]).all()
    assert interp_event(alt[:5], [t[:5]]) is None
    assert all(y <= LAST_YEAR for s in ("saber", "mls") for y, _, _ in day_list(s))
    assert day_list("mls")[0] == (2004, 8, 1) and day_list("saber")[0] == (2002, 2, 1)
    print("selftest ok", flush=True)


def run(a, out, tok):
    todo = day_list(a.source)
    for rnd in range(3):
        failed = []
        for y, m, d in todo:
            doy = date(y, m, d).timetuple().tm_yday
            dest = os.path.join(out, f"{y}_{doy:03d}.npz")
            if os.path.exists(dest):
                continue
            if shutil.disk_usage(out).free / 1e9 < a.min_free_gb:
                sys.exit(f"stop: C: free under {a.min_free_gb} GB")
            t0 = time.time()
            try:
                msg = fetch_saber_day(y, doy, dest) if a.source == "saber" else fetch_mls_day(y, m, d, dest, tok)
            except Exception as e:                    # noqa: BLE001 - logged, retried next pass
                print(f"pass {rnd}: {y}_{doy:03d} failed: {type(e).__name__}: {str(e)[:150]}", flush=True)
                failed.append((y, m, d))
                continue
            print(f"{y}_{doy:03d}: {msg}, {time.time() - t0:.0f} s {time.strftime('%H:%M')}", flush=True)
        if not failed:
            print(f"all days done {time.strftime('%H:%M')}", flush=True)
            return
        todo = failed
        time.sleep(300)
    sys.exit(f"{len(todo)} days still missing after 3 passes")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["saber", "mls"])
    ap.add_argument("--out", default="data/raw/sat_d8")
    ap.add_argument("--min-free-gb", type=float, default=32.0)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    _selftest()
    if a.test:
        tmp = tempfile.mkdtemp(prefix="d8_test_")
        t0 = time.time()
        print("saber", fetch_saber_day(2010, 11, os.path.join(tmp, "s.npz")), f"{time.time() - t0:.0f} s", flush=True)
        with np.load(os.path.join(tmp, "s.npz")) as s:
            T = s["T"]
            print(f"  T 20 / 50 / 85 km median {np.nanmedian(T[:, 5]):.1f} / {np.nanmedian(T[:, 35]):.1f} / {np.nanmedian(T[:, 70]):.1f} K;"
                  f" p 50 km {np.exp(np.nanmedian(s['lnp_hpa'][:, 35])):.3f} hPa; lat {s['lat'].min():.0f}..{s['lat'].max():.0f}; size {os.path.getsize(os.path.join(tmp, 's.npz'))}", flush=True)
        t0 = time.time()
        print("mls", fetch_mls_day(2010, 1, 11, os.path.join(tmp, "m.npz"), _token()), f"{time.time() - t0:.0f} s", flush=True)
        with np.load(os.path.join(tmp, "m.npz")) as s:
            p, T, g = s["p_hpa"], s["T"], s["gph_m"]
            k = int(np.argmin(np.abs(p - 1.0)))
            good = (s["status"] % 2 == 0) & (T[:, k] > 0)
            print(f"  {p[k]:.2f} hPa: T median {np.median(T[good, k]):.1f} K, GPH {np.median(g[good, k]) / 1000:.1f} km; size {os.path.getsize(os.path.join(tmp, 'm.npz'))}; dir {tmp}", flush=True)
        return
    if not a.source:
        ap.error("--source needed")
    out = os.path.join(a.out, a.source)
    os.makedirs(out, exist_ok=True)
    run(a, out, _token() if a.source == "mls" else None)


if __name__ == "__main__":
    main()
