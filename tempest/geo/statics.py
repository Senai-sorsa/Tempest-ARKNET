"""G0 static fields for any point (docs/plans/GLOBAL_PLAN.md G0), from the ERA5 invariants of tempest.ingest.fetch_statics.

    from tempest.geo.statics import statics
    s = statics(lat, lon)   # dict of arrays: oro_m, lsm, sdor, slor, anor, isor, coast_km (+ over land, - over sea), tpi_m

Nearest 0.25 deg grid point. coast_km and tpi_m are derived once from the whole field and cached next to the
invariants (derived.npz); coast_km is great-circle distance to the nearest land cell with a water neighbour
(lsm 0.5; large lakes count as water); tpi_m = orography minus the mean of its 8 neighbours (0.25 deg). Rebuild with --rebuild.
shortcut: no Koppen class yet (needs a precipitation climatology the global store does not hold); add at G4 if a run asks for it.
"""
import argparse
import os

import numpy as np

INV = "data/raw/era5_static/era5_invariants.npz"
DERIVED = "data/raw/era5_static/derived.npz"
R_KM = 6371.0
_cache = {}


def _xyz(lat, lon):
    a, b = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1)


def derive(inv=INV, out=DERIVED):
    from scipy.spatial import cKDTree
    d = np.load(inv)
    oro = d["z_sfc"] / 9.80665
    land = d["lsm"] >= 0.5
    lat2, lon2 = np.meshgrid(d["lat"], d["lon"], indexing="ij")
    pl = np.pad(land, ((1, 1), (0, 0)), mode="edge")       # no wrap across the poles; longitude wraps
    nb = [np.roll(pl, j, 1)[1 + i: 1 + i + land.shape[0]] for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
    coast = land & ~np.logical_and.reduce(nb)              # land cells with a sea neighbour
    tree = cKDTree(_xyz(lat2[coast], lon2[coast]))
    chord, _ = tree.query(_xyz(lat2.ravel(), lon2.ravel()), workers=-1)
    km = (2 * R_KM * np.arcsin(np.clip(chord / 2, 0, 1))).reshape(land.shape)
    pad = np.pad(oro, ((1, 1), (0, 0)), mode="edge")
    s = sum(np.roll(pad, j, 1)[1 + i: 1 + i + oro.shape[0]] for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)
    np.savez(out, coast_km=np.where(land, km, -km).astype(np.float32), tpi_m=(oro - s / 8).astype(np.float32))


def _fields():
    if not _cache:
        if not os.path.exists(DERIVED):
            derive()
        d, e = np.load(INV), np.load(DERIVED)
        _cache.update(oro_m=d["z_sfc"] / 9.80665, **{k: d[k] for k in ("lsm", "sdor", "slor", "anor", "isor")}, **dict(e))
    return _cache


def statics(lat, lon):
    i = np.round((90 - np.asarray(lat, float)) / 0.25).astype(int)            # same grid as fetch_global.to_grid
    j = np.round(np.mod(np.asarray(lon, float), 360) / 0.25).astype(int) % 1440
    return {k: v[i, j] for k, v in _fields().items()}


# ---- B5-01 geo-statics with open licences (opt-in; statics() above is unchanged)
FSR_NC = "data/raw/era5_fsr/fsr_monthly_2014_2018.nc"                 # ERA5 forecast surface roughness, monthly means
LC100_Z0 = "data/raw/cgls_lc100/lc100_v301_2018_logz0_0125.npz"       # scripts/global/build_lc100_z0.py from the 100 m class map (CC BY 4.0)
SATCLIP_L10 = "data/raw/satclip/satclip_vit16_l10_grid.npz"           # emb (nlat, nlon, 256), lat, lon: precomputed embeddings (MIT)
GLO30_DIR = "data/raw/glo30"                                         # Copernicus GLO-30 tiles, only when already on disk
Z0_CLASS = {0: 2e-4, 20: 0.10, 30: 0.03, 40: 0.10, 50: 1.0, 60: 0.005, 70: 0.001, 80: 2e-4, 90: 0.10, 100: 0.02, 200: 2e-4,
            **{c: 1.0 for c in range(111, 117)}, **{c: 0.5 for c in range(121, 127)}}     # m; Wieringa-type table values


class MissingAsset(FileNotFoundError):
    """An external data file is not on disk."""


def _need(path):
    if not os.path.exists(path):
        raise MissingAsset(f"{path} is missing")
    return path


def roughness_grid(kind, path=None):
    """ln z0 on a regular grid -> (values (nlat, nlon) float32, lat0, lon0, dlat, dlon), row 0 at lat0, going south for dlat < 0.
    kind era5_fsr: annual mean of ln z0, 0.25 deg. kind cgls_lc100: mean ln z0 of the 100 m classes, 0.125 deg, 80 N - 60 S (sea outside)."""
    if kind == "era5_fsr":
        import xarray as xr
        with xr.open_dataset(_need(path or FSR_NC), engine="h5netcdf") as d:
            x = np.log(np.clip(d["fsr"].values, 1e-5, 5.0)).mean(0)
            la, lo = d["latitude"].values, d["longitude"].values
        return x.astype(np.float32), float(la[0]), float(lo[0]), float(la[1] - la[0]), float(lo[1] - lo[0])
    if kind == "cgls_lc100":
        with np.load(_need(path or LC100_Z0)) as d:
            return d["logz0"].astype(np.float32), float(d["lat0"]), float(d["lon0"]), float(d["dlat"]), float(d["dlon"])
    raise ValueError(f"unknown roughness {kind!r}: era5_fsr or cgls_lc100")


def grid_nearest(grid, lat, lon, fill=np.log(2e-4)):
    """Value of a roughness_grid at points; fill outside its latitudes."""
    x, la0, lo0, dla, dlo = grid
    i = np.round((np.asarray(lat, float) - la0) / dla).astype(int)
    j = np.round(np.mod(np.asarray(lon, float) - lo0, 360) / dlo).astype(int) % x.shape[1]
    ok = (i >= 0) & (i < x.shape[0])
    return np.where(ok, x[np.clip(i, 0, x.shape[0] - 1), j], fill)


def satclip_grid(path=None):
    """(embedding (nlat, nlon, 256) float32, lat0, lon0, dlat, dlon) of SatCLIP-ViT16-L10, precomputed on a regular grid."""
    with np.load(_need(path or SATCLIP_L10)) as d:
        la, lo = d["lat"], d["lon"]
        return d["emb"].astype(np.float32), float(la[0]), float(lo[0]), float(la[1] - la[0]), float(lo[1] - lo[0])


def glo30_elevation(lat, lon, root=GLO30_DIR):
    """Elevation (m) of the GLO-30 pixel nearest one point, read from its 1 x 1 deg tile; MissingAsset when the tile is not cached. Only the
    tile's own segments are decoded."""
    import glob

    import tifffile
    a, b = int(np.floor(lat)), int(np.floor(lon))
    key = f"{'N' if a >= 0 else 'S'}{abs(a):02d}_00_{'E' if b >= 0 else 'W'}{abs(b):03d}_00"
    hit = sorted(glob.glob(os.path.join(root, f"*{key}*.tif")))
    if not hit:
        raise MissingAsset(f"no GLO-30 tile {key} in {root}")
    with tifffile.TiffFile(hit[0]) as t:
        g = t.pages[0]
        n, m = g.shape
        i, j = min(int((a + 1 - lat) * n), n - 1), min(int((lon - b) * m), m - 1)
        h, w = (g.tilelength, g.tilewidth) if g.is_tiled else (g.rowsperstrip, m)
        k = i // h * -(-m // w) + j // w
        t.filehandle.seek(g.dataoffsets[k])
        seg = g.decode(t.filehandle.read(g.databytecounts[k]), k, jpegtables=g.jpegtables)[0]
        return float(np.squeeze(seg)[i % h, j % w])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    a = ap.parse_args()
    if a.rebuild or not os.path.exists(DERIVED):
        derive()
    print({k: np.round(v, 2) for k, v in statics([39.74, 0.0, 27.99], [-104.99, -30.0, 86.93]).items()})  # Denver, mid-Atlantic, Everest
