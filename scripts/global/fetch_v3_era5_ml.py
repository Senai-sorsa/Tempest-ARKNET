"""V3 stage 2 data (F1 18-80 km core): ERA5 model levels above ~16 km from the CDS (reanalysis-era5-complete, MARS tape).

    PYTHONPATH=. nice .venv/Scripts/python -u scripts/global/fetch_v3_era5_ml.py --test
    PYTHONPATH=. nice .venv/Scripts/python -u scripts/global/fetch_v3_era5_ml.py [--years 1991 2023] [--step 5] [--grid 2.0]

What: t, u, v on model levels 1-62 (0.01 hPa ~ 80 km down to ~110 hPa ~ 15.5 km; level 60 = 98 hPa, level 83 would be
297 hPa), overlapping the 18 km top of the current model, and lnsp (level 1), 00 and 12 UTC, every <step>-th day, on a
<grid> deg global grid, GRIB. ~12 MB per day at 2 deg; step 5 over 1991-2023 ~29 GB. One request per month -> data/raw/era5_ml/<yyyy>/<yyyy-mm>.grib. Years are fit (<= 2021) and DEV (2022-23) only:
anything after 2023 is refused. Skips files that exist; writes .part then renames; 3 tries per request.
Opt-in (defaults unchanged): --params / --out pull other model-level fields into another folder, for example the V3 w + O3
companion: --params 135/203 --out data/raw/era5_ml_wo3 --step 10 (omega Pa/s and ozone mass mixing ratio, no lnsp: the
pilot's lnsp on the same days gives the pressures); --min-free-gb stops before a request when C: has less free space.
--test pulls one day (2021-01-01, both times) to data/raw/era5_ml/test_2021-01-01.grib and prints size and time.
"""
import argparse
import calendar
import os
import shutil
import time

import cdsapi

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "raw", "era5_ml")
LAST_YEAR = 2023


PARAMS = "130/131/132/152"


def request(dates, grid, params=PARAMS):
    return {"class": "ea", "expver": "1", "stream": "oper", "type": "an", "levtype": "ml",
            "levelist": "1/to/62", "param": params, "date": "/".join(dates),
            "time": "00:00:00/12:00:00", "grid": f"{grid}/{grid}"}


def get(c, dates, grid, dst, params=PARAMS):
    if os.path.exists(dst):
        return "skip"
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for k in range(3):
        try:
            t0 = time.time()
            c.retrieve("reanalysis-era5-complete", request(dates, grid, params), dst + ".part")
            os.replace(dst + ".part", dst)
            return f"{os.path.getsize(dst) / 2**20:.1f} MB in {time.time() - t0:.0f} s"
        except Exception as e:
            print(f"  try {k + 1} failed: {e}", flush=True)
            time.sleep(60)
    return "FAILED"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--years", nargs=2, type=int, default=[1991, 2023])
    ap.add_argument("--step", type=int, default=5)
    ap.add_argument("--grid", type=float, default=2.0)
    ap.add_argument("--params", default=PARAMS, help="MARS param ids, '/'-separated")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--min-free-gb", type=float, default=0.0)
    a = ap.parse_args()
    if a.years[1] > LAST_YEAR:
        raise SystemExit(f"refused: years after {LAST_YEAR} are locked")
    c = cdsapi.Client()
    if a.test:
        print("test:", get(c, ["2021-01-01"], a.grid, os.path.join(OUT, "test_2021-01-01.grib")), flush=True)
        return
    for y in range(a.years[1], a.years[0] - 1, -1):          # newest first: DEV 2022-23, then the fit years
        for m in range(1, 13):
            nd = calendar.monthrange(y, m)[1]
            dates = [f"{y}-{m:02d}-{d:02d}" for d in range(1, nd + 1, a.step)]
            dst = os.path.join(a.out, str(y), f"{y}-{m:02d}.grib")
            free = shutil.disk_usage(a.out if os.path.exists(a.out) else ROOT).free / 2**30
            if a.min_free_gb and free < a.min_free_gb and not os.path.exists(dst):
                raise SystemExit(f"stopped: {free:.1f} GB free < --min-free-gb {a.min_free_gb}")
            print(f"{y}-{m:02d}: {get(c, dates, a.grid, dst, a.params)}", flush=True)


if __name__ == "__main__":
    main()
