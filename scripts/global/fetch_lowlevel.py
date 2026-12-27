"""Low-level truth and surface data (rows mr.18, mr.44, mr.47; rulings D-11, D-14, D-20). Downloads only, resumable.

    python scripts/global/fetch_lowlevel.py towers     Tall Tower Dataset, B2SHARE xbkt7-21v71, CC BY-NC 4.0: JUDGE ONLY, no fitted number
    python scripts/global/fetch_lowlevel.py lc100      CGLS-LC100 v3.0.1, epoch 2018, class map, CC BY 4.0
    python scripts/global/fetch_lowlevel.py fsr        ERA5 forecast surface roughness, monthly means 2014-18 (Copernicus licence)
    python scripts/global/fetch_lowlevel.py select     choose GHCNh stations -> data/raw/ghcnh/stations.csv (size known before any fetch)
    python scripts/global/fetch_lowlevel.py ghcnh      GHCNh v1 by station and year, 2006-21, CC0 1.0

HadISD is not used: Non-Commercial Government Licence (read 2026-12-25). Every step keeps FLOOR bytes free on the disk, never asks for a
year after 2021 and leaves out places inside the locked holdout zones (tempest.geo.holdout.locked_mask).
"""
import concurrent.futures as cf
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request

import numpy as np

ROOT = os.path.abspath(os.environ.get("LL_ROOT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAW = os.path.join(ROOT, "data", "raw")
UA = {"User-Agent": "tempest-fetch"}
FLOOR, YEARS, CAP = 16e9, range(2006, 2022), 3.8e9
TOWER = "https://b2share.eudat.eu/api/records/xbkt7-21v71"
LC = ("https://zenodo.org/api/records/3518038/files/PROBAV_LC100_global_v3.0.1_2018-conso_Discrete-Classification-map_EPSG-4326.tif/content",
      1710.2e6, "1ec745be2c33599f74f8cf3920489a75")
GH = "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/"


def fetch(url, path, size=0, md5="", tries=4):
    """Stream url to path through path.part; check free disk, size and md5. True when a file was written."""
    if os.path.exists(path):
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for k in range(tries):
        if shutil.disk_usage(ROOT).free - size < FLOOR:
            raise SystemExit(f"stop: {os.path.basename(path)} would leave under {FLOOR / 1e9:.0f} GB free")
        try:
            h, n, tmp = hashlib.md5(), 0, path + ".part"
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(tmp, "wb") as f:
                while b := r.read(1 << 20):
                    f.write(b); h.update(b); n += len(b)
            if (size and abs(n - size) > .001 * size + 1) or (md5 and h.hexdigest() != md5):
                raise OSError(f"{n} bytes, expected {size:.0f}, or md5 differs")
            os.replace(tmp, path)
            return True
        except OSError as e:
            if k == tries - 1:
                print("FAILED", os.path.basename(path), str(e)[:150], flush=True); return None
            time.sleep(5 * 2 ** k)


def _open_zone(lat, lon):
    sys.path.insert(0, ROOT)
    from tempest.geo.holdout import locked_mask
    return ~locked_mask(np.asarray(lat, float), np.asarray(lon, float))


def towers():
    out = os.path.join(RAW, "tall_towers")
    with urllib.request.urlopen(urllib.request.Request(TOWER + "/files", headers=UA), timeout=120) as r:
        ent = {e["key"]: e for e in json.load(r)["entries"]}
    rows = list(csv.DictReader(open(os.path.join(out, "0-INDEX_public.csv"), encoding="utf-8-sig", errors="replace")))
    ok = _open_zone([r["Latitude"] for r in rows], [r["Longitude"] for r in rows])
    def key(s):   # the index writes "M1 La Rumorosa", the file is m01.zip
        m = re.match(r"M(\d) ", s)
        return f"m0{m[1]}" if m else re.sub(r"[^a-z0-9]", "", s.lower())
    locked = {key(r["Name"]) for r, o in zip(rows, ok) if not o}
    known = {key(r["Name"]) for r in rows}
    n = 0
    for k in sorted(ent):
        if not k.endswith(".zip"):
            continue
        s = key(k[:-4])
        if s in locked or s not in known:
            print("skipped", k, "holdout zone" if s in locked else "place not in the index", flush=True); continue
        n += bool(fetch(ent[k]["links"].get("content", f"{TOWER}/files/{k}/content"), os.path.join(out, k), ent[k]["size"], ent[k].get("checksum", "").replace("md5:", "")))
    print("towers done, new files", n, flush=True)


def lc100():
    print("lc100", fetch(LC[0], os.path.join(RAW, "cgls_lc100", "lc100_v301_2018_class.tif"), LC[1], LC[2]), flush=True)


def fsr():
    import cdsapi
    p = os.path.join(RAW, "era5_fsr", "fsr_monthly_2014_2018.nc")
    if os.path.exists(p):
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    cdsapi.Client(quiet=True).retrieve("reanalysis-era5-single-levels-monthly-means", {
        "product_type": ["monthly_averaged_reanalysis"], "variable": ["forecast_surface_roughness"], "year": [str(y) for y in range(2014, 2019)],
        "month": [f"{m:02d}" for m in range(1, 13)], "time": ["00:00"], "data_format": "netcdf", "download_format": "unarchived"}, p + ".part")
    os.replace(p + ".part", p); print("fsr", os.path.getsize(p), flush=True)


def _ls(prefix):
    tok, out = None, {}
    while True:
        q = {"list-type": 2, "prefix": prefix, "max-keys": 1000}
        if tok:
            q["continuation-token"] = tok
        s = urllib.request.urlopen(urllib.request.Request(GH + "?" + urllib.parse.urlencode(q), headers=UA), timeout=60).read().decode()
        out |= {k: int(z) for k, z in re.findall(r"<Key>([^<]*)</Key>.*?<Size>(\d+)</Size>", s)}
        m = re.search(r"<NextContinuationToken>([^<]*)<", s)
        if not m:
            return out
        tok = m.group(1)


def select():
    """Airport / WMO stations reporting about hourly in every year; farthest-point order for even cover, until CAP bytes."""
    out = os.path.join(RAW, "ghcnh"); os.makedirs(out, exist_ok=True)
    fetch(GH + "hourly/doc/ghcnh-station-list.csv", os.path.join(out, "ghcnh-station-list.csv"))
    with cf.ThreadPoolExecutor(8) as ex:
        lst = dict(zip(YEARS, ex.map(lambda y: _ls(f"hourly/access/by-year/{y}/parquet/"), YEARS)))
    size = {}
    for y, d in lst.items():
        for k, z in d.items():
            size.setdefault(k.split("GHCNh_")[1].rsplit("_", 1)[0], {})[y] = z
    st = {r["GHCN_ID"]: r for r in csv.DictReader(open(os.path.join(out, "ghcnh-station-list.csv"), encoding="utf-8-sig"))}
    good = [s for s, d in size.items() if s in st and len(d) == len(YEARS) and min(d.values()) > 120e3 and max(d.values()) < 1.2e6
            and (st[s].get("ICAO", "").strip() or st[s].get("WMO_ID", "").strip())]
    lat, lon = np.array([(float(st[s]["LATITUDE"]), float(st[s]["LONGITUDE"])) for s in good]).T
    ok = _open_zone(lat, lon); good = [s for s, o in zip(good, ok) if o]; lat, lon = lat[ok], lon[ok]
    a, b = np.radians(lat), np.radians(lon); X = np.c_[np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)]
    far, i, tot, pick = np.full(len(good), 9.), 0, 0, []
    while far.max() > 0:
        z = sum(size[good[i]].values())
        if tot + z > CAP:
            break
        tot += z; pick.append(i); far = np.minimum(far, np.linalg.norm(X - X[i], axis=1)); i = int(far.argmax())
    with open(os.path.join(out, "stations.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["id", "lat", "lon", "elev", "icao", "wmo", "bytes", "role"])
        for s in (good[i] for i in pick):    # one in five is never trained on: judge stations, by a fixed hash
            r = st[s]; role = "judge" if int(hashlib.md5(s.encode()).hexdigest(), 16) % 5 == 0 else "fit"
            w.writerow([s, r["LATITUDE"], r["LONGITUDE"], r.get("ELEVATION", ""), r.get("ICAO", "").strip(), r.get("WMO_ID", "").strip(), sum(size[s].values()), role])
    print(f"{len(good)} usable, {(~ok).sum()} in holdout zones left out, {len(pick)} chosen, {tot / 1e9:.2f} GB, spacing {np.degrees(far.max()):.1f} deg", flush=True)


def ghcnh():
    out = os.path.join(RAW, "ghcnh"); st = list(csv.DictReader(open(os.path.join(out, "stations.csv"), encoding="utf-8")))
    jobs = [(s["id"], y) for y in sorted(YEARS, reverse=True) for s in st]
    assert max(YEARS) <= 2021

    def one(j):
        s, y = j
        return fetch(f"{GH}hourly/access/by-year/{y}/parquet/GHCNh_{s}_{y}.parquet", os.path.join(out, str(y), f"{s}.parquet"))
    n = bad = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for k, r in enumerate(ex.map(one, jobs)):
            n += r is True; bad += r is None
            if k % 500 == 499:
                print(k + 1, "of", len(jobs), "new", n, "failed", bad, flush=True)
    print("ghcnh done", len(jobs), "new", n, "failed", bad, flush=True)
    sys.exit(bad > 0)


if __name__ == "__main__":
    {f.__name__: f for f in (towers, lc100, fsr, select, ghcnh)}[sys.argv[1]]()
