"""V3 0r8 / 0r9: a compact ERA5 boundary-layer climatology table from the D22 point time series (data/raw/era5_d22_ts).

Per store point, calendar month and UTC hour, over the fit years 2012-2021 only (fit <= 2021; the same years as the
"clim" arm of scripts/global/bl_depth_era5_check.py):
    blh_med   median ERA5 boundary-layer height (m)
    h_up_mean mean upward surface sensible heat flux H (W/m2, upward positive; ERA5 sshf is the accumulation over the
              hour ending at the valid time, downward positive -> tempest/output/thermals.py sensible_heat_up)
Out: one .npz with idx (store point index), lat / lon (store point), blh_med (P, 12, 24) and h_up_mean (P, 12, 24) as
float32, plus fit = (2012, 2021). gram_output reads it only when its opt-in BL_CLIM_TABLE names it.

Run: python scripts/global/build_d22_clim.py --out data/kit/v3/bl/d22_clim_v1.npz
     python scripts/global/build_d22_clim.py --test
"""
import argparse
import os
import sys
import tempfile

import numpy as np

D22 = "data/raw/era5_d22_ts"
FIT = (2012, 2021)
SSHF_STEP = 100.0          # J/m2 per int16 code unit (scripts/global/fetch_d22_ts.py)


def keys(vt):
    """(fit-year mask, month 0-11, UTC hour 0-23) of an hourly datetime64[h] axis."""
    yr = vt.astype("datetime64[Y]").astype(int) + 1970
    mo = vt.astype("datetime64[M]").astype(int) % 12
    hr = (vt - vt.astype("datetime64[D]")).astype(int)
    return (yr >= FIT[0]) & (yr <= FIT[1]), mo, hr


def point_tables(sshf_code, blh, fit, mo, hr):
    """(12, 24) median blh and mean upward H for one point."""
    h_up = -sshf_code.astype(np.float64) * SSHF_STEP / 3600.0
    b = blh.astype(np.float64)
    med = np.full((12, 24), np.nan, np.float32); mean = np.full((12, 24), np.nan, np.float32)
    cell = mo * 24 + hr
    for c in range(288):
        k = fit & (cell == c)
        if k.any():
            med.flat[c] = np.median(b[k]); mean.flat[c] = h_up[k].mean()
    return med, mean


def build(src, out):
    vt = np.load(os.path.join(src, "times.npz"))["valid_time"].astype("datetime64[h]")
    fit, mo, hr = keys(vt)
    files = sorted(f for f in os.listdir(src) if f.startswith("p") and f.endswith(".npz"))
    idx, lat, lon, med, mean = [], [], [], [], []
    for j, f in enumerate(files):
        with np.load(os.path.join(src, f)) as d:
            m, h = point_tables(d["sshf"], d["blh"], fit, mo, hr)
            idx.append(int(d["idx"])); lat.append(float(d["store_lat"])); lon.append(float(d["store_lon"]))
        med.append(m); mean.append(h)
        if j % 500 == 499:
            print(f"{j + 1}/{len(files)}", flush=True)
    np.savez_compressed(out, idx=np.array(idx), lat=np.array(lat), lon=np.array(lon), blh_med=np.stack(med),
                        h_up_mean=np.stack(mean), fit=np.array(FIT))
    print(f"{len(files)} points -> {out}", flush=True)


def selftest():
    vt = np.arange(np.datetime64("2011-01-01T00"), np.datetime64("2023-01-01T00"), np.timedelta64(1, "h"))
    fit, mo, hr = keys(vt)
    yr = vt.astype("datetime64[Y]").astype(int) + 1970
    blh = np.where(hr == 12, 1000, 100).astype(np.int16)
    blh[yr == 2022] = 5000                                   # DEV year must not leak into the table
    sshf = np.where(hr == 12, -36, 0).astype(np.int16)       # -36 * 100 J/m2 per hour = +1 W/m2 upward
    m, h = point_tables(sshf, blh, fit, mo, hr)
    assert m[6, 12] == 1000 and m[6, 3] == 100 and np.isclose(h[6, 12], 1.0) and h[6, 3] == 0.0
    with tempfile.TemporaryDirectory() as tdir:
        np.savez(os.path.join(tdir, "times.npz"), valid_time=vt.astype("datetime64[s]"))
        np.savez(os.path.join(tdir, "p0007.npz"), sshf=sshf, blh=blh, idx=7, store_lat=10.0, store_lon=20.0)
        build(tdir, os.path.join(tdir, "t.npz"))
        with np.load(os.path.join(tdir, "t.npz")) as d:
            assert d["idx"][0] == 7 and d["blh_med"].shape == (1, 12, 24) and d["blh_med"][0, 0, 12] == 1000
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--src", default=D22)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        return selftest()
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    build(a.src, a.out)


if __name__ == "__main__":
    main()
