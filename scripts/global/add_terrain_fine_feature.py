"""I5 ladder v2 (MASTER_PLAN I5): station-scale terrain from ETOPO 2022 30" (~0.9 km) elevation, which the model cannot see
(its sdor / slor / anor inputs are ERA5 ~30 km sub-grid statistics; I5 v1's flow-frame product of those was null, even
in the roughest DEV quarter: the network can already form that interaction). Columns (TF_NAMES), at the nearest 30" cell:
    tf_sd2  = SD of elevation within +-2 km (m), tf_sd8 = SD within +-8 km (m),
    tf_tpi8 = cell elevation - mean within +-8 km (m; < 0 valley / basin, > 0 ridge / summit).
Sea cells count as 0 m (surface, not bathymetry).

    python scripts/global/add_terrain_fine_feature.py SRC.npz DST.npz        # overlay (base_npz + wider cond), never overwrites
    python scripts/global/add_terrain_fine_feature.py SRC.npz DST.npz --station   # I5 v3: balloon rows take their IGRA station's place (as the bench does)

Values are computed once per unique (lat, lon, rounded 1e-4 deg) and cached in models/global/terrain_fine_cache.npz (the
cache only grows; static terrain, no time dimension, so no DEV leak).
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
ETOPO = os.path.join(ROOT, "data", "raw", "etopo2022_30s", "ETOPO_2022_v1_30s_N90W180_surface.nc")
TF_NAMES = ["tf_sd2", "tf_sd8", "tf_tpi8"]
TFD_NAMES = ["tfd_gx8", "tfd_gy8", "tfd_sx8", "tfd_sy8"]   # I5d (opt-in): directional slope within +-8 km, m/km (see dir_features)
TFD25_NAMES = ["tfd_gx25", "tfd_gy25", "tfd_sx25", "tfd_sy25"]   # I5e (opt-in): the same within +-25 km (valley / range scale)
TFU_NAMES = ["tfu_up8", "tfu_up25", "tfu_cr25"]   # I5g (opt-in): climatological 1 km wind (clim_global, <= 2020) x slope, see upslope()
TFH_NAMES = ["tfh_xy8", "tfh_xy25", "tfh_tpi25"]   # I5h (opt-in): diagonal-ridge term of the slope tensor at +-8 / +-25 km, TPI at +-25 km (see hess_features)
N_LAT, N_LON, RES = 21600, 43200, 1 / 120.0          # cell centres at -90 + (i + 0.5) RES, -180 + (j + 0.5) RES
KM_PER_CELL = 111.195 * RES


def window(z, lat, lon, half_km):
    """Elevation block (>= 0) within +-half_km of (lat, lon) from z[lat, lon] (any array-like with 2-D slicing), wrapping in longitude."""
    i = int(np.clip(np.floor((lat + 90) / RES), 0, N_LAT - 1))
    j = int(np.floor((lon + 180) / RES)) % N_LON
    di = max(1, int(round(half_km / KM_PER_CELL)))
    dj = min(N_LON // 2 - 1, max(1, int(round(half_km / (KM_PER_CELL * max(np.cos(np.radians(lat)), 0.01))))))
    r = slice(max(i - di, 0), min(i + di + 1, N_LAT))
    j0, j1 = j - dj, j + dj + 1
    if j0 < 0:
        blk = np.concatenate([z[r, N_LON + j0:], z[r, :j1]], 1)
    elif j1 > N_LON:
        blk = np.concatenate([z[r, j0:], z[r, :j1 - N_LON]], 1)
    else:
        blk = np.asarray(z[r, j0:j1])
    return np.maximum(np.asarray(blk, np.float64), 0.0), i - r.start, dj


def features(z, lat, lon):
    w2, _, _ = window(z, lat, lon, 2.0)
    w8, ci, cj = window(z, lat, lon, 8.0)
    return np.array([w2.std(), w8.std(), w8[ci, cj] - w8.mean()], np.float32)


def dir_features(z, lat, lon, half_km=8.0):
    """I5d: the isotropic TF columns cannot tell an E-W ridge from a N-S one (I5b/I5c: u gains, v loses). -> mean slope
    east / north (gx, gy: the window's tilt) and RMS slope east / north (sx, sy: sx >> sy = ridges running N-S, which block u)."""
    w8, _, _ = window(z, lat, lon, half_km)
    gy, gx = np.gradient(w8, KM_PER_CELL, KM_PER_CELL * max(np.cos(np.radians(lat)), 0.01))   # rows run south -> north
    return np.array([gx.mean(), gy.mean(), np.sqrt((gx * gx).mean()), np.sqrt((gy * gy).mean())], np.float32)


def dir_values(lat, lon, half_km=8.0):
    """-> (n, 4) float32 TFD_NAMES (half_km 8) or TFD25_NAMES (25), each scale in its own cache."""
    if half_km == 8.0:
        return values(lat, lon, os.path.join(ROOT, "models", "global", "terrain_dir_cache.npz"), feat=dir_features)
    return values(lat, lon, os.path.join(ROOT, "models", "global", f"terrain_dir{half_km:g}_cache.npz"), feat=lambda z, a, b: dir_features(z, a, b, half_km))


def hess_features(z, lat, lon, half_km):
    """I5h: the slope field's second moments J = mean(grad z grad z^T) over the window. sx / sy (TFD) are sqrt(Jxx), sqrt(Jyy);
    the off-diagonal Jxy is the only part that sees a NE-SW / NW-SE ridge (axis-aligned sx, sy call it isotropic). -> [xy, tpi]:
    xy = 2 Jxy / (Jxx + Jyy + 1) (-1..1; > 0: slopes run SW-NE, i.e. ridges NW-SE), tpi = cell - window mean (m; the
    smoothed -Laplacian, i.e. minus the slope field's divergence; < 0 valley / basin). Curl is not used: a gradient field has none."""
    w, ci, cj = window(z, lat, lon, half_km)
    gy, gx = np.gradient(w, KM_PER_CELL, KM_PER_CELL * max(np.cos(np.radians(lat)), 0.01))
    return np.array([2 * (gx * gy).mean() / ((gx * gx).mean() + (gy * gy).mean() + 1.0), w[ci, cj] - w.mean()], np.float32)


def hess_values(lat, lon):
    """-> (n, 3) float32 TFH_NAMES, each scale in its own cache."""
    h8 = values(lat, lon, os.path.join(ROOT, "models", "global", "terrain_hess8_cache.npz"), feat=lambda z, a, b: hess_features(z, a, b, 8.0))
    h25 = values(lat, lon, os.path.join(ROOT, "models", "global", "terrain_hess25_cache.npz"), feat=lambda z, a, b: hess_features(z, a, b, 25.0))
    return np.stack([h8[:, 0], h25[:, 0], h25[:, 1]], 1).astype(np.float32)


def upslope(u, v, g8, g25):
    """I5g: wind (u, v m/s) and mean slopes g8 / g25 (n, 2: gx, gy m/km) -> (n, 3) float32 TFU_NAMES: upslope wind component
    u.grad z at +-8 / +-25 km (> 0: flow up the slope) and the cross-slope part (u gy - v gx) at +-25 km, in m/s x m/km."""
    u, v = np.asarray(u, np.float64), np.asarray(v, np.float64)
    return np.stack([u * g8[:, 0] + v * g8[:, 1], u * g25[:, 0] + v * g25[:, 1], u * g25[:, 1] - v * g25[:, 0]], 1).astype(np.float32)


def upslope_values(lat, lon, times, tab, g8=None, g25=None):
    """I5g columns at places and UTC times (bench and overlay share this); tab = clim_global table fit on <= 2020.
    g8 / g25: the places' (gx, gy) if already known (an overlay's own columns), else from dir_values."""
    from tempest.geo import clim_global as cg
    uv = cg.wind_inputs(tab, lat, lon, times, ["cw_u_mu_1000", "cw_v_mu_1000"])
    g8 = dir_values(lat, lon, 8.0)[:, :2] if g8 is None else g8
    g25 = dir_values(lat, lon, 25.0)[:, :2] if g25 is None else g25
    return upslope(uv[:, 0], uv[:, 1], g8, g25)


def values(lat, lon, cache_path=os.path.join(ROOT, "models", "global", "terrain_fine_cache.npz"), feat=features):
    """-> (n, 3) float32 TF_NAMES (or feat's columns); unique places rounded to 1e-4 deg, cached."""
    import h5py
    keys, inv = np.unique(np.stack([np.round(np.asarray(lat, float), 4), np.round(np.asarray(lon, float), 4)], 1), axis=0, return_inverse=True)
    known = {}
    if os.path.exists(cache_path):
        with np.load(cache_path) as cz:              # closed before os.replace below (Windows refuses to replace an open file)
            known = {(a, b): v for (a, b), v in zip(map(tuple, cz["keys"]), cz["vals"])}
    todo = [k for k in map(tuple, keys) if k not in known]
    if todo:
        with h5py.File(ETOPO, "r") as f:
            z = f["z"]
            assert z.shape == (N_LAT, N_LON), z.shape
            la = f["lat"]
            assert abs(la[0] - (-90 + RES / 2)) < 1e-6 and la[1] > la[0], "ETOPO lat must run south to north"
            for n, (a, b) in enumerate(todo):
                known[(a, b)] = feat(z, a, b)
                if n % 1000 == 999:
                    print(f"  terrain {n + 1}/{len(todo)}", flush=True)
        allk = np.array(list(known.keys()))
        tmp = cache_path + ".tmp.npz"
        np.savez(tmp, keys=allk, vals=np.array([known[tuple(k)] for k in allk], np.float32))
        os.replace(tmp, cache_path)                  # the cache only grows (old entries kept), so replacing it loses nothing
    return np.array([known[tuple(k)] for k in keys], np.float32)[inv.ravel()]


def station_coords(row_point, cond_lat, cond_lon, igra_dir=os.path.join(ROOT, "data", "igra_heights")):
    """I5 v3: (lat, lon) of each balloon row's IGRA station (median over its soundings), from the store point's igra id.
    The balloon fine-tune rows carry the 0.25 deg store point's lat/lon, but the bench looks terrain up at the station
    (up to ~15 km away), which is a different place at 2-8 km scale."""
    from tempest.geo import global_store as gs
    pts = gs.points()
    rp = np.asarray(row_point)
    assert np.allclose(pts["lat"][rp], cond_lat, atol=1e-3) and np.allclose(((pts["lon"][rp] - cond_lon) + 180) % 360 - 180, 0, atol=1e-3), "row_point is not this store"
    out, bad = {}, 0
    for p in np.unique(rp):
        sid = str(pts["igra"][p])
        assert sid, f"store point {p} has no IGRA station"
        s = np.load(os.path.join(igra_dir, sid + ".npz"))
        la, lo = float(np.nanmedian(s["lat"])), float(np.nanmedian(s["lon"]))
        far = abs(la - pts["lat"][p]) > 1.0 or abs(((lo - pts["lon"][p]) + 180) % 360 - 180) > 1.0
        out[p] = (float(pts["lat"][p]), float(pts["lon"][p])) if far else (la, lo)   # bad IGRA metadata (e.g. CHM00056029 lat 0): keep the point
        bad += far
    print(f"station coords: {len(out)} stations, {bad} with bad metadata kept at the store point")
    ll = np.array([out[p] for p in rp])
    return ll[:, 0], ll[:, 1]


def overlay(src, dst, station=False):
    from tempest.generator.train import _load
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    if "base_npz" in np.load(src).files:
        raise SystemExit("src is itself an overlay: pass the full dataset")
    z = _load(src)
    names = [str(x) for x in z["cond_names"]]
    assert not set(TF_NAMES) & set(names)
    cond = np.asarray(z["cond"])
    la, lo = cond[:, names.index("lat")], cond[:, names.index("lon")]
    if station:
        la, lo = station_coords(z["row_point"], la, lo)
        print(f"station coords: median shift {np.median(np.hypot(la - cond[:, names.index('lat')], lo - cond[:, names.index('lon')])):.3f} deg")
    v = values(la, lo)
    assert np.isfinite(v).all()
    np.savez(dst, base_npz=np.array(os.path.abspath(src)), cond=np.concatenate([cond, v], 1).astype(cond.dtype), cond_names=np.array(names + TF_NAMES))
    print(f"wrote {dst}: {len(v)} rows + {TF_NAMES}; means {np.round(v.mean(0), 1)} sds {np.round(v.std(0), 1)}")


def _selftest():
    # synthetic grid: a 1000 m cone at (40N, 0E) on flat land, sea (negative) elsewhere at (10S, 179.99E) across the dateline
    class Z:
        def __getitem__(self, ij):
            r, c = ij
            ii = np.arange(N_LAT)[r][:, None]; jj = np.arange(N_LON)[c][None]
            la, lo = -90 + (ii + 0.5) * RES, -180 + (jj + 0.5) * RES
            d = np.hypot(la - 40, (lo - 0) * np.cos(np.radians(40))) * 111.195
            return np.where(la < 0, -3000.0, np.maximum(1000 - 200 * d, 0))
    z = Z()
    peak, flank, sea = features(z, 40.0, 0.0), features(z, 40.0, 0.06), features(z, -10.0, 179.999)
    assert peak[2] > 500 and peak[0] > 100, peak                      # summit: high TPI, rough
    assert flank[2] < peak[2], (flank, peak)
    assert np.allclose(sea, 0), sea                                    # sea counts as flat 0 m, and the dateline wrap works
    blk, ci, cj = window(z, -10.0, 179.999, 8.0)
    assert blk.shape[1] == 2 * cj + 1
    top = dir_features(z, 40.0, 0.0)
    assert abs(top[0]) < 5 and abs(top[1]) < 5 and abs(top[2] - top[3]) < 0.1 * top[2], top   # symmetric cone: no tilt, isotropic

    class R(Z):   # a plane rising 20 m/km eastward with a N-S ridge (300 m/km flanks) at 0E
        def __getitem__(self, ij):
            r, c = ij
            ii = np.arange(N_LAT)[r][:, None]; jj = np.arange(N_LON)[c][None]
            la, lo = -90 + (ii + 0.5) * RES, -180 + (jj + 0.5) * RES
            x = lo * np.cos(np.radians(la)) * 111.195
            return 500 + 20 * x + np.maximum(1000 - 300 * np.abs(x), 0) + 0 * la
    ridge, plane = dir_features(R(), 40.0, 0.0), dir_features(R(), 40.0, 0.5)
    assert abs(plane[0] - 20) < 1 and abs(plane[1]) < 1 and plane[3] < 1, plane   # tilt east, no north slope
    assert ridge[2] > 5 * ridge[3] and ridge[2] > 100, ridge                         # N-S ridge: E-W slope roughness only
    assert np.allclose(dir_features(z, -10.0, 179.999), 0), "flat sea"
    p25, r25 = dir_features(R(), 40.0, 0.5, 25.0), dir_features(R(), 40.0, 0.0, 25.0)
    assert abs(p25[0] - 20) < 1 and abs(p25[1]) < 1, p25                         # +-25 km window, ridge out of reach: plane only
    assert r25[2] > 5 * r25[3] and r25[2] < ridge[2], (r25, ridge)                # ridge diluted by the wider window
    class D(Z):   # a ridge along the NW-SE diagonal (x + y = 0), 300 m/km flanks
        def __getitem__(self, ij):
            r, c = ij
            ii = np.arange(N_LAT)[r][:, None]; jj = np.arange(N_LON)[c][None]
            la, lo = -90 + (ii + 0.5) * RES, -180 + (jj + 0.5) * RES
            x, y = lo * np.cos(np.radians(la)) * 111.195, (la - 40) * 111.195
            return np.maximum(1000 - 300 * np.abs(x + y) / np.sqrt(2), 0)
    dg, dd = dir_features(D(), 40.0, 0.0), hess_features(D(), 40.0, 0.0, 8.0)
    assert abs(dg[2] - dg[3]) < 0.1 * dg[2], dg                                   # the axis-aligned RMS slopes call it isotropic
    assert dd[0] > 0.8 and dd[1] > 500, dd                                         # the tensor term sees it; summit: tpi > 0
    assert abs(hess_features(z, 40.0, 0.0, 8.0)[0]) < 0.05 and abs(hess_features(R(), 40.0, 0.0, 8.0)[0]) < 0.05   # cone, N-S ridge: no diagonal
    assert np.allclose(hess_features(z, -10.0, 179.999, 25.0), 0), "flat sea"
    g = np.array([[20.0, 0.0]]); up = upslope([5.0], [0.0], g, g)                   # 5 m/s east up a 20 m/km east-rising slope
    assert np.allclose(up, [[100, 100, 0]]), up
    assert np.allclose(upslope([0.0], [-5.0], g, g), [[0, 0, 100]])                   # wind from the north, across the east-rising slope: cross only


if __name__ == "__main__":
    _selftest()
    if len(sys.argv) < 2:
        print("selftest ok")
    else:
        overlay(*[x for x in sys.argv[1:] if x != "--station"][:2], station="--station" in sys.argv)
