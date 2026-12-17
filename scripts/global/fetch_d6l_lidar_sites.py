"""V3 D6L (0ql): MERRA-2 model levels (M2I3NVASM, same variables / levels as D6) at the NDACC lidar sites on lidar nights
only, all 8 three-hourly times, a 4 x 4 grid-point box around each site. D6 has days 1 / 11 / 21 at 00 / 12 UTC only, so
just ~24 DEV 2022-23 lidar profiles fall within 3 h of a D6 time; this pull gives every lidar night a MERRA-2 column
within 1.5 h, for the F1a lidar judge (f1a_lidar_judge.py). Tiny (~0.1 MB a night).

    python scripts/global/fetch_d6l_lidar_sites.py --test
    python scripts/global/fetch_d6l_lidar_sites.py [--years 2019 2023] [--out data/raw/merra2_d6l] [--min-free-gb 32]

One file per site-night: <out>/<site>_YYYYMMDD.nc4 (.part then rename; existing files are skipped, so re-running resumes).
Years after 2023 are refused. Token: ~/.earthdata_token (never printed, never in the repo).
"""
import argparse
import os
import shutil
import sys
import time
import urllib.parse

import numpy as np

from tempest.ingest.fetch_merra2 import BASE, box_index, get, stream

VARS = ("T", "U", "V", "H", "PL", "O3", "QV")
LEVELS = 48
LAST_YEAR = 2023
SITE_FIX = {"hohenpeissenberg": (47.80, 11.02)}      # as e12a_upper_T_lidar.py (NDACC files of this site carry no lat / lon)


def site_coords(d):
    out = {}
    for s in np.unique(d["site"]):
        if s in SITE_FIX:
            out[str(s)] = SITE_FIX[s]
            continue
        m = d["site"] == s
        la, lo = np.nanmedian(d["lat"][m].astype(float)), np.nanmedian(d["lon"][m].astype(float))
        if np.isfinite(la) and np.isfinite(lo):
            out[str(s)] = (float(la), float(((lo + 180.0) % 360.0) - 180.0))
    return out


def nights(path, years):
    d = np.load(path, allow_pickle=False)
    c = site_coords(d)
    t = d["time"].astype("datetime64[D]")
    y = t.astype("datetime64[Y]").astype(int) + 1970
    m = (y >= years[0]) & (y <= years[1])
    return c, sorted({(str(s), str(x)) for s, x in zip(d["site"][m], t[m]) if str(s) in c})


def url(date, la, lo, s=None):
    y, mo, dd = int(date[:4]), int(date[5:7]), int(date[8:10])
    s = s or stream(y, mo)
    j0, j1, i0, i1 = box_index(la - 0.5, la + 0.5, lo - 0.625, lo + 0.625)
    f = f"MERRA2_{s}.inst3_3d_asm_Nv.{y:04d}{mo:02d}{dd:02d}.nc4"
    g = f"[{j0}:1:{j1}][{i0}:1:{i1}]"
    c = ";".join([f"/{v}[0:1:7][0:1:{LEVELS - 1}]{g}" for v in VARS] + [f"/lat[{j0}:1:{j1}]", f"/lon[{i0}:1:{i1}]",
                                                                         f"/lev[0:1:{LEVELS - 1}]", "/time[0:1:7]"])
    return f"{BASE}{f}.dap.nc4?dap4.ce=" + urllib.parse.quote(c, safe="/:;")   # ';' must stay literal


def selftest():
    u = url("2022-03-05", 43.93, 5.71)
    u = urllib.parse.unquote(u)
    assert "MERRA2_400.inst3_3d_asm_Nv.20220305.nc4" in u and "/T[0:1:7][0:1:47][266:1:269][296:1:299];" in u, u
    d = {"site": np.array(["a", "a", "hohenpeissenberg", "b"]), "lat": np.array([10.0, 10.2, np.nan, np.nan], np.float32),
         "lon": np.array([204.0, 204.0, np.nan, np.nan], np.float32)}
    c = site_coords(d)
    assert set(c) == {"a", "hohenpeissenberg"} and abs(c["a"][1] + 156.0) < 1e-6, c
    print("fetch_d6l selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--years", nargs=2, type=int, default=[2019, 2023])
    ap.add_argument("--out", default="data/raw/merra2_d6l")
    ap.add_argument("--min-free-gb", type=float, default=32.0)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        return
    if a.years[1] > LAST_YEAR:
        sys.exit(f"years after {LAST_YEAR} are refused")
    tok = open(os.path.expanduser("~/.earthdata_token")).read().strip()
    c, todo = nights(a.lidar, a.years)
    print(f"{len(todo)} site-nights {a.years}, sites {sorted(c)}", flush=True)
    os.makedirs(a.out, exist_ok=True)
    for rnd in range(3):
        failed = []
        for i, (s, date) in enumerate(todo):
            dest = os.path.join(a.out, f"{s}_{date.replace('-', '')}.nc4")
            if os.path.exists(dest):
                continue
            if shutil.disk_usage(os.path.abspath(a.out)).free / 1e9 < a.min_free_gb:
                sys.exit("C: free space under the floor; stopping")
            la, lo = c[s]
            y, mo = int(date[:4]), int(date[5:7])
            ok = False
            for st in (stream(y, mo), 401):
                try:
                    if get(url(date, la, lo, st), tok, dest):
                        ok = True
                        break
                except Exception as e:                           # noqa: BLE001 - network errors retried in a later pass
                    print(f"  {s} {date} stream {st}: {type(e).__name__}", flush=True)
            if not ok:
                failed.append((s, date))
            if i % 50 == 0:
                print(f"  {i}/{len(todo)} {s} {date} {time.strftime('%H:%M')}", flush=True)
        print(f"round {rnd}: {len(failed)} failed", flush=True)
        if not failed:
            break
        todo = failed
        time.sleep(300)
    print("D6L done", flush=True)


if __name__ == "__main__":
    main()
