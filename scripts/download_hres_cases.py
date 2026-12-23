"""D3 companion: ECMWF open-data IFS (HRES) forecasts at given balloon valid times, global, for Mode F's own input.

Same (start = valid - lead) pairs as scripts/download_gfs_gram.py. Fetches t, u, v, q, gh on every pressure level the file
has, plus 10u / 10v / 2t, by byte range (helpers from scripts/ur15_opendata.py). Raw subset grib2, no decoding here.
Open data starts 2023-01-18 (00Z / 12Z runs). Resumable (.part -> os.replace). Never 2026.

  python scripts/download_hres_cases.py TIMES.txt OUTDIR [--leads 24,120,240] [--list]
"""
import argparse, datetime as dt, json, os, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ur15_opendata import BASE, LAYOUTS, PL, SFC, ranges  # noqa: E402


def get(url, rng=None, tries=40):
    """Patient GET: the bucket lets ~1 in 8 requests past its SlowDown limit, whatever the request style
    (tested 2026-12-06), so many short retries beat a few long back-offs. None on 404."""
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={rng[0]}-{rng[1]}"} if rng else {})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except Exception:  # noqa: BLE001 (network hiccup: retry)
            pass
        time.sleep(5)
    raise RuntimeError(f"download failed after {tries} tries: {url}")


def find_index(s, L):
    """Locate the run's .index by bucket listing (not throttled), so no GET is spent on a layout that
    does not exist; then fetch it. Layout moved from 0p4-beta/ to ifs/0p25/ during 2024."""
    for lay in LAYOUTS["0p25"]:
        key = f"{s:%Y%m%d}/{s:%H}z/{lay}/{s:%Y%m%d%H}0000-{L}h-oper-fc"
        lst = get(f"{BASE}?list-type=2&max-keys=1&prefix={key}.index").decode()
        if "<KeyCount>1</KeyCount>" in lst:
            return key, [json.loads(x) for x in get(BASE + key + ".index").decode().splitlines() if x.strip()]
    return None, None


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
            fn = os.path.join(a.out, f"hres_{s:%Y%m%d%H}_f{L:03d}_valid{v:%Y%m%d%H}.grib2")
            if os.path.exists(fn) and not a.list:
                tot += os.path.getsize(fn); print(f"have {os.path.basename(fn)}", flush=True); continue
            try:
                key, recs = find_index(s, L)
            except RuntimeError as e:  # throttled past the retries: skip, a rerun resumes it
                print(f"FAIL {s:%Y-%m-%d %H}Z +{L} h: {e}", flush=True); continue
            if not key:
                print(f"MISSING {s:%Y-%m-%d %H}Z +{L} h", flush=True); continue
            want = sorted([r for r in recs if (r.get("levtype") == "pl" and r["param"] in PL) or
                           (r.get("levtype") == "sfc" and r["param"] in SFC)], key=lambda r: r["_offset"])
            rg = ranges(want)
            size = sum(b - a_ + 1 for a_, b in rg)
            tot += size
            if a.list or os.path.exists(fn):
                levs = sorted({int(r["levelist"]) for r in want if r.get("levtype") == "pl"})
                print(f"{'have' if os.path.exists(fn) else 'list'} {key} {size/1e6:.1f} MB levels {levs}", flush=True); continue
            # Few big requests, sliced locally: the bucket throttles many small range requests.
            # Each request spans at most 64 MB so memory stays bounded.
            groups = []
            for r in rg:
                if groups and r[1] - groups[-1][0][0] < 64e6:
                    groups[-1].append(r)
                else:
                    groups.append([r])
            try:
                with open(fn + ".part", "wb") as f:
                    for g in groups:
                        lo, hi = g[0][0], g[-1][1]
                        blob = get(BASE + key + ".grib2", (lo, hi))
                        if blob is None or len(blob) != hi - lo + 1:
                            raise RuntimeError("short span")
                        for a_, b in g:
                            f.write(blob[a_ - lo:b - lo + 1])
                        time.sleep(1)
            except RuntimeError as e:
                print(f"FAIL {key}: {e}", flush=True); continue
            assert os.path.getsize(fn + ".part") == size, f"{key}: short file"
            os.replace(fn + ".part", fn)
            print(f"got {key} {size/1e6:.1f} MB", flush=True)
    print(f"TOTAL {tot/1e9:.2f} GB for {len(valid)} times x {len(leads)} leads", flush=True)


if __name__ == "__main__":
    sys.exit(main())
