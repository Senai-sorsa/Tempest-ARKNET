"""D22 (DATA_TO_GET.md): ERA5 hourly surface sensible heat flux (sshf) for the 6 era5_g2 boxes, 1991-2023, from the Copernicus CDS.

    PYTHONPATH=. .venv/Scripts/python -W ignore -u scripts/global/fetch_d22_sshf.py [--boxes lamont ...] [--years 1991 2023] [--workers 3]

Feeds GX22 / T14 thermals (tempest/output/thermals.py: sensible_heat_up turns the hourly accumulated J/m2, downward
positive, into upward W/m2). One request per box and year (8760 fields on a 9 x 9 grid, ~3 MB NetCDF) -> data/raw/era5_sshf/<box>/<year>.nc.
Box extents come from configs/region_g2_<box>.toml (the same 0.25 deg grid as data/raw/era5_g2_<box>). Needs ~/.cdsapirc and
the ERA5 single-levels licence accepted on the CDS site. Skips files that exist; writes .part then renames; 3 tries per request.
"""
import argparse
import os
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor

import cdsapi

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOXES = ["lamont", "canaveral", "fairbanks", "hilo", "saltlake", "vandenberg"]


def area(box):
    r = tomllib.load(open(os.path.join(ROOT, "configs", f"region_g2_{box}.toml"), "rb"))
    return [r["lat_north"], r["lon_west"], r["lat_south"], r["lon_east"]]


def one(job):
    box, year = job
    path = os.path.join(ROOT, "data", "raw", "era5_sshf", box, f"{year}.nc")
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = {"product_type": ["reanalysis"], "variable": ["surface_sensible_heat_flux"], "year": [str(year)],
           "month": [f"{m:02d}" for m in range(1, 13)], "day": [f"{d:02d}" for d in range(1, 32)],
           "time": [f"{h:02d}:00" for h in range(24)], "area": area(box), "grid": [0.25, 0.25],
           "data_format": "netcdf", "download_format": "unarchived"}
    for k in range(3):
        try:
            cdsapi.Client(quiet=True, progress=False).retrieve("reanalysis-era5-single-levels", req, path + ".part")
            os.replace(path + ".part", path)
            print(f"{box} {year}: {os.path.getsize(path) / 1e6:.1f} MB", flush=True)
            return
        except Exception as e:  # noqa: BLE001 - CDS queue / network errors are retried
            print(f"{box} {year}: try {k + 1} {type(e).__name__}: {str(e)[:200]}", flush=True)
            time.sleep(120 * (k + 1))
    print(f"{box} {year}: gave up", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--boxes", nargs="+", default=BOXES, choices=BOXES)
    ap.add_argument("--years", nargs=2, type=int, default=[1991, 2023])
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    assert a.years[1] <= 2023, "DEV years at most (2024-26 are selection / test)"
    jobs = [(b, y) for y in range(a.years[1], a.years[0] - 1, -1) for b in a.boxes]   # newest first: 2022-23 judge years land early
    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(one, jobs))
    print("fetch_d22_sshf done", flush=True)
