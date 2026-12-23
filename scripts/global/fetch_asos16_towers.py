"""Downloads for the upper-level session (2026-12-23), no login, no 2024+ data, nothing unpacked:
  asos    METAR 2016-2021 for the stations of data/raw/asos_dev/stations.csv, same source and layout
          (tempest.ingest.fetch_asos.fetch_year) -> data/raw/asos_dev_2016_21/<id>/<year>.csv
  towers  Tall Tower Dataset (B2SHARE record xbkt7-21v71, CC BY-NC, keep out of the repo): 0-INDEX_public.csv,
          karlsruhe.zip, lindenberg.zip -> data/raw/tall_towers/ ; stops if the record asks for a login
Existing files are kept (resume). C: must keep 15 GB free after each file.
  python scripts/global/fetch_asos16_towers.py [asos|towers|both]
"""
import csv, json, os, shutil, sys, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [ROOT]
from tempest.ingest.fetch_asos import fetch_year   # noqa: E402

YEARS = range(2016, 2022)
REC = "https://b2share.eudat.eu/api/records/xbkt7-21v71"
TOWER_FILES = ("0-INDEX_public.csv", "karlsruhe.zip", "lindenberg.zip")
UA = {"User-Agent": "tempest-fetch"}


def _free_ok(extra=0):
    return shutil.disk_usage(ROOT).free - extra >= 15e9


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def asos():
    out = os.path.join(ROOT, "data", "raw", "asos_dev_2016_21")
    for s in csv.DictReader(open(os.path.join(ROOT, "data", "raw", "asos_dev", "stations.csv"))):
        for y in YEARS:
            path = os.path.join(out, s["id"], f"{y}.csv")
            if os.path.exists(path):
                continue
            if not _free_ok(50e6):
                raise SystemExit("stop: C: would fall below 15 GB free")
            try:
                text = fetch_year(s["id"], y)
            except RuntimeError as e:
                print(e, flush=True); continue
            _save(path, text.encode("utf-8")); print(f"{s['id']} {y}: {text.count(chr(10)) - 1:,} reports", flush=True)
            time.sleep(8)


def towers():
    out = os.path.join(ROOT, "data", "raw", "tall_towers")
    with urllib.request.urlopen(urllib.request.Request(REC + "/files", headers=UA), timeout=120) as r:
        ent = {e["key"]: e for e in json.load(r).get("entries", [])}
    for k in TOWER_FILES:
        path = os.path.join(out, k)
        if os.path.exists(path):
            print("have", k, flush=True); continue
        if k not in ent:
            print("not in record:", k, "keys like", sorted(ent)[:5], flush=True); continue
        size = ent[k].get("size", 0)
        if not _free_ok(size):
            raise SystemExit(f"stop: {k} would leave C: below 15 GB free")
        url = ent[k].get("links", {}).get("content", f"{REC}/files/{k}/content")
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r:
                ct = r.headers.get("Content-Type", ""); data = r.read()
        except urllib.error.HTTPError as e:
            raise SystemExit(f"stop: {k} HTTP {e.code} (login asked?)")
        if "text/html" in ct or (size and len(data) != size):
            raise SystemExit(f"stop: {k} gave {ct} {len(data)} bytes (expected {size}); login page?")
        _save(path, data); print(f"{k}: {len(data):,} bytes", flush=True)


if __name__ == "__main__":
    w = (sys.argv[1:] or ["both"])[0]
    if w in ("towers", "both"):
        towers()
    if w in ("asos", "both"):
        asos()
    print("fetch_asos16_towers done", flush=True)
