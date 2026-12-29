"""AmeriFlux BASE-BADM (raw half-hourly tower data, not gap-filled) for CC-BY-4.0 sites with data in or before 2018.

    python scripts/track1/download_ameriflux_le2018.py selftest
    python scripts/track1/download_ameriflux_le2018.py --smoke      2 sites, header check
    python scripts/track1/download_ameriflux_le2018.py              the rest (finished sites are skipped)

Same web service as amerifluxr::amf_download_base. A site is dropped when it is not on the CC-BY-4.0 list, is on the judge blocklist, or
is within 50 km of a judge anchor. The account in ~/.ameriflux_user goes to that service only and is never printed or saved.
The ZIPs hold ALL years of a site, also after 2018: read them through rows_le2018() only. Sites within
50 km of a locked holdout place are dropped too (configs/global_holdout.toml is only read).
"""
import csv
import io
import json
import os
import re
import shutil
import sys
import time
import zipfile

import requests, urllib3

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "scripts", "global"))
from check_lso_buffer import assert_lso_clean, filter_lso_clean  # noqa: E402
from fetch_open_pulls import allowed, anchors  # noqa: E402  every tall tower + the GHCNh judges: a superset of the 189

API = "https://amfcdn.lbl.gov/api/v1/"
UA = {"User-Agent": "tempest-fetch"}
OUT = "D:/tempest_data/ameriflux_ccby4_le2018"
WANT = ("WS", "WD", "TA", "USTAR", "H", "LE")
# TIMESTAMP is local standard time without DST; 12 h earlier than the year end keeps every row inside 2018 in UTC too
LAST = "201812311200"
MIN_FREE_GB = 15


def api(path):
    r = requests.get(API + path, headers=UA, timeout=60); r.raise_for_status()
    return r.json()


def sites():
    """[(id, lat, lon, first year, last year)] that pass licence, distance and year; the licence is checked on two lists."""
    ccby = {x[0] for x in api("site_availability/AmeriFlux/BIF/CCBY4.0")}
    years = {x["SITE_ID"]: x["publish_years"] for x in api("data_availability/AmeriFlux/BASE-BADM/CCBY4.0")}
    s = [(x["SITE_ID"], float(x["GRP_LOCATION"]["LOCATION_LAT"]), float(x["GRP_LOCATION"]["LOCATION_LONG"]))
         for x in api("site_display/AmeriFlux") if x["SITE_ID"] in ccby and x["GRP_LOCATION"].get("LOCATION_LAT")]
    n0 = len(s)
    s = [x for x in s if years.get(x[0]) and min(map(int, years[x[0]])) <= 2018]
    a, o = anchors()
    keep = filter_lso_clean([x[1] for x in s], [x[2] for x in s], a, o, 50.0, [x[0] for x in s]) & allowed([x[1] for x in s], [x[2] for x in s])
    print(f"{len(ccby)} CC-BY-4.0 sites, {n0} with a place, {len(s)} with BASE data <= 2018, "
          f"{len(s) - int(keep.sum())} dropped (anchor or holdout place <= 50 km, or blocklist), {int(keep.sum())} left")
    print("dropped:", " ".join(x[0] for x, k in zip(s, keep) if not k))
    s = [x for x, k in zip(s, keep) if k]
    assert_lso_clean([x[1] for x in s], [x[2] for x in s], a, o, 50.0, [x[0] for x in s])
    if any(x[0] not in ccby for x in s):
        raise SystemExit("ABORT: a site that is not CC-BY-4.0 is in the list")
    return [(*x, min(map(int, years[x[0]])), max(map(int, years[x[0]]))) for x in s]


def site_of(name):
    m = re.fullmatch(r"AMF_([A-Z]{2}-[A-Za-z0-9]{3})_BASE-BADM_[\w.-]+\.zip", name)
    return m and m.group(1)


def urls(ids):
    """{site: url} from the download service. Its reply and its links can hold the account, so only the status is ever shown."""
    with open(os.path.expanduser("~/.ameriflux_user"), encoding="utf-8-sig") as f:
        acc = dict(re.split(r"\s*[=:]\s*", ln.strip(), maxsplit=1) for ln in f if ln.strip())
    r = requests.post(API + "data_download", headers=UA, timeout=180, json={
        "user_id": acc["user_id"], "user_email": acc["user_email"], "data_product": "BASE-BADM", "data_policy": "CCBY4.0",
        "site_ids": ids, "intended_use": "Research - Land model/Earth system model",
        "description": "Atmospheric boundary-layer model development and validation, with CC-BY-4.0 attribution", "is_test": ""})
    if r.status_code != 200:
        raise SystemExit(f"download service answered HTTP {r.status_code}")
    got = {}
    for x in r.json().get("data_urls", []):
        s = site_of(x["url"].split("?")[0].rsplit("/", 1)[-1])
        if s not in ids:
            raise SystemExit("ABORT: the service returned a file that was not asked for")
        got[s] = x["url"]
    return got


def fetch(url):
    p = os.path.join(OUT, url.split("?")[0].rsplit("/", 1)[-1])
    for k in range(4):
        try:
            with requests.get(url, headers=UA, timeout=120, stream=True) as r:
                r.raise_for_status()
                with open(p + ".part", "wb") as f:
                    shutil.copyfileobj(r.raw, f, 1 << 20)
            if zipfile.ZipFile(p + ".part").testzip() is not None:
                raise OSError("damaged zip")
            os.replace(p + ".part", p)
            return p
        except (requests.RequestException, urllib3.exceptions.HTTPError, OSError, zipfile.BadZipFile) as e:
            err = type(e).__name__
            time.sleep(3 * 2 ** k)
    raise OSError(err)


def rows_le2018(path):
    """(header, row iterator) of the BASE table, cut at LAST. The only reader a training cache may use."""
    z = zipfile.ZipFile(path)
    n = [x for x in z.namelist() if re.search(r"_BASE_H[HR]_.*\.csv$", x)]
    if len(n) != 1:
        raise ValueError(f"{len(n)} BASE tables")
    t = csv.reader(x for x in io.TextIOWrapper(z.open(n[0]), encoding="utf-8-sig") if not x.startswith("#"))
    h = next(t); e = h.index("TIMESTAMP_END")
    return h, (r for r in t if r[e] <= LAST)


def selftest():
    b = io.BytesIO(); p = os.path.join(os.environ.get("TEMP", "."), "ameriflux_selftest.zip")
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("AMF_US-Xxx_BASE_HH_1-5.csv", "# Site: US-Xxx\n# Version: 1-5\nTIMESTAMP_START,TIMESTAMP_END,WS\n"
                   "201812311130,201812311200,1\n201812311200,201812311230,2\n202401010000,202401010030,3\n")
    with open(p, "wb") as f:
        f.write(b.getvalue())
    h, r = rows_le2018(p); assert [x[2] for x in r] == ["1"] and h[2] == "WS"
    assert site_of("AMF_US-Ha1_BASE-BADM_22-5.zip") == "US-Ha1" and not site_of("AMF_US-Ha1_FLUXNET_FULLSET_1991_2020.zip")
    assert list(filter_lso_clean([40.0, 40.0, 0.0], [-100.0, -90.0, 0.0], [40.1], [-100.0], 50.0, ["US-Aaa", "US-Bbb", "US-PFa"])) == [False, True, False]
    print("selftest ok")


def main():
    if "selftest" in sys.argv:
        return selftest()
    os.makedirs(OUT, exist_ok=True)
    s = sites()
    with open(os.path.join(OUT, "sites.json"), "w", encoding="utf-8") as f:
        json.dump([dict(zip(("site", "lat", "lon", "first_year", "last_year"), x), licence="CC-BY-4.0") for x in s], f, indent=0)
    have = {site_of(n) for n in os.listdir(OUT)}
    todo = [x[0] for x in s if x[0] not in have]
    if "--smoke" in sys.argv:
        todo = todo[:2]
    bad, t0 = [], time.time()
    for i in range(0, len(todo), 20):
        if shutil.disk_usage(OUT).free / 1e9 < MIN_FREE_GB:
            raise SystemExit(f"STOP: under {MIN_FREE_GB} GB free on D:")
        ids = todo[i:i + 20]; got = urls(ids)
        for x in ids:
            try:
                p = fetch(got[x])
            except (OSError, KeyError) as e:
                bad.append(x); print(x, "FAILED", "no file offered" if isinstance(e, KeyError) else e, flush=True); continue
            if "--smoke" in sys.argv:
                h, r = rows_le2018(p); r = list(r)
                print(os.path.basename(p), f"{os.path.getsize(p) / 1e6:.1f} MB,", len(r), "rows,", r[0][0] if r else "-", "to", r[-1][1] if r else "-")
                for v in WANT:
                    c = [j for j, n in enumerate(h) if re.fullmatch(v + r"(_\d+)*", n)]
                    q = sorted(float(y[c[0]]) for y in r if float(y[c[0]]) > -9000) if c else []
                    print("  ", v, [h[j] for j in c], f"n {len(q)}, p1 {q[len(q) // 100]}, median {q[len(q) // 2]}, p99 {q[len(q) * 99 // 100]}" if q else "no values")
        print(f"{min(i + 20, len(todo))} of {len(todo)}, failed {len(bad)}, {time.time() - t0:.0f} s, D: {shutil.disk_usage(OUT).free / 1e9:.0f} GB free", flush=True)
    print("DONE", len(todo) - len(bad), "new, failed", bad)


if __name__ == "__main__":
    main()
