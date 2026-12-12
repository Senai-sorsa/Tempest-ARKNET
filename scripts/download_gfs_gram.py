"""D3: fetch the GFS 0.25 deg fields Earth-GRAM's UseForecast reads (Forecast.cpp), by byte range.

Fields: HGT, TMP, UGRD, VGRD, RH on the 41 pressure levels, plus surface HGT/PRES, 2 m TMP/RH, 10 m UGRD/VGRD.
Source: public AWS bucket noaa-gfs-bdp-pds (no account). One subset grib2 per (start, lead), ~150 MB.

  python scripts/download_gfs_gram.py TIMES.txt OUTDIR [--leads 24,120,240] [--list]

TIMES.txt: one valid time per line, "YYYY-MM-DD HH:MM". Start = valid - lead. Resumable: writes .part, then
os.replace; existing outputs are skipped. --list only prints sizes (no data download).
"""
import argparse, datetime as dt, os, sys, time, urllib.request

B = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
PL = ("HGT", "TMP", "UGRD", "VGRD", "RH")
SFC = {("HGT", "surface"), ("PRES", "surface"), ("TMP", "2 m above ground"), ("RH", "2 m above ground"),
       ("UGRD", "10 m above ground"), ("VGRD", "10 m above ground")}


def get(url, rng=None, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={rng[0]}-{rng[1]}"} if rng else {})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:  # network hiccup: back off and retry
            if k == tries - 1:
                raise
            time.sleep(5 * (k + 1))


def ranges(key):
    """Byte ranges (merged when adjacent) of the wanted records, from the .idx file."""
    lines = get(f"{B}/{key}.idx").decode().strip().splitlines()
    recs = [l.split(":") for l in lines]
    off = [int(r[1]) for r in recs]
    want = []
    for i, r in enumerate(recs):
        var, lev = r[3], r[4]
        if (var in PL and lev.endswith(" mb")) or (var, lev) in SFC:
            end = off[i + 1] - 1 if i + 1 < len(off) else None
            if end is None:  # last record: need the file size
                end = int(urllib.request.urlopen(urllib.request.Request(f"{B}/{key}", method="HEAD"),
                                                 timeout=60).headers["Content-Length"]) - 1
            if want and want[-1][1] + 1 == off[i]:
                want[-1][1] = end
            else:
                want.append([off[i], end])
    n_pl = sum(1 for r in recs if r[3] in PL and r[4].endswith(" mb"))
    assert n_pl == 205, f"{key}: expected 5 x 41 pressure-level fields, got {n_pl}"
    return want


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
            assert s.year <= 2025 and v.year <= 2025, "no 2026 data"   # audit AUD-131/132: the valid time is locked too
            key = f"gfs.{s:%Y%m%d}/{s:%H}/atmos/gfs.t{s:%H}z.pgrb2.0p25.f{L:03d}"
            fn = os.path.join(a.out, f"gfs_{s:%Y%m%d%H}_f{L:03d}_valid{v:%Y%m%d%H}.grib2")
            try:
                rg = ranges(key)
            except Exception as e:
                print(f"FAIL {key}: {e!r}", flush=True); continue
            size = sum(b - a_ + 1 for a_, b in rg)
            tot += size
            if a.list or os.path.exists(fn):
                print(f"{'have' if os.path.exists(fn) else 'list'} {key} {size/1e6:.1f} MB", flush=True); continue
            with open(fn + ".part", "wb") as f:
                for r in rg:
                    f.write(get(f"{B}/{key}", r))
            assert os.path.getsize(fn + ".part") == size, f"{key}: short file"
            os.replace(fn + ".part", fn)
            print(f"got {key} {size/1e6:.1f} MB", flush=True)
    print(f"TOTAL {tot/1e9:.2f} GB for {len(valid)} times x {len(leads)} leads", flush=True)


if __name__ == "__main__":
    sys.exit(main())
