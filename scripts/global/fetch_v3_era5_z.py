"""V3 stage 2 data (F1 18-80 km core): ERA5 geopotential z at 100 hPa (height anchor) and 1 hPa (check) on the SAME days,
times and grid as fetch_v3_era5_ml.py, so model-level T can be integrated hypsometrically upward from 100 hPa (the ml pull
has levels 1-62 only, no surface-up integration possible). reanalysis-era5-complete, levtype pl, param 129, GRIB.

    PYTHONPATH=. nice .venv/Scripts/python -u scripts/global/fetch_v3_era5_z.py [--years 1991 2023] [--step 5] [--grid 2.0]

One request per year -> data/raw/era5_ml_z/<yyyy>.grib (~10 MB per year). Years <= 2023 only. Skips existing files;
.part then rename; 3 tries.
"""
import argparse
import calendar
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdsapi

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "raw", "era5_ml_z")
LAST_YEAR = 2023


def dates_of(y, step):
    """the same day list as fetch_v3_era5_ml.py (every step-th day from the 1st of each month)."""
    return [f"{y}-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, calendar.monthrange(y, m)[1] + 1, step)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs=2, type=int, default=[1991, 2023])
    ap.add_argument("--step", type=int, default=5)
    ap.add_argument("--grid", type=float, default=2.0)
    a = ap.parse_args()
    if a.years[1] > LAST_YEAR:
        raise SystemExit(f"refused: years after {LAST_YEAR} are locked")
    os.makedirs(OUT, exist_ok=True)
    c = cdsapi.Client()
    for y in range(a.years[1], a.years[0] - 1, -1):
        dst = os.path.join(OUT, f"{y}.grib")
        if os.path.exists(dst):
            print(f"{y}: skip", flush=True); continue
        req = {"class": "ea", "expver": "1", "stream": "oper", "type": "an", "levtype": "pl", "levelist": "1/100",
               "param": "129", "date": "/".join(dates_of(y, a.step)), "time": "00:00:00/12:00:00",
               "grid": f"{a.grid}/{a.grid}"}
        msg = "FAILED"
        for k in range(3):
            try:
                t0 = time.time()
                c.retrieve("reanalysis-era5-complete", req, dst + ".part")
                os.replace(dst + ".part", dst)
                msg = f"{os.path.getsize(dst) / 2**20:.1f} MB in {time.time() - t0:.0f} s"; break
            except Exception as e:
                print(f"  try {k + 1} failed: {e}", flush=True); time.sleep(60)
        print(f"{y}: {msg}", flush=True)


if __name__ == "__main__":
    main()
