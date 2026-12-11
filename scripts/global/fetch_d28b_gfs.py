"""D28b: GFS 0.25 deg forecasts for pre-2021 case times (BR10e wind-part refit), from NCAR RDA d084001 via OSDF.

AWS noaa-gfs-bdp-pds starts in 2021, so older starts come from RDA. RDA files have no .idx, so each full file
(~216 MB) is fetched, cut with eccodes to the same records scripts/download_gfs_gram.py keeps (gh/t/u/v/r on
pressure levels, orog, sp, 2t, 2r, 10u, 10v), and only the subset is kept, under the same file name pattern.
Sequential and resumable (.part then os.replace; existing outputs skipped).

  python -I scripts/global/fetch_d28b_gfs.py TIMES.txt OUTDIR [--leads 24,120,240] [--list]
"""
import argparse, datetime as dt, os, sys, time, urllib.request

import eccodes

B = "https://osdf-director.osg-htc.org/ncar/rda/d084001"
PL = {"gh", "t", "u", "v", "r"}
SFC = {("orog", "surface"), ("sp", "surface"), ("2t", "heightAboveGround"), ("2r", "heightAboveGround"),
       ("10u", "heightAboveGround"), ("10v", "heightAboveGround")}


def url(s, L):
    return f"{B}/{s:%Y}/{s:%Y%m%d}/gfs.0p25.{s:%Y%m%d%H}.f{L:03d}.grib2"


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
    seen, n_pl = set(), 0
    with open(src, "rb") as fi, open(dst, "wb") as fo:
        while (h := eccodes.codes_grib_new_from_file(fi)) is not None:
            try:
                name, lt, lev = (eccodes.codes_get(h, k) for k in ("shortName", "typeOfLevel", "level"))
                pl = lt in ("isobaricInhPa", "isobaricInPa") and name in PL
                if not (pl or (name, lt) in SFC) or (name, lt, lev) in seen:
                    continue
                seen.add((name, lt, lev)); n_pl += pl
                fo.write(eccodes.codes_get_message(h))
            finally:
                eccodes.codes_release(h)
    n_sfc = len(seen) - n_pl
    # level sets differ by GFS version and variable; Mode F only reads 1000-50 hPa, so require those 21 for all 5
    need = {1000, 975, 950, 925, 900, 850, 800, 750, 700, 650, 600, 550, 500, 450, 400, 350, 300, 250, 200, 150, 100, 70, 50}
    have = {v: {lev for n, lt, lev in seen if n == v and lt == "isobaricInhPa"} for v in PL}
    miss = {v: sorted(need - h) for v, h in have.items() if need - h}
    assert n_sfc == 6 and not miss, f"{src}: {n_pl} pl, {n_sfc} sfc records, missing {miss}"
    return min(len(h) for h in have.values())


def main():
    a = argparse.ArgumentParser()
    a.add_argument("times"); a.add_argument("out")
    a.add_argument("--leads", default="24,120,240"); a.add_argument("--list", action="store_true")
    a = a.parse_args()
    leads = [int(x) for x in a.leads.split(",")]
    valid = [dt.datetime.strptime(l.strip()[:13], "%Y-%m-%d %H") for l in open(a.times) if l.strip()]
    os.makedirs(a.out, exist_ok=True)
    tot = 0
    for v in valid:
        for L in leads:
            s = v - dt.timedelta(hours=L)
            assert s.year <= 2021, "D28b is pre-2022 only"
            fn = os.path.join(a.out, f"gfs_{s:%Y%m%d%H}_f{L:03d}_valid{v:%Y%m%d%H}.grib2")
            if os.path.exists(fn):
                print(f"have {fn}", flush=True); continue
            if a.list:
                try:
                    with urllib.request.urlopen(urllib.request.Request(url(s, L), method="HEAD"), timeout=60) as r:
                        n = int(r.headers["Content-Length"]); tot += n
                    print(f"list {url(s, L)} {n/1e6:.0f} MB", flush=True)
                except Exception as e:
                    print(f"FAIL {url(s, L)}: {e!r}", flush=True)
                continue
            try:
                fetch(url(s, L), fn + ".full")
                nl = subset(fn + ".full", fn + ".part")
                os.replace(fn + ".part", fn)
                print(f"got {os.path.basename(fn)} {os.path.getsize(fn)/1e6:.0f} MB ({nl} levels)", flush=True)
            except Exception as e:
                print(f"FAIL {url(s, L)}: {e!r}", flush=True)
            finally:
                for x in (fn + ".full", fn + ".part"):
                    if os.path.exists(x):
                        os.remove(x)
            time.sleep(3)
    if a.list:
        print(f"TOTAL full {tot/1e9:.2f} GB for {len(valid)} times x {len(leads)} leads", flush=True)


if __name__ == "__main__":
    sys.exit(main())
