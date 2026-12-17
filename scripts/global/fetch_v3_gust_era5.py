"""V3-16d data (2026-12-15): hourly ERA5 10 m wind and 10 m gust (u10, v10, fg10) at the nearest 0.25 deg cell of every
global METAR site (data/raw/asos_global/stations.csv), 2016-2023 only (fit 2016-2021, DEV 2022-23; later hours of a
store chunk are dropped before they are kept). Source: Earthmover's public ERA5 icechunk store, group single/temporal
(time-chunked, 8736 h x 12 x 12 cells), so a site costs ~9 chunk reads per variable. Network ~10 GB, disk ~170 MB.
Purpose: refit the V3-16c censored global gust law on the MODEL wind (the input the global paths serve) instead of the
station wind (the W8c lesson: a law fitted on one wind and fed the other misstates the gust).

    PYTHONPATH=. .venv/Scripts/python -I -W ignore -u scripts/global/fetch_v3_gust_era5.py ROOT [--workers 4] [--max-sites N]

-> data/raw/era5_gust_sites/<site>.npz (time datetime64[h], u10, v10, fg10 float32, cell_lat, cell_lon). Skips files that
exist; writes .part then renames; 3 tries per site."""
import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

R = sys.argv[1]; os.chdir(R)
sys.path[:0] = [R]
import dask  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import xarray as xr  # noqa: E402

from tempest.ingest.fetch_earthmover import open_store  # noqa: E402

OUT = "data/raw/era5_gust_sites"
T0, T1 = np.datetime64("2016-01-01T00"), np.datetime64("2023-12-31T23")
VARS = ("u10", "v10", "fg10")


def cell(lat, lon):
    """Nearest 0.25 deg cell of the store (latitude 90 .. -90 descending, longitude 0 .. 359.75)."""
    i = int(np.clip(round((90.0 - lat) / 0.25), 0, 720))
    j = int(round((lon % 360.0) / 0.25)) % 1440
    return i, j, 90.0 - 0.25 * i, 0.25 * j if 0.25 * j <= 180 else 0.25 * j - 360.0


def one(ds, site, lat, lon):
    path = os.path.join(OUT, f"{site}.npz")
    if os.path.exists(path):
        return "skip"
    i, j, clat, clon = cell(lat, lon)
    for k in range(3):
        try:
            sub = ds[list(VARS)].isel(latitude=i, longitude=j).sel(valid_time=slice(T0, T1))
            vals = dask.compute(*[sub[v].data for v in VARS])
            t = sub.valid_time.values.astype("datetime64[h]")
            assert t[0] >= T0 and t[-1] <= T1
            tmp = path + ".part"
            with open(tmp, "wb") as f:
                np.savez(f, time=t, cell_lat=clat, cell_lon=clon, **{v: np.asarray(x, np.float32) for v, x in zip(VARS, vals)})
            os.replace(tmp, path)
            return "ok"
        except Exception as e:  # noqa: BLE001  (network: retry)
            print(f"  {site}: try {k + 1} failed: {type(e).__name__}: {e}", flush=True)
            time.sleep(10 * (k + 1))
    return "fail"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-sites", type=int, default=None)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    st = pd.read_csv("data/raw/asos_global/stations.csv")
    st = st[[os.path.isdir(os.path.join("data/raw/asos_global", s)) for s in st["id"]]].head(a.max_sites)
    ds = xr.open_zarr(open_store(), group="single/temporal", zarr_format=3, chunks={})
    t0 = time.time(); done = {"ok": 0, "skip": 0, "fail": 0}
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(one, ds, r.id, float(r.lat), float(r.lon)): r.id for r in st.itertuples()}
        for n, f in enumerate(futs, 1):
            done[f.result()] += 1
            if n % 10 == 0 or n == len(futs):
                print(f"  {n}/{len(futs)} sites {done} ({(time.time() - t0) / 60:.1f} min)", flush=True)
    print("done", done)


if __name__ == "__main__":
    main()
