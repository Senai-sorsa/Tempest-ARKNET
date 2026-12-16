"""D12-alt (ARM SGP not available): open ACTRIS Cloudnet Doppler-lidar truth, no account (CC-BY 4.0, cite Cloudnet).

wind : product doppler-lidar-wind (u, v profiles ~100 m - 9 km, 10 min), every site, every day -> kept as-is in
       data/raw/cloudnet/wind/<site>/<date>.nc (~0.4 MB a day).
stare: product doppler-lidar (vertical stare), a few sites, every N-th day -> reduced on the fly to 10-min
       w mean / sd / count per range gate (zenith < 2 deg), data/raw/cloudnet/w10/<site>/<YYYYMM>.npz; raw dropped.

  python -I scripts/global/fetch_d12_cloudnet.py [--part wind|stare|both] [--first 2022-01-01] [--last 2023-12-31]

Note: curl fails on this host (certificate revocation check), Python's urllib works. Sequential, resumable.
"""
import argparse, datetime as dt, hashlib, json, os, sys, time, urllib.request

import numpy as np

API = "https://cloudnet.fmi.fi/api"
OUT = "data/raw/cloudnet"
STARE_SITES = ("payerne", "juelich", "granada", "mindelo", "hyytiala")  # alpine edge, inland, semi-arid, tropical ocean, boreal


def get(u, tries=5):
    for k in range(tries):
        try:
            with urllib.request.urlopen(u, timeout=300) as r:
                return r.read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(20 * (k + 1))


def files(product, first, last, site=None):
    q = f"{API}/files?product={product}&dateFrom={first}&dateTo={last}" + (f"&site={site}" if site else "")
    return json.loads(get(q))


def checked(f):
    b = get(f["downloadUrl"])
    assert len(b) == int(f["size"]), f"{f['filename']}: size {len(b)} != {f['size']}"
    if f.get("checksum") and len(f["checksum"]) == 64:
        assert hashlib.sha256(b).hexdigest() == f["checksum"], f"{f['filename']}: checksum"
    return b


def wind(first, last):
    for f in sorted(files("doppler-lidar-wind", first, last), key=lambda f: (f["site"]["id"], f["measurementDate"])):
        fn = os.path.join(OUT, "wind", f["site"]["id"], f["measurementDate"] + ".nc")
        if os.path.exists(fn):
            continue
        os.makedirs(os.path.dirname(fn), exist_ok=True)
        try:
            b = checked(f)
        except Exception as e:
            print(f"FAIL {f['filename']}: {e!r}", flush=True); continue
        with open(fn + ".part", "wb") as o:
            o.write(b)
        os.replace(fn + ".part", fn)
    print("wind done", flush=True)


def w10(b):
    """Raw stare file bytes -> (bin start times datetime64[m], height m, mean, sd, count) of zenith Doppler v."""
    import xarray as xr
    import io
    with xr.open_dataset(io.BytesIO(b), engine="h5netcdf") as d:
        t = d.time.values.astype("datetime64[s]")
        v = d.v.values.astype(np.float64)
        za = d.zenith_angle.values
        h = d.height.values.astype(np.float32)
    keep = np.abs(za) < 2
    t, v = t[keep], v[keep]
    day = t.astype("datetime64[D]")[0] if len(t) else None
    k = ((t - t.astype("datetime64[D]")).astype(int) // 600) if len(t) else np.array([], int)
    nb = 144
    n = np.zeros((nb, v.shape[1] if v.ndim == 2 else len(h)), np.int32)
    s1, s2 = np.zeros(n.shape), np.zeros(n.shape)
    ok = np.isfinite(v)
    for i in np.unique(k):
        m = k == i
        n[i] = ok[m].sum(0); s1[i] = np.where(ok[m], v[m], 0).sum(0); s2[i] = np.where(ok[m], v[m] ** 2, 0).sum(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        mu = s1 / n
        sd = np.sqrt(np.maximum(s2 / n - mu ** 2, 0))
    bins = (day + np.arange(nb) * np.timedelta64(10, "m")).astype("datetime64[m]") if day is not None else None
    return bins, h, mu.astype(np.float32), sd.astype(np.float32), n


def stare(first, last, every):
    d0 = dt.date.fromisoformat(first)
    for site in STARE_SITES:
        fl = [f for f in files("doppler-lidar", first, last, site)
              if (dt.date.fromisoformat(f["measurementDate"]) - d0).days % every == 0]
        months = {}
        for f in fl:
            months.setdefault(f["measurementDate"][:7].replace("-", ""), []).append(f)
        for ym, fs in sorted(months.items()):
            fn = os.path.join(OUT, "w10", site, f"{ym}.npz")
            if os.path.exists(fn):
                continue
            os.makedirs(os.path.dirname(fn), exist_ok=True)
            parts = []
            for f in sorted(fs, key=lambda f: f["measurementDate"]):
                try:
                    r = w10(checked(f))
                except Exception as e:
                    print(f"FAIL {f['filename']}: {e!r}", flush=True); continue
                if r[0] is not None:
                    parts.append(r)
            if not parts:
                continue
            hs = {len(p[1]) for p in parts}
            if len(hs) > 1:  # range grid changed inside the month: keep the most common grid only
                L = max(hs, key=lambda x: sum(len(p[1]) == x for p in parts)); parts = [p for p in parts if len(p[1]) == L]
            out = dict(time=np.concatenate([p[0] for p in parts]), height=parts[0][1],
                       w_mean=np.concatenate([p[2] for p in parts]), w_sd=np.concatenate([p[3] for p in parts]),
                       n=np.concatenate([p[4] for p in parts]), lat=fs[0]["site"]["latitude"], lon=fs[0]["site"]["longitude"])
            with open(fn + ".part", "wb") as o:
                np.savez_compressed(o, **out)
            os.replace(fn + ".part", fn)
            print(f"{site} {ym}: {len(parts)} days", flush=True)
    print("stare done", flush=True)


def _selfcheck():
    # w10 binning on a synthetic stare: two rays in bin 0 (v 1, 3), one tilted ray dropped
    import xarray as xr, io
    t = np.array(["2023-01-01T00:01", "2023-01-01T00:05", "2023-01-01T00:07"], "datetime64[ns]")
    ds = xr.Dataset({"v": (("time", "range"), np.array([[1.0], [3.0], [9.0]])), "zenith_angle": ("time", [0.0, 0.5, 30.0]),
                     "height": ("range", [300.0])}, coords={"time": t})
    b = ds.to_netcdf(engine="h5netcdf")
    bins, h, mu, sd, n = w10(bytes(b))
    assert n[0, 0] == 2 and mu[0, 0] == 2 and abs(sd[0, 0] - 1) < 1e-6 and n[1:].sum() == 0


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--part", default="both"); a.add_argument("--first", default="2022-01-01")
    a.add_argument("--last", default="2023-12-31"); a.add_argument("--every", type=int, default=3)
    a = a.parse_args()
    assert a.last <= "2025-12-31"
    _selfcheck()
    if a.part in ("wind", "both"):
        wind(a.first, a.last)
    if a.part in ("stare", "both"):
        stare(a.first, a.last, a.every)


if __name__ == "__main__":
    sys.exit(main())
