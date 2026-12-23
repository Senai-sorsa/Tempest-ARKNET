"""s1.173 step 0: more past GFS 0.25 deg forecasts (2019-2021) at MLS dates, for the F1a forecast-mode test.

Source: NCAR RDA d084001 via OSDF (open, no login; same as fetch_d28b_gfs.py). RDA files have no .idx, so each full
file (~214 MB) is fetched to a .part file, cut with eccodes to t/u/v/gh on pressure levels <= 70 hPa plus orog
(the records docs/ideas/upper_levels_2026-12-22/scripts_wild_waves/w5_gfs_extract.py reads), and only the cut is kept.
Valid times at 12 UTC on MLS files' days (data/raw/sat_d8/mls/YYYY_DDD.npz) that have no GFS file on disk yet,
spread evenly over 2019-2021. Sequential and resumable; stops before a file when C: would fall under 15 GB free.

  python -I scripts/global/fetch_s1173_gfs.py OUTDIR [--n 24] [--leads 24,120] [--list]
"""
import argparse, datetime as dt, glob, os, re, shutil, time, urllib.request

import eccodes

B = "https://osdf-director.osg-htc.org/ncar/rda/d084001"
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FLOOR = 15e9 + 0.5e9                       # 15 GB free after the download, plus room for one .part file


def url(s, L):
    return f"{B}/{s:%Y}/{s:%Y%m%d}/gfs.0p25.{s:%Y%m%d%H}.f{L:03d}.grib2"


def dates(n):
    have = set()
    for p in glob.glob(os.path.join(ROOT, "data/raw/dl_gfs_*", "gfs_*valid*.grib2")):
        have.add(re.search(r"valid(\d{8})", p)[1])
    mls = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data/raw/sat_d8/mls", "*.npz"))):
        m = re.match(r"(\d{4})_(\d{3})\.npz$", os.path.basename(p))
        if m and 2019 <= int(m[1]) <= 2021:
            d = dt.date(int(m[1]), 1, 1) + dt.timedelta(int(m[2]) - 1)
            if f"{d:%Y%m%d}" not in have:
                mls.append(d)
    k = [round(i * (len(mls) - 1) / max(n - 1, 1)) for i in range(n)]
    return [dt.datetime(d.year, d.month, d.day, 12) for d in (mls[i] for i in sorted(set(k)))]


def fetch(u, dst, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(u, timeout=300) as r, open(dst, "wb") as f:
                n = int(r.headers.get("Content-Length", 0))
                while b := r.read(1 << 20):
                    f.write(b)
            assert n == 0 or os.path.getsize(dst) == n, "short read"
            return
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(30 * (k + 1))


def subset(src, dst):
    seen = set()
    with open(src, "rb") as fi, open(dst, "wb") as fo:
        while (h := eccodes.codes_grib_new_from_file(fi)) is not None:
            try:
                name, lt, lev = (eccodes.codes_get(h, k) for k in ("shortName", "typeOfLevel", "level"))
                p_hpa = lev if lt == "isobaricInhPa" else lev / 100.0 if lt == "isobaricInPa" else None
                keep = (name in ("t", "u", "v", "gh") and p_hpa is not None and p_hpa <= 70) or (name, lt) == ("orog", "surface")
                if not keep or (name, lt, lev) in seen:
                    continue
                seen.add((name, lt, lev))
                fo.write(eccodes.codes_get_message(h))
            finally:
                eccodes.codes_release(h)
    for v in ("t", "u", "v"):
        lv = {lev for n, lt, lev in seen if n == v and lt == "isobaricInhPa"}
        assert {70, 50, 30, 10, 5, 1} <= lv, f"{src}: {v} levels {sorted(lv)}"
    assert ("orog", "surface", 0) in seen, f"{src}: no orog"
    return len(seen)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("out"); a.add_argument("--n", type=int, default=24)
    a.add_argument("--leads", default="24,120"); a.add_argument("--list", action="store_true")
    a = a.parse_args()
    leads = [int(x) for x in a.leads.split(",")]
    valid = dates(a.n)
    os.makedirs(a.out, exist_ok=True)
    print("valid", len(valid), " ".join(f"{v:%Y%m%d}" for v in valid), flush=True)
    tot = 0
    for v in valid:
        assert v.year <= 2021
        for L in leads:
            s = v - dt.timedelta(hours=L)
            fn = os.path.join(a.out, f"gfs_{s:%Y%m%d%H}_f{L:03d}_valid{v:%Y%m%d%H}.grib2")
            if os.path.exists(fn):
                print(f"have {fn}", flush=True); continue
            if a.list:
                with urllib.request.urlopen(urllib.request.Request(url(s, L), method="HEAD"), timeout=60) as r:
                    tot += int(r.headers["Content-Length"])
                continue
            free = shutil.disk_usage(a.out).free
            if free < FLOOR:
                print(f"STOP: {free / 1e9:.1f} GB free, under the 15 GB floor", flush=True); return
            part = fn + ".src.part"
            fetch(url(s, L), part)
            n = subset(part, fn + ".part")
            os.replace(fn + ".part", fn); os.remove(part)
            print(f"got {os.path.basename(fn)} {n} records {os.path.getsize(fn) / 1e6:.1f} MB", flush=True)
    if a.list:
        print(f"full files {tot / 1e9:.2f} GB to fetch (kept cut ~1/14 of that)", flush=True)


if __name__ == "__main__":
    main()
