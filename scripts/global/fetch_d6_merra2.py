"""V3 stage 2 D6 (0px): MERRA-2 model levels (M2I3NVASM, inst3_3d_asm_Nv, 72 levels to 0.01 hPa, ~80 km), global and
subsampled like the other V3 pulls, for the 18-80 km layer of the V3 4D model.

    python scripts/global/fetch_d6_merra2.py --dry-run          # one 2023 day into a temp folder: variables, top, size, full-run estimate
    python scripts/global/fetch_d6_merra2.py [--out data/raw/merra2_d6] [--years 1991 2023] [--min-free-gb 32]

Server-side Earthdata Cloud OPeNDAP subset (tempest/ingest/fetch_merra2.py transport and stream rules): variables T, U, V,
H (mid-layer height), PL, O3, QV; model levels 1..LEVELS (top down; 48 reach ~ 200 hPa, so the pull overlaps the
ERA5 store above 12 km); 00Z and 12Z; days 1, 11 and 21 of each month; every STRIDE-th grid row / column (4 -> 2 x
2.5 deg). One file per day, data/raw/merra2_d6/YYYYMMDD.nc4 (.part then rename; existing files are skipped, so
re-running resumes). Years after 2023 are refused (2024+ is scoring only). Stops before a new file when C: free space
is under --min-free-gb. Token: ~/.earthdata_token (never printed, never in the repo).
"""
import argparse
import os
import shutil
import sys
import tempfile
import time
import urllib.parse

from tempest.ingest.fetch_merra2 import BASE, DAYS, TIMES, get, stream

VARS = ("T", "U", "V", "H", "PL", "O3", "QV")
LEVELS = 48
STRIDE = 4
LAST_YEAR = 2023


def url(year, month, day, s=None, levels=LEVELS, stride=STRIDE):
    s = s or stream(year, month)
    f = f"MERRA2_{s}.inst3_3d_asm_Nv.{year:04d}{month:02d}{day:02d}.nc4"
    t = f"[{TIMES[0]}:{TIMES[1] - TIMES[0]}:{TIMES[1]}]"
    g = f"[0:{stride}:360][0:{stride}:575]"
    c = ";".join([f"/{v}{t}[0:1:{levels - 1}]{g}" for v in VARS] + [f"/lat[0:{stride}:360]", f"/lon[0:{stride}:575]", f"/lev[0:1:{levels - 1}]", f"/time{t}"])
    return f"{BASE}{f}.dap.nc4?dap4.ce=" + urllib.parse.quote(c, safe="/:;")


def fetch_day(year, month, day, token, out):
    if year > LAST_YEAR:
        raise ValueError(f"{year}: years after {LAST_YEAR} are refused")
    dest = os.path.join(out, f"{year:04d}{month:02d}{day:02d}.nc4")
    if os.path.exists(dest):
        return dest
    for s in (stream(year, month), 401):
        if get(url(year, month, day, s), token, dest):
            return dest
    raise FileNotFoundError(f"MERRA-2 {year}-{month:02d}-{day:02d}: not found under stream {stream(year, month)} or 401")


def _selftest():
    u = url(2023, 1, 1)
    assert "MERRA2_400.inst3_3d_asm_Nv.20230101.nc4.dap.nc4?dap4.ce=" in u and "%3B" not in u
    assert "/O3%5B0:4:4%5D%5B0:1:47%5D%5B0:4:360%5D%5B0:4:575%5D;" in u, u
    try:
        fetch_day(2024, 1, 1, "x", ".")
        raise AssertionError("2024 must be refused")
    except ValueError:
        pass
    print("selftest ok", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/raw/merra2_d6")
    ap.add_argument("--years", type=int, nargs=2, default=(1991, LAST_YEAR))
    ap.add_argument("--min-free-gb", type=float, default=32.0)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    _selftest()
    if a.years[1] > LAST_YEAR:
        sys.exit(f"years after {LAST_YEAR} are refused")
    token = open(os.path.expanduser("~/.earthdata_token"), encoding="utf-8").read().strip()
    if a.dry_run:
        import numpy as np
        import xarray as xr
        tmp = tempfile.mkdtemp(prefix="merra2_d6_dry_")
        t0 = time.time()
        p = fetch_day(2023, 1, 1, token, tmp)
        dt, size = time.time() - t0, os.path.getsize(p)
        with xr.open_dataset(p) as ds:
            print(ds, flush=True)
            h = ds["H"].values
            print(f"mid-layer height {np.nanmin(h) / 1000:.1f}-{np.nanmax(h) / 1000:.1f} km; levels {ds.sizes.get('lev')}, times {ds.sizes.get('time')}, grid {ds.sizes.get('lat')} x {ds.sizes.get('lon')}")
        n = (a.years[1] - a.years[0] + 1) * 12 * len(DAYS)
        print(f"one day: {size / 1e6:.2f} MB in {dt:.1f} s; full run {n} days: about {n * size / 1e9:.1f} GB, {n * dt / 3600:.1f} h at this speed")
        print(f"dry-run file: {p}")
        return
    os.makedirs(a.out, exist_ok=True)
    todo = [(y, m, d) for y in range(a.years[0], a.years[1] + 1) for m in range(1, 13) for d in DAYS]
    for rnd in range(3):                # a day that keeps failing (timeouts, resets) is retried in a later pass, not fatal
        failed = []
        for y, m, d in todo:
            if not os.path.exists(os.path.join(a.out, f"{y:04d}{m:02d}{d:02d}.nc4")) and shutil.disk_usage(a.out).free / 1e9 < a.min_free_gb:
                sys.exit(f"stop: C: free under {a.min_free_gb} GB")
            try:
                fetch_day(y, m, d, token, a.out)
            except Exception as e:      # noqa: BLE001 - logged and retried below
                print(f"pass {rnd}: {y}-{m:02d}-{d:02d} failed: {type(e).__name__}: {e}", flush=True)
                failed.append((y, m, d))
            if m == 12 and d == DAYS[-1]:
                print(f"{y} done {time.strftime('%H:%M')}", flush=True)
        if not failed:
            print("all days done", flush=True)
            return
        todo = failed
        time.sleep(300)
    sys.exit(f"{len(todo)} days still missing after 3 passes: {todo[:10]}")


if __name__ == "__main__":
    main()
