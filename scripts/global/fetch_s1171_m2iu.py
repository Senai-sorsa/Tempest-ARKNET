"""V3 s1.171 step 0 (2026-12-22): MERRA-2 monthly diurnal means on pressure levels (M2IUNPASM, instU_3d_asm_Np, 8 hours of day
per month), U and V only, 12 levels 10 .. 0.1 hPa (lev index 30..41), every 4th grid row / column (2 x 2.5 deg), 2016-2021.
For the 12 h tide above 34 km. About 10 MB a month, 72 files, about 0.7 GB.

    python scripts/global/fetch_s1171_m2iu.py --dry-run     # one month: dims, levels, size
    python scripts/global/fetch_s1171_m2iu.py [--out data/raw/merra2_m2iu_s1171] [--min-free-gb 15.5]

Earthdata Cloud OPeNDAP subset (tempest/ingest/fetch_merra2.get transport, ~/.earthdata_token, never printed). Never the full files.
One file per month, YYYYMM.nc4 (.part then rename; existing files are skipped, so re-running resumes). Years after 2021 are refused.
Stops before a new file when C: free space is under --min-free-gb.
"""
import argparse
import os
import shutil
import sys
import tempfile
import urllib.parse

from tempest.ingest.fetch_merra2 import get, stream

BASE = "https://opendap.earthdata.nasa.gov/collections/C1276812888-GES_DISC/granules/M2IUNPASM.5.12.4:"
VARS = ("U", "V")
LEV = (30, 41)        # 42 Np levels, index 30 = 10 hPa, 41 = 0.1 hPa
STRIDE = 4
YEARS = (2016, 2021)


def url(year, month, s=None):
    s = s or stream(year, month)
    f = f"MERRA2_{s}.instU_3d_asm_Np.{year:04d}{month:02d}.nc4"
    g = f"[0:{STRIDE}:360][0:{STRIDE}:575]"
    lv = f"[{LEV[0]}:1:{LEV[1]}]"
    c = ";".join([f"/{v}[0:1:7]{lv}{g}" for v in VARS] + [f"/lat[0:{STRIDE}:360]", f"/lon[0:{STRIDE}:575]", f"/lev{lv}", "/time[0:1:7]"])
    return f"{BASE}{f}.dap.nc4?dap4.ce=" + urllib.parse.quote(c, safe="/:;")


def fetch_month(year, month, token, out):
    if year > YEARS[1]:
        raise ValueError(f"{year}: years after {YEARS[1]} are refused")
    dest = os.path.join(out, f"{year:04d}{month:02d}.nc4")
    if os.path.exists(dest):
        return dest
    for s in (stream(year, month), 401):
        if get(url(year, month, s), token, dest):
            return dest
    raise FileNotFoundError(f"M2IUNPASM {year}-{month:02d}: not found under stream {stream(year, month)} or 401")


def free_gb():
    return shutil.disk_usage("C:/").free / 1e9


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/raw/merra2_m2iu_s1171")
    ap.add_argument("--min-free-gb", type=float, default=15.5)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    with open(os.path.expanduser("~/.earthdata_token")) as f:
        token = f.read().strip()
    if a.dry_run:
        import h5py
        d = tempfile.mkdtemp()
        p = fetch_month(2016, 1, token, d)
        n = h5py.File(p, "r")
        print({k: n[k].shape for k in n.keys()}, "lev", list(n["lev"][:]), flush=True)
        mb = os.path.getsize(p) / 1e6
        print(f"one month {mb:.1f} MB; 72 months ~ {72 * mb / 1e3:.2f} GB; C: free {free_gb():.1f} GB", flush=True)
        return
    os.makedirs(a.out, exist_ok=True)
    k = 0
    for y in range(YEARS[0], YEARS[1] + 1):
        for m in range(1, 13):
            if os.path.exists(os.path.join(a.out, f"{y:04d}{m:02d}.nc4")):
                continue
            if free_gb() < a.min_free_gb:
                print(f"STOP: C: free {free_gb():.1f} GB < {a.min_free_gb}", flush=True)
                sys.exit(2)
            fetch_month(y, m, token, a.out)
            k += 1
            print(f"{y}-{m:02d} ok ({k} new), C: free {free_gb():.1f} GB", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
