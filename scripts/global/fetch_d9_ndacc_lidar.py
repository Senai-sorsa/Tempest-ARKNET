"""V3 stage 2 data D9: NDACC ground-based lidar archives (temperature 30-80 km truth, plus the ozone / aerosol files the
same directories hold) in NASA Ames text format, from the public NASA LaRC NDACC mirror.

    PYTHONPATH=. nice .venv/Scripts/python -I -u scripts/global/fetch_d9_ndacc_lidar.py [--test]

Sites: Table Mountain CA, Mauna Loa HI, Hohenpeissenberg, Observatoire de Haute-Provence, Lauder (DATA_TO_GET D9).
Source: https://www-air.larc.nasa.gov/pub/NDACC/PUBLIC/stations/<site>/ames/lidar/ (the HDF4 copies need pyhdf, the
Ames text copies need nothing). Each file is a monthly-ish archive (30-150 KB).
Lock: a file is kept only if the start date in its Ames header (line 1) is in 2023 or earlier; a file that starts later
is never written to disk (its name goes to the manifest as 'locked'). The parser must still drop profiles after 2023 in
a file that starts in 2023 and runs past the year end.
Out: data/raw/dl_ndacc_lidar/<site>/<file>, manifest.tsv (site, file, bytes, start date, kept|locked|failed).
Resumes: files already on disk are skipped. One request at a time, 0.2 s apart.
"""
import argparse
import os
import re
import socket
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "raw", "dl_ndacc_lidar")
BASE = "https://www-air.larc.nasa.gov/pub/NDACC/PUBLIC/stations/"
SITES = ["table.mountain.ca", "mauna.loa.hi", "hohenpeissenberg", "haute.provence", "lauder"]
LAST_YEAR = 2023
_GAI = socket.getaddrinfo
socket.getaddrinfo = lambda h, p, f=0, *a, **k: _GAI(h, p, socket.AF_INET, *a, **k)  # IPv4 only: the IPv6 route stalls ~21 s
_DATE = re.compile(r"(\d{2})-([A-Za-z]{3})-(\d{4})")


def start_year(head):
    """Start year from Ames header line 1 (first 'dd-Mon-yyyy' on the line); None if there is none."""
    m = _DATE.search(head.split("\n", 1)[0])
    return int(m.group(3)) if m else None


def get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-fetch"}), timeout=120) as r:
                return r.read()
        except Exception as e:
            if k == tries - 1:
                raise
            print(f"  retry {url}: {e}", flush=True)
            time.sleep(30)


def listing(site):
    html = get(BASE + site + "/ames/lidar/").decode("latin-1")
    return sorted(set(re.findall(r'href="([^"?/:]+\.[A-Za-z0-9]{3})"', html)))


def _selftest():
    assert start_year("MCDERMID I. S.      LIDAR       TABLE MTN   AEROSOL353  07-Jan-1989 02:40   31-Jan-1989") == 1989
    assert start_year("STEINBRECHT W.  LIDAR  HOHENPEISSENOZONE       01-JAN-2000 00:00:0031-JAN-2000 23:59\nx") == 2000
    assert start_year("no date here\n01-Jan-2026") is None   # only line 1 counts
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="selftest + list the sites, no downloads")
    a = ap.parse_args()
    _selftest()
    os.makedirs(OUT, exist_ok=True)
    man = os.path.join(OUT, "manifest.tsv")
    done = set()
    if os.path.exists(man):
        with open(man) as f:
            done = {tuple(ln.split("\t")[:2]) for ln in f if ln.strip() and not ln.rstrip().endswith("failed")}  # failed ones retry
    for site in SITES:
        names = listing(site)
        print(f"{site}: {len(names)} files", flush=True)
        if a.test:
            continue
        d = os.path.join(OUT, site)
        os.makedirs(d, exist_ok=True)
        kept = locked = 0
        for n in names:
            dst = os.path.join(d, n)
            if os.path.exists(dst) or (site, n) in done:
                continue
            try:
                b = get(BASE + site + "/ames/lidar/" + n)
            except Exception as e:
                status, nb, y = "failed", 0, None
                print(f"  FAILED {n}: {e}", flush=True)
            else:
                y, nb = start_year(b[:400].decode("latin-1", "replace")), len(b)
                if y is not None and y <= LAST_YEAR:
                    with open(dst + ".part", "wb") as f:
                        f.write(b)
                    os.replace(dst + ".part", dst)
                    status, kept = "kept", kept + 1
                else:
                    status, locked = "locked", locked + 1   # after 2023 or undated: never written
                del b
            with open(man, "a") as f:
                f.write(f"{site}\t{n}\t{nb}\t{y}\t{status}\n")
            time.sleep(0.2)
        print(f"{site}: kept {kept}, locked {locked}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    sys.exit(main())
