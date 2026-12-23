"""V3 stage 2 D7 (0pz): GNSS radio-occultation dry temperature + pressure, 8-40 km MSL every 0.5 km, from the UCAR
CDAAC atmPrf tarballs (public, no login). Tarballs are STREAMED and parsed in memory: nothing but the small per-day
table is written.

    python scripts/global/fetch_d7_ro.py --test                      # selftest + first 200 profiles of one COSMIC-2 day
    python scripts/global/fetch_d7_ro.py --source cosmic1|cosmic2 [--out data/raw/ro_d7_40km] [--min-free-gb 32]
    python scripts/global/fetch_d7_ro.py --source metop --local data/raw/dl_ro_metop_d7     # re-parse the 9.9 GB on disk

Days: cosmic1 repro2021, day 11 of each month 2006-05 .. 2019-12 (if a day is missing, the next of 12 / 13 / 14);
cosmic2 nrt, day 11 of each month 2020-2021 and days 1 / 11 / 21 of 2022-2023 (DEV); metop = whatever is on disk
(2022-23, days 1 / 11 / 21). Years after 2023 are refused everywhere (2024+ is scoring only, never read here).

Out: <out>/<source>/<yyyy>_<ddd>.npz: T (n, 65) K, P (n, 65) hPa (NaN outside a profile's valid range), z (m), lat,
lon, year, month, day, hour, sat (index into sats). Dry T equals true T only where water vapour is negligible (above
~8 km outside the tropics, above ~12 km in the tropics); use wetPf2 products for the lower troposphere. Profiles with
the bad flag set are dropped. Existing day files are skipped (resume); .part then rename.
"""
import argparse
import io
import os
import shutil
import sys
import tarfile
import time
import urllib.request
from datetime import date

import numpy as np
import scipy.io

BASE = "https://data.cosmic.ucar.edu/gnss-ro"
Z = np.arange(8000.0, 40000.0 + 1, 500.0)
LAST_YEAR = 2023


def profile(z_km, t_c, p_hpa):
    """(T K, P hPa) at the Z levels, NaN outside the valid range; None if < 10 valid points or < 3 levels filled."""
    ok = (t_c > -900) & (p_hpa > 0) & np.isfinite(t_c) & np.isfinite(z_km) & np.isfinite(p_hpa)
    z, t, lp = z_km[ok] * 1000.0, t_c[ok] + 273.15, np.log(p_hpa[ok])
    if len(z) < 10:
        return None
    o = np.argsort(z)
    z, t, lp = z[o], t[o], lp[o]
    rt = np.interp(Z, z, t, left=np.nan, right=np.nan)
    rp = np.exp(np.interp(Z, z, lp, left=np.nan, right=np.nan))
    return (rt, rp) if np.isfinite(rt).sum() >= 3 else None


def parse_tar(tf, sat_of, limit=None):
    rows_t, rows_p, meta, nbad = [], [], [], 0
    for m in tf:
        if not m.isfile():
            continue
        f = scipy.io.netcdf_file(io.BytesIO(tf.extractfile(m).read()), "r", mmap=False)
        a = f._attributes
        if a.get("bad", b"1") not in (b"0", "0") or int(a["year"]) > LAST_YEAR:
            nbad += 1
            continue
        r = profile(np.asarray(f.variables["MSL_alt"][:], np.float64), np.asarray(f.variables["Temp"][:], np.float64),
                    np.asarray(f.variables["Pres"][:], np.float64))
        if r is None:
            nbad += 1
            continue
        rows_t.append(r[0].astype(np.float32))
        rows_p.append(r[1].astype(np.float32))
        meta.append((float(a["lat"]), float(a["lon"]), int(a["year"]), int(a["month"]), int(a["day"]),
                     int(a["hour"]) + int(a["minute"]) / 60.0, sat_of(m.name, a)))
        if limit and len(meta) >= limit:
            break
    return rows_t, rows_p, meta, nbad


def save(dest, rows_t, rows_p, meta, sats, src):
    meta = np.asarray(meta, np.float64).reshape(-1, 7)
    part = dest[:-4] + ".part.npz"
    np.savez_compressed(part, T=np.stack(rows_t) if rows_t else np.zeros((0, Z.size), np.float32),
                        P=np.stack(rows_p) if rows_p else np.zeros((0, Z.size), np.float32), z=Z,
                        lat=meta[:, 0], lon=meta[:, 1], year=meta[:, 2].astype(int), month=meta[:, 3].astype(int),
                        day=meta[:, 4].astype(int), hour=meta[:, 5], sat=meta[:, 6].astype(int), sats=np.array(sats),
                        note=f"dry T (K) and P (hPa), atmPrf, {src}")
    os.replace(part, dest)


def days(source):
    if source == "cosmic1":
        return [(y, m, 11) for y in range(2006, 2020) for m in range(1, 13) if (y, m) >= (2006, 5)]
    if source == "cosmic2":
        return [(y, m, 11) for y in (2020, 2021) for m in range(1, 13)] + \
               [(y, m, d) for y in (2022, 2023) for m in range(1, 13) for d in (1, 11, 21)]
    raise ValueError(source)


def url(source, y, doy):
    if y > LAST_YEAR:
        raise ValueError("years after 2023 are not read")
    if source == "cosmic1":
        return f"{BASE}/cosmic1/repro2021/level2/{y}/{doy:03d}/atmPrf_repro2021_{y}_{doy:03d}.tar.gz"
    return f"{BASE}/cosmic2/nrt/level2/{y}/{doy:03d}/atmPrf_nrt_{y}_{doy:03d}.tar.gz"


def sat_name(member_name):
    """atmPrf_C2E3.2022.001.00.03.G10_0001.0001_nc -> C2E3 (the leo id)."""
    return os.path.basename(member_name).split("_")[1].split(".")[0]


def run_remote(a, out):
    sats = []

    def sat_of(name, _):
        s = sat_name(name)
        if s not in sats:
            sats.append(s)
        return sats.index(s)

    todo = days(a.source)
    for y, mo, d in todo:
        if y > LAST_YEAR:
            sys.exit("years after 2023 are not read")
        for shift in range(4):                       # a missing day -> the next one
            doy = date(y, mo, d).timetuple().tm_yday + shift
            dest = os.path.join(out, f"{y}_{doy:03d}.npz")
            if os.path.exists(dest):
                break
            if shutil.disk_usage(out).free / 1e9 < a.min_free_gb:
                sys.exit(f"stop: C: free under {a.min_free_gb} GB")
            t0, err = time.time(), None
            for tr in range(3):
                try:
                    sats.clear()
                    with urllib.request.urlopen(url(a.source, y, doy), timeout=300) as r, \
                            tarfile.open(fileobj=r, mode="r|gz") as tf:
                        rt, rp, meta, nbad = parse_tar(tf, sat_of)
                    save(dest, rt, rp, meta, list(sats), a.source)
                    print(f"{y}_{doy:03d}: {len(meta)} profiles, dropped {nbad}, {time.time() - t0:.0f} s {time.strftime('%H:%M')}", flush=True)
                    err = None
                    break
                except urllib.error.HTTPError as e:
                    err = e
                    if e.code == 404:
                        break
                    time.sleep(60)
                except Exception as e:               # noqa: BLE001 - logged and retried
                    err = e
                    time.sleep(60)
            if err is None:
                break
            print(f"{y}_{doy:03d}: failed {type(err).__name__}: {str(err)[:150]}", flush=True)
    print(f"all days done {time.strftime('%H:%M')}", flush=True)


def run_local(a, out):
    tars = sorted(f for f in os.listdir(a.local) if f.endswith(".tar.gz"))
    by_day = {}
    for fn in tars:                                  # metopb_atmPrf_postProc_2022_001.tar.gz
        p = fn[:-7].split("_")
        if int(p[-2]) > LAST_YEAR:
            continue
        by_day.setdefault((int(p[-2]), int(p[-1])), []).append(fn)
    for (y, doy), fns in sorted(by_day.items()):
        dest = os.path.join(out, f"{y}_{doy:03d}.npz")
        if os.path.exists(dest):
            continue
        sats, rt, rp, meta, nbad = [], [], [], [], 0
        for fn in fns:
            sats.append(fn.split("_")[0])
            k = len(sats) - 1
            try:
                with tarfile.open(os.path.join(a.local, fn), "r:gz") as tf:
                    t_, p_, m_, b_ = parse_tar(tf, lambda *_: k)
            except Exception as e:                   # noqa: BLE001 - broken tarball reported, skipped
                print("FAIL", fn, e, flush=True)
                continue
            rt += t_; rp += p_; meta += m_; nbad += b_
        save(dest, rt, rp, meta, sats, "metop postProc")
        print(f"{y}_{doy:03d}: {len(meta)} profiles, dropped {nbad} {time.strftime('%H:%M')}", flush=True)
    print(f"all days done {time.strftime('%H:%M')}", flush=True)


def _selftest():
    zk = np.linspace(5, 45, 200)
    tc = np.linspace(-20, -40, 200)
    pp = 1000 * np.exp(-zk / 7.0)
    t, p = profile(zk, tc, pp)
    assert np.allclose(t, np.interp(Z, zk * 1000, tc + 273.15)) and np.allclose(p, 1000 * np.exp(-Z / 7000.0), rtol=1e-6)
    t, p = profile(np.linspace(5, 20, 50), np.linspace(-20, -80, 50), 1000 * np.exp(-np.linspace(5, 20, 50) / 7.0))
    assert np.isnan(t[Z > 20000]).all() and np.isfinite(t[Z <= 20000]).all()
    tc2 = tc.copy(); tc2[::2] = -999.0
    assert np.isfinite(profile(zk, tc2, pp)[0]).sum() > 50
    assert profile(zk[:8], tc[:8], pp[:8]) is None
    assert sat_name("atmPrf_C2E3.2022.001.00.03.G10_0001.0001_nc") == "C2E3"
    assert all(y <= LAST_YEAR for s in ("cosmic1", "cosmic2") for y, _, _ in days(s))
    try:
        url("cosmic2", 2024, 1)
        raise AssertionError("2024 allowed")
    except ValueError:
        pass
    print("selftest ok", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["cosmic1", "cosmic2", "metop"])
    ap.add_argument("--local", help="folder of tarballs on disk (metop)")
    ap.add_argument("--out", default="data/raw/ro_d7_40km")
    ap.add_argument("--min-free-gb", type=float, default=32.0)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    _selftest()
    if a.test:
        t0 = time.time()
        sats = []
        with urllib.request.urlopen(url("cosmic2", 2023, 11), timeout=300) as r, tarfile.open(fileobj=r, mode="r|gz") as tf:
            rt, rp, meta, nbad = parse_tar(tf, lambda n, _: sats.append(sat_name(n)) or 0, limit=200)
        T, P = np.stack(rt), np.stack(rp)
        print(f"{len(meta)} profiles in {time.time() - t0:.0f} s, dropped {nbad}; T 8 / 20 / 35 km median "
              f"{np.nanmedian(T[:, 0]):.1f} / {np.nanmedian(T[:, 24]):.1f} / {np.nanmedian(T[:, 54]):.1f} K; P 20 km "
              f"{np.nanmedian(P[:, 24]):.1f} hPa; top filled share {np.isfinite(T[:, -1]).mean():.2f}; sats {sorted(set(sats))}", flush=True)
        return
    if not a.source:
        ap.error("--source needed")
    out = os.path.join(a.out, a.source)
    os.makedirs(out, exist_ok=True)
    if a.source == "metop":
        if not a.local:
            ap.error("--local needed for metop")
        run_local(a, out)
    else:
        run_remote(a, out)


if __name__ == "__main__":
    main()
