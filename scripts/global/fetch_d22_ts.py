"""V3 stage 2 D22 global (0pz): ERA5 hourly surface sensible heat flux (sshf) + boundary-layer height (blh) at all 7,483
store points, 1991-2023, from the CDS point time-series dataset (reanalysis-era5-single-levels-timeseries; nearest
0.25 deg grid point, one request per point, ~26 s and ~4.4 MB each).

    python scripts/global/fetch_d22_ts.py --test                   # selftest + one point into a temp folder
    python scripts/global/fetch_d22_ts.py [--out data/raw/era5_d22_ts] [--workers 4] [--min-free-gb 32]

Out: <out>/p{index:04d}.npz per store point (index into global_store.points()), sshf int16 code in 100 J/m2 (hourly
accumulation, downward positive, as ERA5 gives it; tempest/output/thermals.py sensible_heat_up converts), blh int16 in
m, plus the returned grid lat / lon; <out>/times.npz holds the shared hourly valid_time axis once. The download is
read into memory (no zip left on disk). Existing point files are skipped, so re-running resumes; failures are logged
and retried in up to 3 passes. Only 1991-2023 is requested (2024+ is scoring only). Needs ~/.cdsapirc.
"""
import argparse
import io
import os
import shutil
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

DATASET = "reanalysis-era5-single-levels-timeseries"
DATES = "1991-01-01/2023-12-31"
SSHF_STEP = 100.0          # J/m2 per code unit; int16 covers +-3.28e6 J/m2 (ERA5 hourly extremes ~ +-2e6)
N_HOURS = 289272           # 1991-01-01 00 .. 2023-12-31 23


def encode(sshf, blh):
    s = np.round(np.asarray(sshf, np.float64) / SSHF_STEP)
    b = np.round(np.asarray(blh, np.float64))
    if not (np.all(np.isfinite(s)) and np.all(np.isfinite(b))):
        raise ValueError("NaN in sshf / blh")
    if b.min() < 0 or b.max() > 32767 or np.abs(s).max() > 2**31 - 1:
        raise ValueError(f"out of range: sshf {np.abs(s).max()}, blh {b.min()}..{b.max()}")
    # V3 0s7: a few hot points pass +-3.28e6 J/m2 in one hour -> same step, int32 code (readers use astype(float))
    return s.astype(np.int16 if np.abs(s).max() <= 32767 else np.int32), b.astype(np.int16)


def parse(blob):
    """CDS answer (zip with one NetCDF, or a bare NetCDF) -> (valid_time, sshf, blh, lat, lon)."""
    import xarray as xr
    if blob[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            blob = z.read([n for n in z.namelist() if n.endswith(".nc")][0])
    with xr.open_dataset(io.BytesIO(blob)) as ds:
        return (ds["valid_time"].values.astype("datetime64[h]"), ds["sshf"].values, ds["blh"].values,
                float(ds["latitude"].values), float(ds["longitude"].values))


def fetch_point(client, idx, lat, lon, out):
    dest = os.path.join(out, f"p{idx:04d}.npz")
    if os.path.exists(dest):
        return "skip"
    r = client.retrieve(DATASET, {"variable": ["surface_sensible_heat_flux", "boundary_layer_height"],
                                  "location": {"longitude": float(lon), "latitude": float(lat)},
                                  "date": [DATES], "data_format": "netcdf"})
    resp = client.session.get(r.location, timeout=600)
    resp.raise_for_status()
    t, sshf, blh, glat, glon = parse(resp.content)
    if t.size != N_HOURS or str(t[0]) != "1991-01-01T00" or str(t[-1]) != "2023-12-31T23":
        raise ValueError(f"point {idx}: time axis {t.size} {t[0]}..{t[-1]}")
    if t.max() > np.datetime64("2023-12-31T23", "h"):
        raise ValueError("2024+ in the answer")
    tol_lon = 0.26 if abs(abs(lon) - 180.0) < 1e-6 else 0.13      # 0s7: CDS snaps the dateline cell to 179.75
    if abs(glat - lat) > 0.13 or abs(((glon - lon + 180) % 360) - 180) > tol_lon:
        raise ValueError(f"point {idx}: grid point {glat},{glon} is not the store cell {lat},{lon}")
    s, b = encode(sshf, blh)
    tp = os.path.join(out, "times.npz")
    if not os.path.exists(tp):
        np.savez(tp[:-4] + f".{idx}.part.npz", valid_time=t)
        os.replace(tp[:-4] + f".{idx}.part.npz", tp)
    part = dest[:-4] + ".part.npz"
    np.savez_compressed(part, sshf=s, blh=b, lat=glat, lon=glon, store_lat=lat, store_lon=lon, idx=idx,
                        code=np.array(["sshf J/m2 x 100 (hourly accum, down +)", "blh m"]))
    os.replace(part, dest)
    return "ok"


def _selftest():
    s, b = encode([-1.8e6, 0.0, 7.65e5], [9.5, 4852.2, 100.4])
    assert s.tolist() == [-18000, 0, 7650] and b.tolist() == [10, 4852, 100]
    s, _ = encode([3.7e6, -1.0e5], [1.0, 2.0])
    assert s.dtype == np.int32 and s.tolist() == [37000, -1000]
    assert encode([1.0], [1.0])[0].dtype == np.int16
    for bad in (([4e12], [1.0]), ([0.0], [-5.0]), ([np.nan], [1.0])):
        try:
            encode(*bad)
            raise AssertionError(bad)
        except ValueError:
            pass
    print("selftest ok", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/raw/era5_d22_ts")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--min-free-gb", type=float, default=32.0)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    _selftest()
    import cdsapi
    from tempest.geo import global_store as gs
    pts = gs.points()
    lat, lon = pts["lat"], pts["lon"]
    if a.test:
        tmp = tempfile.mkdtemp(prefix="d22_ts_test_")
        t0 = time.time()
        print(fetch_point(cdsapi.Client(quiet=True, progress=False), 0, lat[0], lon[0], tmp), f"{time.time() - t0:.0f} s", flush=True)
        with np.load(os.path.join(tmp, "p0000.npz")) as d:
            print({k: (d[k].shape, d[k].dtype) for k in d.files}, "blh mean", d["blh"].mean(), "size",
                  os.path.getsize(os.path.join(tmp, "p0000.npz")), "test dir", tmp, flush=True)
        return
    os.makedirs(a.out, exist_ok=True)
    todo = [i for i in range(len(lat)) if not os.path.exists(os.path.join(a.out, f"p{i:04d}.npz"))]
    print(f"{len(lat)} points, {len(todo)} to fetch, {a.workers} workers", flush=True)
    clients = [cdsapi.Client(quiet=True, progress=False) for _ in range(a.workers)]
    done = [0]

    def job(k_i):
        k, i = k_i
        if shutil.disk_usage(a.out).free / 1e9 < a.min_free_gb:
            return i, "disk"
        try:
            fetch_point(clients[k % a.workers], i, lat[i], lon[i], a.out)
        except Exception as e:                       # noqa: BLE001 - logged, retried in the next pass
            return i, f"{type(e).__name__}: {str(e)[:200]}"
        done[0] += 1
        if done[0] % 50 == 0:
            print(f"{done[0]} points done {time.strftime('%H:%M')}", flush=True)
        return i, None

    for rnd in range(3):
        with ThreadPoolExecutor(a.workers) as ex:
            res = list(ex.map(job, enumerate(todo)))
        if any(e == "disk" for _, e in res):
            sys.exit(f"stop: C: free under {a.min_free_gb} GB")
        failed = [(i, e) for i, e in res if e]
        for i, e in failed[:20]:
            print(f"pass {rnd}: point {i} failed: {e}", flush=True)
        if not failed:
            print(f"all points done {time.strftime('%H:%M')}", flush=True)
            return
        todo = [i for i, _ in failed]
        time.sleep(300)
    sys.exit(f"{len(todo)} points still missing after 3 passes")


if __name__ == "__main__":
    main()
