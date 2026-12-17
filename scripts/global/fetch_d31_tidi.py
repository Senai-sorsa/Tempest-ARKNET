"""V3 stage 2 D31 (0q0): TIMED / TIDI Level 3 vector winds (u, v) at 70-90 km, every day 2002-2023, from the NASA SPDF
mirror of the Michigan TIDI archive (the Michigan FTP no longer answers).

    python scripts/global/fetch_d31_tidi.py --test              # selftest + one real day, nothing written
    python scripts/global/fetch_d31_tidi.py [--first 2002] [--last 2023] [--workers 3] [--min-free-gb 32]

Source: https://spdf.gsfc.nasa.gov/pub/data/timed/tidi/vector/<yyyy>/TIDI_PB_<yyyyddd>_P0100_S0450_D011_R<nn>.VEC.gz
(gzip of a netCDF3 file; the highest R<nn> of a day is the current revision). Kept: vectors with data_ok = T and
p_status = 0; levels 70-90 km (alt_retrieved 70, 72.5 ... 90); u, v (m/s, eastward / northward), var_u, var_v ((m/s)^2),
lat, lon, epoch seconds, lst, sza, measure_track (W/C), ascending. Values with |wind| > 400 m/s or var <= 0 -> NaN.
Output: data/raw/tidi_d31/<yyyy>_<ddd>.npz (written .part then renamed; days already done are skipped).
Years after 2023 are refused (2024+ locked). TIDI winds below ~85 km are noisy (daytime O2 emission is weak there):
the scorer must use var_u / var_v, not treat them as exact truth.
"""
import argparse
import gzip
import io
import os
import re
import shutil
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

BASE = "https://spdf.gsfc.nasa.gov/pub/data/timed/tidi/vector/"
LAST_YEAR = 2023
Z_KEEP = (70.0, 90.0)
OUT = "data/raw/tidi_d31"
UA = {"User-Agent": "Mozilla/5.0 (data fetch)"}
TIDI_EPOCH = np.datetime64("1980-01-06T00:00:00", "s")   # GPS epoch; checked against ut_date / ut_time in parse()


def _get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            if k == tries - 1:
                raise
        except Exception:
            if k == tries - 1:
                raise
        time.sleep(10 * (k + 1))


def year_files(year):
    """{ddd: file name of the highest revision} for one year."""
    if year > LAST_YEAR:
        raise ValueError(f"{year} is after {LAST_YEAR}: locked")
    html = _get(f"{BASE}{year}/").decode("latin-1")
    best = {}
    for name in set(re.findall(r'href="(TIDI_PB_(\d{7})_P0100_S0450_D011_R(\d+)\.VEC\.gz)"', html)):
        fn, yd, rev = name
        d = int(yd[4:])
        if int(yd[:4]) == year and (d not in best or int(rev) > best[d][1]):
            best[d] = (fn, int(rev))
    return {d: v[0] for d, v in best.items()}


def parse(blob):
    """gzip bytes -> dict of kept arrays (None if no good vectors)."""
    from scipy.io import netcdf_file
    raw = gzip.decompress(blob) if blob[:2] == b"\x1f\x8b" else blob
    f = netcdf_file(io.BytesIO(raw), "r", mmap=False)
    v = f.variables
    alt = np.asarray(v["alt_retrieved"].data, float)
    kz = (alt >= Z_KEEP[0] - 1e-6) & (alt <= Z_KEEP[1] + 1e-6)
    ok = (np.asarray(v["data_ok"].data).reshape(-1) == b"T") & (np.asarray(v["p_status"].data) == 0)
    if not ok.any():
        return None
    out = {"z_km": alt[kz].astype(np.float32)}
    for name in ("u", "v"):
        x = np.asarray(v[name].data, float)[ok][:, kz]
        var = np.asarray(v["var_" + name].data, float)[ok][:, kz]
        bad = ~np.isfinite(x) | (np.abs(x) > 400) | ~np.isfinite(var) | (var <= 0)
        out[name] = np.where(bad, np.nan, x).astype(np.float32)
        out["var_" + name] = np.where(bad, np.nan, var).astype(np.float32)
    sec = np.asarray(v["time"].data, np.int64)[ok] + np.asarray(v["ms_time"].data, np.int64)[ok] / 1000.0
    # time check: ut_date (yyyyddd) + ut_time (ms of day) must agree with the epoch seconds
    yd = np.array([int(b"".join(r)) for r in np.asarray(v["ut_date"].data)[ok]])
    day0 = np.array([np.datetime64(f"{y // 1000}-01-01", "s") + np.timedelta64(int(y % 1000) - 1, "D") for y in yd])
    t_ut = day0 + (np.asarray(v["ut_time"].data, np.int64)[ok] // 1000).astype("timedelta64[s]")
    t_ep = TIDI_EPOCH + np.floor(sec).astype(np.int64).astype("timedelta64[s]")
    off = np.median((t_ut - t_ep).astype(np.int64))
    if abs(off) > 60:   # GPS-UTC leap seconds (13-18 s) are fine; anything larger means the epoch guess is wrong
        raise ValueError(f"TIDI time epoch check failed: ut - epoch = {off} s")
    out["time"] = t_ut.astype("datetime64[s]").astype(np.int64)
    for name in ("lat", "lon", "lst", "sza"):
        out[name] = np.asarray(v[name].data, np.float32)[ok]
    out["warm"] = (np.asarray(v["measure_track"].data).reshape(-1)[ok] == b"W")
    out["ascending"] = (np.asarray(v["ascending"].data).reshape(-1)[ok] == b"T")
    f.close()
    return out


def selftest():
    from scipy.io import netcdf_file
    b = io.BytesIO()
    f = netcdf_file(b, "w")
    f.createDimension("nvec", 3); f.createDimension("nalts", 3); f.createDimension("onechar", 1); f.createDimension("date_len", 7)
    def var(n, typ, dims, val):
        x = f.createVariable(n, typ, dims); x[:] = val
    var("alt_retrieved", "f4", ("nalts",), [67.5, 70.0, 72.5])
    var("u", "f4", ("nvec", "nalts"), [[1, 2, 3], [4, 5, 999], [7, 8, 9]])
    var("var_u", "f4", ("nvec", "nalts"), [[1, 1, 1], [1, 1, 1], [1, -1, 1]])
    var("v", "f4", ("nvec", "nalts"), [[1, 2, 3], [4, 5, 6], [7, 8, 9]])
    var("var_v", "f4", ("nvec", "nalts"), [[1, 1, 1]] * 3)
    var("data_ok", "c", ("nvec", "onechar"), np.array([[b"T"], [b"T"], [b"F"]]))
    var("p_status", "i4", ("nvec",), [0, 0, 0])
    t0 = int((np.datetime64("2022-01-11T00:00:05", "s") - TIDI_EPOCH).astype(np.int64))
    var("time", "i4", ("nvec",), [t0, t0 + 10, t0 + 20]); var("ms_time", "i2", ("nvec",), [0, 0, 0])
    var("ut_date", "c", ("nvec", "date_len"), np.array([list("2022011")] * 3, "S1"))
    var("ut_time", "i4", ("nvec",), [5000 - 18000, 15000 - 18000, 25000 - 18000])   # 18 leap s: ut_time < epoch time
    for n in ("lat", "lon", "lst", "sza"):
        var(n, "f4", ("nvec",), [1, 2, 3])
    var("measure_track", "c", ("nvec", "onechar"), np.array([[b"W"], [b"C"], [b"W"]]))
    var("ascending", "c", ("nvec", "onechar"), np.array([[b"T"], [b"F"], [b"T"]]))
    f.flush()
    raw = b.getvalue()
    f.close()
    o = parse(gzip.compress(raw))
    assert o["u"].shape == (2, 2) and list(o["z_km"]) == [70.0, 72.5], o["u"].shape
    assert o["u"][0, 0] == 2 and np.isnan(o["u"][1, 1]) and o["v"][1, 1] == 6
    assert list(o["warm"]) == [True, False]
    try:
        year_files(2024)
        raise AssertionError("2024 not refused")
    except ValueError:
        pass
    print("selftest ok")


def save(path, d):
    tmp = path + ".part"
    with open(tmp, "wb") as fh:
        np.savez_compressed(fh, **d)
    os.replace(tmp, path)


def one_day(year, d, fn, out):
    path = os.path.join(out, f"{year}_{d:03d}.npz")
    if os.path.exists(path):
        return "skip"
    o = parse(_get(f"{BASE}{year}/{fn}"))
    if o is None:
        o = {"none": np.array(True)}
    o["source_file"] = np.array(fn)
    save(path, o)
    return int(len(o.get("time", [])))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--first", type=int, default=2002)
    ap.add_argument("--last", type=int, default=LAST_YEAR)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--min-free-gb", type=float, default=32.0)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.last > LAST_YEAR:
        sys.exit(f"--last {a.last} > {LAST_YEAR}: locked")
    selftest()
    if a.test:
        t = time.time()
        fs = year_files(2022)
        o = parse(_get(f"{BASE}2022/{fs[11]}"))
        u = o["u"]
        print(f"2022-011 {fs[11]}: {len(u)} vectors, z {o['z_km'].min()}-{o['z_km'].max()} km, "
              f"u median / sd per level {np.round(np.nanmedian(u, 0), 1)} / {np.round(np.nanstd(u, 0), 1)}, "
              f"median sqrt(var_u) {np.round(np.sqrt(np.nanmedian(o['var_u'], 0)), 1)}, "
              f"time {np.datetime64(int(o['time'][0]), 's')}, {time.time() - t:.0f} s; {len(fs)} days listed in 2022")
        return
    os.makedirs(a.out, exist_ok=True)
    for p in range(3):
        failed = 0
        for year in range(a.first, a.last + 1):
            if shutil.disk_usage(a.out).free / 1e9 < a.min_free_gb:
                sys.exit(f"free disk below {a.min_free_gb} GB: stopping")
            try:
                fs = year_files(year)
            except Exception as e:
                print(f"{year}: listing failed {e!r}", flush=True)
                failed += 1
                continue
            t = time.time()
            with ThreadPoolExecutor(a.workers) as ex:
                futs = {d: ex.submit(one_day, year, d, fn, a.out) for d, fn in sorted(fs.items())}
            n, bad = 0, 0
            for d, fu in futs.items():
                try:
                    r = fu.result()
                    n += r if isinstance(r, int) else 0
                except Exception as e:
                    bad += 1
                    print(f"{year}_{d:03d}: {e!r}", flush=True)
            failed += bad
            print(f"{year}: {len(fs)} days, {n} new vectors, {bad} failed, {time.time() - t:.0f} s {time.strftime('%H:%M')}", flush=True)
        if not failed:
            break
        print(f"pass {p + 1}: {failed} failures, retrying in 300 s", flush=True)
        time.sleep(300)
    print("all days done", time.strftime("%H:%M"), flush=True)


if __name__ == "__main__":
    main()
