"""D30 + D25 (DATA_TO_GET.md, approved 2026-12-08): two small keyless Iowa Mesonet pulls, DEV years 2022-23 only.

    PYTHONPATH=. .venv/Scripts/python -W ignore -u scripts/global/fetch_d25_d30.py [--only d30|d25]

D30: every PIREP (CONUS, icing + turbulence fields) -> data/raw/pirep/<YYYY-MM>.csv, one request per month.
D25: METAR at the DEV launch sites that have no data/raw/asos_global station within 25 km: the nearest IEM *ASOS
     station within 25 km with an archive covering 2022-23 -> data/raw/asos_dev/<id>/<year>.csv (the asos_global layout,
     tempest.ingest.fetch_asos.fetch_year), list in data/raw/asos_dev/stations.csv (written once, reused).
Skips files that exist; writes .part then renames; 8 s between requests (IEM rate limit).
"""
import argparse
import csv
import os
import sys
import time
import urllib.request

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from ra77_asos_pairs import km   # noqa: E402
from tempest.ingest.fetch_asos import fetch_year   # noqa: E402
from tempest.ingest.fetch_asos_global import get_json   # noqa: E402

YEARS = (2022, 2023)
PIREP = "https://mesonet.agron.iastate.edu/cgi-bin/request/gis/pireps.py?sts={a}T00:00Z&ets={b}T00:00Z&fmt=csv"


def save(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".part", path)


def d30():
    for y in YEARS:
        for m in range(1, 13):
            path = os.path.join(ROOT, "data", "raw", "pirep", f"{y}-{m:02d}.csv")
            if os.path.exists(path):
                continue
            a, b = f"{y}-{m:02d}-01", (f"{y + 1}-01-01" if m == 12 else f"{y}-{m + 1:02d}-01")
            for k in range(6):
                try:
                    with urllib.request.urlopen(urllib.request.Request(PIREP.format(a=a, b=b), headers={"User-Agent": "tempest-data"}), timeout=600) as r:
                        text = r.read().decode("utf-8", errors="replace")
                    if text.startswith("VALID,"):
                        break
                    print(f"pirep {y}-{m:02d}: unexpected reply {text[:80]!r}", flush=True)
                except Exception as e:  # noqa: BLE001 - network hiccups are retried
                    print(f"pirep {y}-{m:02d}: {type(e).__name__}", flush=True)
                time.sleep(30 * (k + 1))
            else:
                print(f"pirep {y}-{m:02d}: gave up", flush=True); continue
            save(path, text)
            print(f"pirep {y}-{m:02d}: {text.count(chr(10)) - 1:,} reports", flush=True)
            time.sleep(8)


def dev_sites():
    import rebuild_bench as RB
    c, _, _, _ = RB.load()
    c = c[pd.to_datetime(c.time_utc).dt.year.isin(YEARS)]
    return c.groupby(["lat", "lon"]).size().reset_index(name="cases")


def pick_stations(sf):
    sites = dev_sites()
    have = pd.read_csv(os.path.join(ROOT, "data", "raw", "asos_global", "stations.csv"))
    cands = []
    for n in [d["id"] for d in get_json("api/1/networks.json")["data"] if d["id"].endswith("ASOS")]:
        try:
            feats = get_json(f"geojson/network/{n}.geojson")["features"]
        except Exception as e:  # noqa: BLE001
            print(f"{n}: {type(e).__name__}", flush=True); continue
        for f in feats:
            pr = f["properties"]
            if f.get("geometry") and (pr.get("archive_begin") or "9999") <= "2022-01-01" and (pr.get("archive_end") or "9999") >= "2023-12-31":
                lon, lat = f["geometry"]["coordinates"][:2]
                cands.append((f["id"], n, float(lat), float(lon)))
        time.sleep(1)
    cl, co = np.array([c[2] for c in cands]), np.array([c[3] for c in cands])
    rows = []
    for s in sites.itertuples():
        if (km(s.lat, s.lon, have.lat.to_numpy(), have.lon.to_numpy()) <= 25).any():
            continue   # already paired through asos_global
        d = km(s.lat, s.lon, cl, co)
        j = int(np.argmin(d))
        if d[j] <= 25:
            rows.append((cands[j][0], cands[j][1], cands[j][2], cands[j][3], round(float(d[j]), 1), s.cases))
    out = pd.DataFrame(rows, columns=["id", "network", "lat", "lon", "dist_km", "dev_cases"]).drop_duplicates("id")
    os.makedirs(os.path.dirname(sf), exist_ok=True)
    out.to_csv(sf + ".part", index=False)
    os.replace(sf + ".part", sf)
    print(f"{len(sites)} DEV sites; {len(out)} new stations within 25 km ({int(out.dev_cases.sum())} DEV cases)", flush=True)


def d25():
    out = os.path.join(ROOT, "data", "raw", "asos_dev")
    sf = os.path.join(out, "stations.csv")
    if not os.path.exists(sf):
        pick_stations(sf)
    for s in csv.DictReader(open(sf)):
        for y in YEARS:
            path = os.path.join(out, s["id"], f"{y}.csv")
            if os.path.exists(path):
                continue
            try:
                text = fetch_year(s["id"], y)
            except RuntimeError as e:
                print(e, flush=True); continue
            save(path, text)
            print(f"{s['id']} {y}: {text.count(chr(10)) - 1:,} reports", flush=True)
            time.sleep(8)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["d30", "d25"])
    a = ap.parse_args()
    if a.only != "d25":
        d30()
    if a.only != "d30":
        d25()
    print("fetch_d25_d30 done", flush=True)
