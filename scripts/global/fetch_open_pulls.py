"""Open and Earthdata pulls for Tracks 1, 2 and 5A (side setup 2026-12-27). Resumable: finished files are skipped.

    python scripts/global/fetch_open_pulls.py selftest
    python scripts/global/fetch_open_pulls.py uars nasadem glo30 hand mod11 mod13 gwa barra2 conus404
    python scripts/global/fetch_open_pulls.py ndbc uscrn ghcnh_more     NEW stations: these call tempest.geo.holdout.locked_mask,
                                                                       which reads configs/global_holdout.toml

Station windows are cut at the 617 stations of data/raw/ghcnh/stations.csv (static fields: all; model columns: role fit and > 60 km from
the 189 judge anchors). Time-varying data stops at 2018-12-31. The Earthdata token (~/.earthdata_token) goes to NASA hosts only and is
never printed. Under 50 GB free on C: new files go to D:/tempest_data; under 30 GB there (15 GB on D:) the run stops.
"""
import concurrent.futures as cf
import csv
import functools
import gzip
import io
import json
import os
import re
import shutil
import sys
import threading
import time
import zipfile

import numpy as np
import requests

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
C_ROOT, D_ROOT = os.path.join(REPO, "data", "external_zero_auth"), "D:/tempest_data"
UA = {"User-Agent": "tempest-fetch"}
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"
NASA = re.compile(r"https://[a-z0-9.-]+\.nasa\.gov/")
LAST = 2018
_loc = threading.local()


def out(*parts):
    """Path of a wanted file: where it already is, else on the disk the free-space rule picks."""
    for r in (C_ROOT, D_ROOT):
        if os.path.exists(os.path.join(r, *parts)):
            return os.path.join(r, *parts)
    c = shutil.disk_usage(C_ROOT).free / 1e9
    if c < 50 and shutil.disk_usage("D:/").free / 1e9 < 15:
        raise SystemExit("stop: C: is under 50 GB free and D: under 15 GB")
    if c < 30:
        raise SystemExit("stop: C: is under 30 GB free")
    p = os.path.join(C_ROOT if c >= 50 else D_ROOT, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def get(url, rng=None, tries=5, **kw):
    """GET with retries; None on 404. The token is added for NASA hosts only (requests drops it on a redirect to another host)."""
    s = _loc.__dict__.setdefault("s", requests.Session())
    h = dict(UA)
    if NASA.match(url) and "cmr." not in url:
        with open(os.path.expanduser("~/.earthdata_token"), encoding="utf-8-sig") as f:
            h["Authorization"] = "Bearer " + f.read().strip()
    if rng:
        h["Range"] = f"bytes={rng[0]}-{rng[1]}"
    for k in range(tries):
        try:
            r = s.get(url, headers=h, timeout=120, **kw)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            if rng and r.status_code != 206:
                raise OSError("range request ignored")
            return r
        except (requests.RequestException, OSError) as e:
            if k == tries - 1:
                raise OSError(f"{url.split('?')[0][-90:]}: {type(e).__name__} {getattr(getattr(e, 'response', None), 'status_code', '')}") from None
            time.sleep(3 * 2 ** k)


def put(path, blob):
    with open(path + ".part", "wb") as f:
        f.write(blob)
    os.replace(path + ".part", path)


def save(path, **arrays):
    b = io.BytesIO(); np.savez_compressed(b, **arrays); put(path, b.getvalue())


def run(name, fn, jobs, workers):
    """Run fn over jobs; one failed job is reported and does not stop the rest."""
    n, bad, t0 = {}, 0, time.time()
    def one(j):
        try:
            return fn(j)
        except SystemExit as e:
            return e
        except Exception as e:
            return OSError(f"{type(e).__name__} {str(e)[:160]}")
    with cf.ThreadPoolExecutor(workers) as ex:
        for k, r in enumerate(ex.map(one, jobs), 1):
            if isinstance(r, SystemExit):
                ex.shutdown(cancel_futures=True); raise r
            if isinstance(r, OSError):
                bad += 1
                if bad <= 20:
                    print(name, "FAILED", r, flush=True)
            else:
                n[r] = n.get(r, 0) + 1
            if k % max(1, len(jobs) // 20) == 0:
                print(name, k, "of", len(jobs), n, "failed", bad, f"{time.time() - t0:.0f} s, C: {shutil.disk_usage(C_ROOT).free / 1e9:.0f} GB free", flush=True)
    print(name, "DONE", n, "failed", bad, flush=True)
    return bad


class Remote(io.RawIOBase):
    """Read-only file over HTTP range requests, for tifffile and h5py."""

    def __init__(s, url, block=1 << 16, sign=None):
        s.url, s.b, s.sign, s.p, s.c = url, block, sign, 0, {}
        s.n = int(s._get(0, 0).headers["Content-Range"].split("/")[1])

    def _get(s, a, b):
        r = get(s.url + ("?" + s.sign() if s.sign else ""), (a, b))
        if r is None:
            raise FileNotFoundError(s.url[-80:])
        return r

    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p

    def seek(s, o, w=0):
        s.p = o + (0, s.p, s.n)[w]
        return s.p

    def read(s, n=-1):
        n = max(0, s.n - s.p if n is None or n < 0 else min(n, s.n - s.p))
        if n > s.b:                                   # one request for a big piece
            d = s._get(s.p, s.p + n - 1).content; s.p += len(d); return d
        d = b""
        while len(d) < n:
            k = s.p // s.b
            if k not in s.c:
                s.c[k] = s._get(k * s.b, min(s.n, (k + 1) * s.b) - 1).content
            x = s.c[k][s.p - k * s.b:][:n - len(d)]; d += x; s.p += len(x)
        return d

    def readinto(s, b):
        d = s.read(len(b)); b[:len(d)] = d
        return len(d)


class Tif:
    """First page of a tiled or stripped remote GeoTIFF; window() reads only the blocks it needs."""

    def __init__(s, url, **kw):
        import tifffile
        s.f = Remote(url, **kw); s.page = tifffile.TiffFile(s.f).pages[0]
        s.h, s.w = s.page.shape[:2]
        s.th, s.tw = (s.page.tilelength, s.page.tilewidth) if s.page.is_tiled else (s.page.rowsperstrip, s.w)
        s.block = functools.lru_cache(16)(s._block)

    def _block(s, i):
        n = s.page.databytecounts[i]
        if not n:
            return None
        s.f.seek(s.page.dataoffsets[i])
        return np.squeeze(s.page.decode(s.f.read(n), i)[0])

    def window(s, r0, c0, nr, nc, fill):
        o = np.full((nr, nc), fill, s.page.dtype); across = -(-s.w // s.tw)
        for br in range(max(r0, 0) // s.th, (min(r0 + nr, s.h) - 1) // s.th + 1):
            for bc in range(max(c0, 0) // s.tw, (min(c0 + nc, s.w) - 1) // s.tw + 1):
                b = s.block(br * across + bc)
                if b is None:
                    continue
                y, x = br * s.th, bc * s.tw
                a0, a1, d0, d1 = max(r0, y), min(r0 + nr, y + b.shape[0], s.h), max(c0, x), min(c0 + nc, x + b.shape[1], s.w)
                if a1 > a0 and d1 > d0:
                    o[a0 - r0:a1 - r0, d0 - c0:d1 - c0] = b[a0 - y:a1 - y, d0 - x:d1 - x]
        return o


def km(lat, lon, la, lo):
    """Smallest great-circle distance from each point to the places (la, lo)."""
    a, b, c, d = (np.radians(np.asarray(x, float)) for x in (lat, lon, la, lo))
    h = np.sin((a[:, None] - c) / 2) ** 2 + np.cos(a[:, None]) * np.cos(c) * np.sin((b[:, None] - d) / 2) ** 2
    return (2 * 6371.0 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))).min(1)


def stations():
    return [(r["id"], float(r["lat"]), float(r["lon"]), r["role"]) for r in csv.DictReader(open(os.path.join(REPO, "data/raw/ghcnh/stations.csv"), encoding="utf-8"))]


def anchors():
    """lat, lon of the GHCNh judge stations and every tall tower of the public index."""
    t = list(csv.DictReader(open(os.path.join(REPO, "data/raw/tall_towers/0-INDEX_public.csv"), encoding="utf-8-sig", errors="replace")))
    p = [(a, o) for _, a, o, r in stations() if r == "judge"] + [(float(r["Latitude"]), float(r["Longitude"])) for r in t if (r["Latitude"] or "").strip()]
    return np.array(p).T


def columns():
    """Fit stations more than 60 km from every judge anchor: the only places a model column may be taken."""
    s = [x for x in stations() if x[3] == "fit"]; d = km([x[1] for x in s], [x[2] for x in s], *anchors())
    return [x for x, k in zip(s, d) if k > 60]


# ---------------------------------------------------------------- Earthdata
def uars():
    """UARS HALOE L2 (1991-2005), HRDI and WINDII L3AT / L3AL: whole raw files, kept packed."""
    jobs = []
    for sn, cid in (("UARHR3AT", "C1273348586"), ("UARHR3AL", "C1273348585"), ("UARWI3AT", "C1273348636"), ("UARWI3AL", "C1273348633"), ("UARHA2FN", "C1273348497")):
        after, n = None, 0
        while True:
            r = requests.get(CMR, params={"collection_concept_id": cid + "-GES_DISC", "page_size": 2000}, headers={**UA, **({"CMR-Search-After": after} if after else {})}, timeout=120)
            r.raise_for_status(); e = r.json()["feed"]["entry"]
            for g in e:
                assert int(g["time_start"][:4]) <= LAST
                for u in {x["href"] for x in g["links"] if x["rel"].endswith("/data#") and x["href"].startswith("https") and not x.get("inherited")}:
                    jobs.append((sn, u)); n += 1
            after = r.headers.get("CMR-Search-After")
            if not after or not e:
                break
        print("uars", sn, n, "files listed", flush=True)

    def one(j):
        p = out("uars", j[0], os.path.basename(j[1]))
        if os.path.exists(p):
            return "kept"
        b = get(j[1]).content
        if b[:1] == b"<":
            raise OSError("web page instead of data: " + os.path.basename(p))
        put(p, b); return "new"
    return run("uars", one, jobs, 6)


def dem(name, tile, fill, note):
    """5 km half-width window on the 1 arc-second grid; tile(S, W) gives (ncols, reader(row, col, nrow, ncol)) or None over sea."""
    tile = functools.lru_cache(24)(tile)

    def one(s):
        p = out("station_windows", name, s[0] + ".npz")
        if os.path.exists(p):
            return "kept"
        i0, half = round((90 - s[1]) * 3600), 162
        S, W = 90 - -(-i0 // 3600) if i0 % 3600 else 90 - i0 // 3600 - 1, int(np.floor(s[2]))
        t = tile(S, W)
        if t is None:
            return "no tile"
        nc = t[0]; hc = round(5000 / (111195 * max(np.cos(np.radians(s[1])), .02)) * nc)
        j0 = W * nc + round((s[2] - W) * nc); z = np.full((2 * half + 1, 2 * hc + 1), np.nan, np.float32)
        for a in range((i0 - half) // 3600, (i0 + half) // 3600 + 1):       # 1 degree blocks the window touches
            for b in range((j0 - hc) // nc, (j0 + hc) // nc + 1):
                q = tile(89 - a, (b + 180) % 360 - 180)
                if q is None or q[0] != nc:      # sea, or a tile with another column spacing (north or south of 50 deg): left NaN
                    continue
                r0, r1 = max(i0 - half, a * 3600), min(i0 + half + 1, (a + 1) * 3600)
                c0, c1 = max(j0 - hc, b * nc), min(j0 + hc + 1, (b + 1) * nc)
                w = q[1](r0 - a * 3600, c0 - b * nc, r1 - r0, c1 - c0).astype(np.float32); w[w == fill] = np.nan
                z[r0 - i0 + half:r1 - i0 + half, c0 - j0 + hc:c1 - j0 + hc] = w
        save(p, z=z, lat=90 - np.arange(i0 - half, i0 + half + 1) / 3600, lon=np.arange(j0 - hc, j0 + hc + 1) / nc, station=np.array(s[1:3]), source=note)
        return "new"
    return run(name, one, sorted(stations(), key=lambda s: (int(s[1]), int(s[2]))), 6)


def _ll(S, W, up):
    a, b = f"{'S' if S < 0 else 'N'}{abs(S):02d}", f"{'W' if W < 0 else 'E'}{abs(W):03d}"
    return (a, b) if up else (a + b).lower()


def _cog(fmt):
    def tile(S, W):
        a, b = _ll(S, W, True)
        try:
            t = Tif(fmt.format(a=a, b=b))
        except FileNotFoundError:
            return None
        return t.w, lambda r, c, nr, nc: t.window(r, c, nr, nc, -9999)
    return tile


def glo30():
    return dem("glo30", _cog("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{a}_00_{b}_00_DEM/Copernicus_DSM_COG_10_{a}_00_{b}_00_DEM.tif"), -9999,
               "Copernicus DEM GLO-30, DLR / Airbus, provided under COPERNICUS by the European Union and ESA")


def hand():
    return dem("hand", _cog("https://glo-30-hand.s3.amazonaws.com/v1/2021/Copernicus_DSM_COG_10_{a}_00_{b}_00_HAND.tif"), -9999, "GLO-30 HAND, ASF, CC0-1.0")


def nasadem():
    def tile(S, W):
        n = _ll(S, W, False)
        r = get(f"https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/NASADEM_HGT.001/NASADEM_HGT_{n}/NASADEM_HGT_{n}.zip")
        if r is None:
            return None
        z = np.frombuffer(zipfile.ZipFile(io.BytesIO(r.content)).read(n + ".hgt"), ">i2").reshape(3601, 3601)
        return 3600, lambda r, c, nr, nc: z[r:r + nr, c:c + nc]
    return dem("nasadem", tile, -32768, "NASADEM_HGT v001, LP DAAC")


# ---------------------------------------------------------------- open clouds
_sas, _lock = {}, threading.Lock()


def sas(url):
    """Anonymous Planetary Computer read signature for the container of url, renewed every 20 minutes."""
    box = "/".join(url.split("/")[:4])
    with _lock:
        if box not in _sas or time.time() - _sas[box][0] > 1200:
            _sas[box] = (time.time(), get("https://planetarycomputer.microsoft.com/api/sas/v1/sign", params={"href": url}).json()["href"].split("?", 1)[1])
        return _sas[box][1]


T = 1111950.5196666666                                # MODIS sinusoidal tile side, metres


def sinu(lat, lon, n):
    """MODIS tile h, v and pixel row, column on an n x n tile."""
    R = 6371007.181; x, y = R * np.radians(lon) * np.cos(np.radians(lat)) + 18 * T, 9 * T - R * np.radians(lat)
    h, v = int(x // T), int(y // T)
    return h, v, int((y - v * T) / T * n), int((x - h * T) / T * n)


def modis(coll, prod, layers, n, half, fills, y0=2014):
    """Station windows of the Terra 8 / 16 day composites, y0 to 2018, one file per tile. Fill value where the window leaves the tile."""
    by = {}
    for s in stations():
        h, v, r, c = sinu(s[1], s[2], n); by.setdefault((h, v), []).append((s[0], r, c))
    os.makedirs(C_ROOT, exist_ok=True); pool = cf.ThreadPoolExecutor(24)

    def one(hv):
        p = out("station_windows", prod.lower(), f"h{hv[0]:02d}v{hv[1]:02d}_{y0}_{LAST}.npz")
        if os.path.exists(p):
            return "kept"
        q = {"collections": [coll], "limit": 1000, "datetime": f"{y0}-01-01T00:00:00Z/{LAST}-12-31T23:59:59Z",
             "query": {"modis:horizontal-tile": {"eq": hv[0]}, "modis:vertical-tile": {"eq": hv[1]}}}
        for k in range(5):
            r = requests.post("https://planetarycomputer.microsoft.com/api/stac/v1/search", json=q, headers=UA, timeout=180)
            if r.ok:
                break
            time.sleep(5 * 2 ** k)
        r.raise_for_status(); j = r.json()
        assert not any(x["rel"] == "next" for x in j["links"]), "more than one page of files"
        items = {x["id"].split(".")[1]: x for x in sorted(j["features"], key=lambda x: x["id"]) if x["id"].startswith(prod + ".")}
        days = sorted(d for d in items if y0 <= int(d[1:5]) <= LAST)
        if not days:
            return "no files"

        def cut(dl):
            u = items[dl[0]]["assets"][layers[dl[1]]]["href"]; t = Tif(u, sign=lambda: sas(u))
            assert (t.h, t.w) == (n, n), (t.h, t.w)
            return [t.window(r - half, c - half, 2 * half + 1, 2 * half + 1, fills[dl[1]]) for _, r, c in by[hv]]
        res = {}
        for l, name in enumerate(layers):             # station, day, row, column
            res[name] = np.swapaxes(np.array(list(pool.map(cut, [(d, l) for d in days]))), 0, 1)
        save(p, days=np.array(days), stations=np.array([s[0] for s in by[hv]]), rowcol=np.array([s[1:] for s in by[hv]]), **res)
        return "new"
    return run(prod.lower(), one, sorted(by), 3)


def mod11():
    return modis("modis-11A2-061", "MOD11A2", ("LST_Day_1km", "LST_Night_1km", "QC_Day", "QC_Night"), 1200, 5, (0, 0, 255, 255))


def mod13():
    return modis("modis-13Q1-061", "MOD13Q1", ("250m_16_days_NDVI", "250m_16_days_pixel_reliability"), 4800, 20, (-3000, 255))


def gwa():
    """Global Wind Atlas v3 (2008-2017, CC BY 4.0, DTU): 5 km windows of wind speed and Weibull A, k at 10, 50, 100 m."""
    art = get("https://api.figshare.com/v2/articles/9420803/versions/2").json()
    files = [f for f in art["files"] if re.fullmatch(r"gwa3_250_(wind-speed|combined-Weibull-[Ak])_(10|50|100)m\.tif", f["name"])]
    print("gwa", [f["name"] for f in files], flush=True)

    def one(f):
        p = out("station_windows", "gwa3", f["name"][:-4] + ".npz")
        if os.path.exists(p):
            return "kept"
        t = Tif(f["download_url"], block=1 << 20); g = t.page.geotiff_tags; dx, dy = g["ModelPixelScale"][:2]; x0, y0 = g["ModelTiepoint"][3:5]
        z = [t.window(int((y0 - s[1]) / dy) - 20, int((s[2] - x0) / dx) - 20, 41, 41, np.nan) for s in stations()]
        save(p, z=np.array(z, np.float32), stations=np.array([s[0] for s in stations()]), latlon=np.array([s[1:3] for s in stations()]), step=np.array([dy, dx]))
        return "new"
    return run("gwa", one, files, 2)


def barra2():
    """BARRA-R2 (12 km, CC BY 4.0) hourly columns at the allowed Australian fit stations: Jan, Apr, Jul, Oct 2018."""
    import h5py
    base = "https://bom-opendata-climate.s3.amazonaws.com/BARRA2/output/reanalysis/AUS-11/BOM/ERA5/historical/hres/BARRA-R2/v1/1hr/"
    var = [f"{a}{z}m" for z in (50, 100, 150, 200, 250) for a in ("ua", "va", "ta")] + ["uas", "vas", "tas"]

    def one(j):
        v, ym = j; p = out("barra2_columns", f"{v}_{ym}.npz")
        if os.path.exists(p):
            return "kept"
        u = f"{base}{v}/v20250528/{v}_AUS-11_ERA5_historical_hres_BOM_BARRA-R2_v1_1hr_{ym}-{ym}.nc"
        with h5py.File(Remote(u, block=1 << 18), "r") as f:
            la, lo, d = f["lat"][:], f["lon"][:], f[v]
            s = [x for x in columns() if la.min() < x[1] < la.max() and lo.min() < x[2] % 360 < lo.max()]
            i, k = [int(abs(la - x[1]).argmin()) for x in s], [int(abs(lo - x[2] % 360).argmin()) for x in s]
            z, ct, cy, cx = np.empty((len(s), d.shape[0]), np.float32), *d.chunks
            for b in {(a // cy, c // cx) for a, c in zip(i, k)}:
                q = d[:, b[0] * cy:(b[0] + 1) * cy, b[1] * cx:(b[1] + 1) * cx]
                for n, (a, c) in enumerate(zip(i, k)):
                    if (a // cy, c // cx) == b:
                        z[n] = q[:, a - b[0] * cy, c - b[1] * cx]
            at = {a: float(np.ravel(d.attrs[a])[0]) for a in ("scale_factor", "add_offset", "_FillValue") if a in d.attrs}
            if "_FillValue" in at:
                z[z == np.float32(at["_FillValue"])] = np.nan
            z = z * at.get("scale_factor", 1) + at.get("add_offset", 0)
            save(p, z=z, time=f["time"][:], time_units=str(f["time"].attrs["units"]), stations=np.array([x[0] for x in s]), station_latlon=np.array([x[1:3] for x in s]),
                 grid_latlon=np.c_[la[i], lo[k]])
        return "new"
    return run("barra2", one, [(v, f"2018{m}") for m in ("07", "01", "10", "04") for v in var], 4)


def conus404():
    """CONUS404 (4 km, HyTEST hourly store) at the allowed CONUS fit stations: one 6 day block a season of 2018. Surface fields only, the store has no levels."""
    import numcodecs
    base = "https://usgs.osn.mghpcc.org/hytest/conus404/conus404_hourly.zarr/"

    def chunk(v, *i):
        z = _meta(base + v); r = get(base + v + "/" + ".".join(map(str, i)))
        return None if r is None else np.frombuffer(numcodecs.get_codec(z["compressor"]).decode(r.content), z["dtype"]).reshape(z["chunks"])
    ny, nx = _meta(base + "lat")["shape"]; g = {}
    for v in ("lat", "lon"):
        g[v] = np.block([[chunk(v, a, b) for b in range(-(-nx // 175))] for a in range(-(-ny // 175))])[:ny, :nx]
    s, ij = [], []
    for x in columns():
        d = (g["lat"] - x[1]) ** 2 + ((g["lon"] - x[2]) * np.cos(np.radians(x[1]))) ** 2; k = np.unravel_index(int(np.nanargmin(d)), d.shape)
        if d[k] < .05 ** 2:
            s.append(x); ij.append(k)
    t0 = np.datetime64("1979-10-01T00"); units = get(base + "time/.zattrs").json()["units"]
    blocks = [int((np.datetime64(d) - t0) / np.timedelta64(1, "h")) // 144 for d in ("2018-01-15", "2018-04-15", "2018-07-15", "2018-10-15")]
    print("conus404", len(s), "stations, time units", units, flush=True)

    def one(j):
        v, b = j; p = out("conus404_columns", f"{v}_{b}.npz")
        if os.path.exists(p):
            return "kept"
        z = np.full((len(s), 144), np.nan, np.float32)
        for c in {(a // 175, o // 175) for a, o in ij}:
            q = chunk(v, b, *c)
            for n, (a, o) in enumerate(ij):
                if q is not None and (a // 175, o // 175) == c:
                    z[n] = q[:, a % 175, o % 175]
        k = b * 144 // 46008; tt = np.concatenate([chunk("time", k), chunk("time", k + 1)])[b * 144 % 46008:][:144]      # a block may cross two time chunks
        save(p, z=z, time=tt, time_units=units, stations=np.array([x[0] for x in s]), station_latlon=np.array([x[1:3] for x in s]), grid_latlon=np.array([(g["lat"][k], g["lon"][k]) for k in ij]))
        return "new"
    return run("conus404", one, [(v, b) for b in blocks for v in ("U10", "V10", "T2", "PBLH")], 6)


@functools.lru_cache(None)
def _meta(u):
    return get(u + "/.zarray").json()


# ---------------------------------------------------------------- new stations: need the holdout mask
def allowed(lat, lon, min_km=50.0):
    sys.path.insert(0, REPO)
    sys.path.insert(0, os.path.join(REPO, "scripts", "global"))
    from check_lso_buffer import filter_lso_clean
    from tempest.geo.holdout import locked_mask, places
    a, o = np.hstack([anchors(), np.array(places()[:2])])   # the holdout file is only read: its places are exclusion anchors too
    return ~locked_mask(np.asarray(lat, float), np.asarray(lon, float)) & filter_lso_clean(lat, lon, a, o, min_km)


def ndbc():
    """NDBC stdmet, stations owned by NDBC (N) or NOS (O), to 2018."""
    pos = {}
    for l in get("https://www.ndbc.noaa.gov/data/stations/station_table.txt").text.splitlines():
        c = [x.strip() for x in l.split("|")]; m = re.match(r"([\d.]+) ([NS]) ([\d.]+) ([EW])", c[6]) if len(c) > 6 else None
        if m and c[1] in ("N", "O"):
            pos[c[0].lower()] = (float(m[1]) * (1 if m[2] == "N" else -1), float(m[3]) * (1 if m[4] == "E" else -1))
    k = list(pos); good = {a for a, o in zip(k, allowed(*np.array([pos[a] for a in k]).T)) if o}
    names = sorted(set(re.findall(r'href="(\w+h\d{4}\.txt\.gz)"', get("https://www.ndbc.noaa.gov/data/historical/stdmet/").text)))
    jobs = [n for n in names if n[:-12].lower() in good and int(n[-11:-7]) <= LAST]

    def one(n):
        p = out("ndbc_stdmet", n)
        if os.path.exists(p):
            return "kept"
        put(p, get("https://www.ndbc.noaa.gov/data/historical/stdmet/" + n).content); return "new"
    return run("ndbc", one, jobs, 4)


def uscrn():
    """USCRN hourly02 to 2018 and subhourly01 2014-2018, gzipped. A station's place is read from its first row."""
    base, jobs = "https://www.ncei.noaa.gov/pub/data/uscrn/products/", []
    for prod, y0 in (("hourly02", 2000), ("subhourly01", 2014)):
        for y in range(LAST, y0 - 1, -1):
            r = get(f"{base}{prod}/{y}/"); jobs += [(prod, y, n) for n in sorted(set(re.findall(r'href="(CRN[^"/]+\.txt)"', r.text)))] if r else []

    def one(j):
        p = out("uscrn_" + j[0], str(j[1]), j[2] + ".gz")
        if os.path.exists(p):
            return "kept"
        b = get(f"{base}{j[0]}/{j[1]}/{j[2]}").content; c = b.split(b"\n", 1)[0].split()
        if not allowed([float(c[7])], [float(c[6])])[0]:
            return "place left out"
        put(p, gzip.compress(b, 6)); return "new"
    return run("uscrn", one, jobs, 4)


def ghcnh_more(cap=12e9):
    """More GHCNh fit stations, 2006-2018 yearly files, > 50 km from the anchors, farthest point first until cap bytes."""
    sys.path.insert(0, os.path.join(REPO, "scripts", "global"))
    import fetch_lowlevel as L
    yr = range(2006, LAST + 1)
    with cf.ThreadPoolExecutor(8) as ex:
        ls = list(ex.map(lambda y: L._ls(f"hourly/access/by-year/{y}/parquet/"), yr))
    size = {}
    for y, d in zip(yr, ls):
        for k, z in d.items():
            size.setdefault(k.split("GHCNh_")[1].rsplit("_", 1)[0], {})[y] = z
    st = {r["GHCN_ID"]: r for r in csv.DictReader(open(os.path.join(REPO, "data/raw/ghcnh/ghcnh-station-list.csv"), encoding="utf-8-sig"))}
    have = stations(); old = {s[0] for s in have}
    good = [s for s, d in size.items() if s in st and s not in old and len(d) == len(yr) and min(d.values()) > 120e3 and max(d.values()) < 1.2e6
            and (st[s].get("ICAO", "").strip() or st[s].get("WMO_ID", "").strip())]
    la, lo = np.array([(float(st[s]["LATITUDE"]), float(st[s]["LONGITUDE"])) for s in good]).T
    ok = allowed(la, lo); good = [s for s, o in zip(good, ok) if o]; la, lo = la[ok], lo[ok]
    far, tot, pick = km(la, lo, [s[1] for s in have], [s[2] for s in have]), 0, []
    while far.max() > 0:
        i = int(far.argmax()); tot += sum(size[good[i]].values())
        if tot > cap:
            break
        pick.append(i); far = np.minimum(far, km(la, lo, la[i:i + 1], lo[i:i + 1]))
    put(out("ghcnh_more", "stations.csv"), ("id,lat,lon,role\n" + "".join(f"{good[i]},{la[i]},{lo[i]},fit\n" for i in pick)).encode())
    print("ghcnh_more", len(good), "usable,", len(pick), "chosen", flush=True)

    def one(j):
        s, y = j; p = out("ghcnh_more", str(y), s + ".parquet")
        if os.path.exists(p):
            return "kept"
        put(p, get(f"{L.GH}hourly/access/by-year/{y}/parquet/GHCNh_{s}_{y}.parquet").content); return "new"
    return run("ghcnh_more", one, [(good[i], y) for y in reversed(yr) for i in pick], 6)


def selftest():
    assert sinu(39.8, -104.6, 1200)[:2] == (9, 5) and sinu(-33.9, 151.2, 1200)[:2] == (30, 12)
    assert abs(km([0.], [0.], [0.], [1.])[0] - 111.195) < .01
    assert _ll(39, -105, False) == "n39w105" and _ll(-1, 5, True) == ("S01", "E005")
    c = columns(); assert c and all(s[3] == "fit" for s in c) and km([s[1] for s in c], [s[2] for s in c], *anchors()).min() > 60
    u = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N39_00_W105_00_DEM/Copernicus_DSM_COG_10_N39_00_W105_00_DEM.tif"
    t = Tif(u); a = t.window(1000, 1000, 100, 60, np.nan)                 # across a block edge, against two single-block reads
    assert np.isfinite(a).all() and 1400 < a.mean() < 2000 and (a[:, :24] == t.window(1000, 1000, 100, 24, np.nan)).all() and (a[30:, 24:] == t.window(1030, 1024, 70, 36, np.nan)).all()
    assert np.isnan(t.window(-5, -5, 10, 10, np.nan)).sum() == 75
    print("selftest ok:", len(c), "column stations,", anchors().shape[1], "anchors")


if __name__ == "__main__":
    os.makedirs(C_ROOT, exist_ok=True); bad = 0
    for a in sys.argv[1:]:
        try:
            bad += globals()[a]() or 0
        except Exception as e:
            bad += 1; print(a, "FAILED", type(e).__name__, str(e)[:200], flush=True)
    sys.exit(bad > 0)
