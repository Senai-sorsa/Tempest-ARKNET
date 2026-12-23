"""V3 stage 1 / R1 precursor (0py): MERRA-2 D6 days (fetch_d6_merra2.py) -> an 18-76 km climatology + spread layer on a
fixed geometric height grid, fit years only (<= 2021; 2022-23 stay DEV truth).

    python scripts/global/build_d6_clim.py --test                       # synthetic-column selftest + one real day spot check
    python scripts/global/build_d6_clim.py [--src data/raw/merra2_d6] [--out data/kit/v3/d6/merra2_clim.npz]

Each day file holds 00Z / 12Z, 48 model levels (top down) on a 2 x 2.5 deg grid. Every column is interpolated
linearly in mid-layer height H to Z (18..76 km every 2 km; above the column's top level -> NaN, not extrapolated) for
T, U, V, O3 (ppmm = kg/kg x 1e6), QV (ppmm) and ln PL. Mean and sd per (month, hour, z, lat, lon) come from running
sums over all fit-year days found (month by month, so RAM stays ~0.1 GB). Days not yet downloaded are just absent:
n (per cell) and the day list are stored, and the output can be rebuilt later under a new name. Refuses to overwrite.
"""
import argparse
import glob
import os
import sys

import numpy as np

Z = np.arange(18000.0, 76001.0, 2000.0)
VARS = ("T", "U", "V", "O3", "QV", "lnp")
FIT_LAST = 2021


def to_heights(h, fields, z=Z):
    """h (L, N) mid-layer heights, any level order; fields dict name -> (L, N). Linear in height; outside -> NaN."""
    o = np.argsort(h, axis=0)
    hs = np.take_along_axis(h, o, 0)
    L = hs.shape[0]
    out = {}
    k = np.clip((hs[None] < z[:, None, None]).sum(1), 1, L - 1)            # (Z, N): index of the upper bracket
    h0 = np.take_along_axis(hs, k - 1, 0)
    h1 = np.take_along_axis(hs, k, 0)
    w = (z[:, None] - h0) / np.where(h1 > h0, h1 - h0, 1.0)
    bad = (z[:, None] < hs[0][None]) | (z[:, None] > hs[-1][None])
    for name, f in fields.items():
        fs = np.take_along_axis(f, o, 0)
        a = np.take_along_axis(fs, k - 1, 0)
        b = np.take_along_axis(fs, k, 0)
        v = a + w * (b - a)
        v[bad] = np.nan
        out[name] = v
    return out


def read_day(path):
    """-> (2 times, len(VARS), Z, N) float64, lat, lon."""
    import xarray as xr
    with xr.open_dataset(path) as ds:
        lat, lon = ds["lat"].values, ds["lon"].values
        raw = {v: ds[v].values.astype(np.float64) for v in ("H", "T", "U", "V", "O3", "QV", "PL")}
    nt, L = raw["H"].shape[:2]
    N = lat.size * lon.size
    res = np.empty((nt, len(VARS), Z.size, N))
    for t in range(nt):
        f = {v: raw[v][t].reshape(L, N) for v in ("T", "U", "V")}
        f["O3"] = raw["O3"][t].reshape(L, N) * 1e6
        f["QV"] = raw["QV"][t].reshape(L, N) * 1e6
        f["lnp"] = np.log(raw["PL"][t].reshape(L, N))
        r = to_heights(raw["H"][t].reshape(L, N), f)
        for i, v in enumerate(VARS):
            res[t, i] = r[v]
    return res, lat, lon


def day_files(src):
    out = {}
    for p in sorted(glob.glob(os.path.join(src, "[12][0-9][0-9][0-9][01][0-9][0-3][0-9].nc4"))):
        b = os.path.basename(p)
        y, m = int(b[:4]), int(b[4:6])
        if y <= FIT_LAST:
            out.setdefault(m, []).append(p)
    return out


def _selftest(src):
    h = np.array([[70e3, 60e3], [50e3, 40e3], [30e3, 20e3], [10e3, 5e3]])          # top down, 2 columns
    f = {"T": np.array([[250.0, 240.0], [270.0, 260.0], [230.0, 220.0], [210.0, 280.0]])}
    r = to_heights(h, f, z=np.array([18e3, 20e3, 40e3, 45e3, 72e3]))["T"]
    assert np.allclose(r[:4, 0], [218.0, 220.0, 250.0, 260.0]), r[:, 0]       # col 0: 10/30/50/70 km = 210/230/270/250 K
    assert np.allclose(r[1:3, 1], [220.0, 260.0]), r[:, 1]                    # col 1: 5/20/40/60 km = 280/220/260/240 K
    assert np.isclose(r[0, 1], 228.0), r[0, 1]                                # 18 km: 280 + 13/15 x (220 - 280)
    assert np.isnan(r[4, 0]) and np.isnan(r[4, 1]), "above the top must be NaN"
    print("synthetic ok", flush=True)
    days = sorted(glob.glob(os.path.join(src, "1991*.nc4")))
    if not days:
        print("no real day yet; spot check skipped", flush=True)
        return
    import xarray as xr
    res, lat, lon = read_day(days[0])
    with xr.open_dataset(days[0]) as ds:
        H, T = ds["H"].values[0], ds["T"].values[0]
    j, i = 45, 72                                      # equator, lon 0
    col = res[0, VARS.index("T"), :, j * lon.size + i]
    ref = np.interp(Z, H[::-1, j, i], T[::-1, j, i], left=np.nan, right=np.nan)
    assert np.allclose(col, ref, equal_nan=True, atol=1e-3), (col, ref)
    t = res[:, VARS.index("T")]
    assert 150 < np.nanmin(t) and np.nanmax(t) < 320, (np.nanmin(t), np.nanmax(t))
    lp = res[:, VARS.index("lnp")]
    assert np.all(np.diff(np.nanmean(lp, axis=(0, 2))) < 0), "pressure must fall with height"
    print(f"spot check ok on {os.path.basename(days[0])}: equator T at {Z[0]/1e3:.0f} / {Z[-1]/1e3:.0f} km = "
          f"{col[0]:.1f} / {col[-1]:.1f} K; NaN share above-top {np.isnan(t).mean():.3f}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default="data/raw/merra2_d6")
    ap.add_argument("--out", default="data/kit/v3/d6/merra2_clim.npz")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    _selftest(a.src)
    if a.test:
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pass a new --out")
    files = day_files(a.src)
    if not files:
        sys.exit("no fit-year day files found")
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    mean = sd = n = None
    lat = lon = None
    used = []
    for m in range(1, 13):
        s1 = s2 = cnt = None
        for p in files.get(m, []):
            try:
                r, lat, lon = read_day(p)
            except Exception as e:                       # noqa: BLE001 - a truncated file is skipped and logged
                print(f"skip {os.path.basename(p)}: {type(e).__name__}: {e}", flush=True)
                continue
            if s1 is None:
                s1, s2, cnt = np.zeros_like(r), np.zeros_like(r), np.zeros(r.shape, np.int32)
            ok = np.isfinite(r)
            v = np.where(ok, r, 0.0)
            s1 += v; s2 += v * v; cnt += ok
            used.append(os.path.basename(p)[:8])
        if s1 is None:
            print(f"month {m:02d}: no days", flush=True)
            continue
        if mean is None:
            shp = (12,) + s1.shape
            mean, sd, n = np.full(shp, np.nan, np.float32), np.full(shp, np.nan, np.float32), np.zeros(shp, np.int16)
        with np.errstate(invalid="ignore", divide="ignore"):
            mu = s1 / cnt
            var = np.maximum(s2 / cnt - mu * mu, 0.0) * cnt / np.maximum(cnt - 1, 1)
        mean[m - 1], sd[m - 1], n[m - 1] = mu, np.sqrt(var), cnt
        print(f"month {m:02d}: {len(files[m])} days", flush=True)
    part = a.out[:-4] + ".part.npz"
    np.savez_compressed(part, mean=mean, sd=sd, n=n, z=Z, lat=lat, lon=lon, vars=np.array(VARS), hours=np.array([0, 12]),
                        days=np.array(sorted(used)), fit_last=FIT_LAST)
    os.replace(part, a.out)
    print(f"wrote {a.out}: {len(used)} days, shape (month, hour, var, z, lat*lon) = {mean.shape}", flush=True)


if __name__ == "__main__":
    main()
