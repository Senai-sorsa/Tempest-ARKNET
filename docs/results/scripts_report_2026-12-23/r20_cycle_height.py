"""r20: how high does the missing daily wind-speed cycle reach?
Truth: ARM SGP Doppler lidar (2022-23, look only) and the Lindenberg mast (2010-2020), January and July.
Model: served GlobalAtmosphere, 8 days x 8 hours per month. First daily harmonic of mean speed by height.
usage: r20_cycle_height.py arm|mast  1|7"""
import sys, io, glob, zipfile
import numpy as np
from datetime import datetime
from tempest.geo.holdout import locked_mask
site, mon = sys.argv[1], int(sys.argv[2])
LAT, LON = {"arm": (36.605, -97.485), "mast": (52.17, 14.12)}[site]
assert not np.any(locked_mask(np.array([LAT]), np.array([LON]))), "locked place"

def harm(h, x):
    """first daily harmonic (cos, sin) of hour means"""
    h, x = np.asarray(h, float), np.asarray(x, float)
    w = 2 * np.pi * h / 24
    A = np.c_[np.ones_like(w), np.cos(w), np.sin(w)]
    return np.linalg.lstsq(A, x, rcond=None)[0]

if site == "arm":
    from scipy.io import netcdf_file
    Z = np.array([100, 150, 200, 300, 500, 750, 1000, 1500])
    days = []                                    # (day, 24 h, z)
    for y in (2022, 2023):
        for f in sorted(glob.glob(f"data/raw/arm_sgp/sgpdlprofwind4newsC1.c1/*.{y}{mon:02d}*.nc")):
            g = netcdf_file(f, mmap=False); v = g.variables
            t = v["time"][:] / 3600.; z = v["height"][:].astype(float)
            s = v["wind_speed"][:].astype(float); e = v["wind_speed_error"][:].astype(float)
            snr = v["mean_snr"][:].astype(float); thr = float(v["snr_threshold"].getValue())
            s[(s < 0) | (s > 70) | (e < 0) | (e > 2) | (snr < thr)] = np.nan
            k = [int(np.argmin(abs(z - q))) for q in Z]
            out = np.full((24, len(Z)), np.nan)
            for h in range(24):
                m = (t >= h) & (t < h + 1)
                if m.any():
                    q = s[m][:, k]; ok = np.isfinite(q).sum(0) >= 2
                    out[h, ok] = np.nanmean(q[:, ok], 0)
            days.append(out)
else:
    import h5py
    Z = np.array([10, 20, 40, 60, 80, 98])
    zf = zipfile.ZipFile("data/raw/tall_towers/lindenberg.zip")
    cols = []
    for q in Z:
        yy = []
        for y in range(2010, 2021):
            n = [i for i in zf.namelist() if f"/windagl{q}S1/" in i and i.endswith(f"_{y}{mon:02d}.nc")]
            if not n:
                yy.append(np.full((31, 24), np.nan)); continue
            g = h5py.File(io.BytesIO(zf.read(n[0])))
            s = g[f"windagl{q}S1"][:].astype(float); s[(s < 0) | (s > 60)] = np.nan
            yy.append(np.nanmean(s[:31 * 144].reshape(31, 24, 6), 2))
        cols.append(np.concatenate(yy))
    days = np.stack(cols, -1)
X = np.asarray(days)
# a day counts at a height only with >= 20 of 24 hours, so cloud and range gaps do not make a false cycle
full = np.isfinite(X).sum(1) >= 20
print(site, "month", mon, "days read", len(X))

from tempest.output.global_atmosphere import GlobalAtmosphere
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS, float); G = GlobalAtmosphere()
hrs = range(0, 24, 3); M = np.zeros((8, len(H))); nd = 0
for y in (2022, 2023):
    for d in (4, 11, 18, 25):
        for i, h in enumerate(hrs):
            a, _ = G.sample(LAT, LON, datetime(y, mon, d, h), 60, 7)
            a = np.asarray(a); M[i] += np.hypot(a[:, :44], a[:, 44:88]).mean(0)
        nd += 1
M /= nd
rng = np.random.default_rng(0)
print("z m | full days | obs mean | obs amp [95 %] | model mean | model amp | share of cycle [95 %] | obs peak UTC")
for j, q in enumerate(Z):
    x = X[full[:, j], :, j]
    if len(x) < 12:
        print(f"{q:5d} | {len(x)} | too few full days"); continue
    m = np.array([np.interp(q, H, r) for r in M]); b = harm(hrs, m)[1:]
    def one(ix):
        c = harm(range(24), np.nanmean(x[ix], 0)); a = c[1:]
        return c[0], np.hypot(*a), a @ b / (a @ a), a
    c0, amp, sh, a = one(np.arange(len(x)))
    B = np.array([one(rng.integers(0, len(x), len(x)))[1:3] for _ in range(400)])
    lo, hi = np.percentile(B, [2.5, 97.5], axis=0)
    pk = (np.arctan2(a[1], a[0]) * 24 / 2 / np.pi) % 24
    print(f"{q:5d} | {len(x):4d} | {c0:5.2f} | {amp:4.2f} [{lo[0]:4.2f},{hi[0]:4.2f}] | {m.mean():5.2f} | {np.hypot(*b):4.2f} | {sh:5.2f} [{lo[1]:5.2f},{hi[1]:5.2f}] | {pk:4.1f}")
