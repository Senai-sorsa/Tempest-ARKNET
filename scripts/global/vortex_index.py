"""T25 polar-vortex driver from the ERA5 store already on disk (no download): monthly polar-cap (60-90 deg) mean T at 50 and 100 hPa per
hemisphere, and the 50 hPa zonal-mean u at 55-65 deg (vortex strength). Writes data/raw/indices_vortex/polar_cap_era5.csv.

    python scripts/global/vortex_index.py [--last 2025] [--daily]

--daily (T38): one row per store day instead of per month (polar-cap 50 hPa T only), written to polar_cap_era5_daily.csv.
--jet (T43b): one row per store day of the 300 hPa zonal-mean u at 30-60 deg per hemisphere (mid-latitude jet), to jet_u300_era5_daily.csv.

The store points are unevenly spread (land / IGRA heavy), so values are averaged per 5-deg latitude band first, then the bands are
cos(lat)-weighted. The store has one rotating hour per day, which is fine for a monthly mean. Years are capped at 2025 (gs.months).
"""
import argparse
import os

import numpy as np

from tempest.geo import global_store as gs

OUT = "data/raw/indices_vortex/polar_cap_era5.csv"
OUT_DAILY = "data/raw/indices_vortex/polar_cap_era5_daily.csv"
OUT_JET = "data/raw/indices_vortex/jet_u300_era5_daily.csv"


def band_mean(x, lat, lo, hi):
    """cos-weighted mean over [lo, hi) of per-5-deg-band means; x is (days, P)."""
    edges = np.arange(lo, hi, 5.0)
    vals, w = [], []
    for e in edges:
        m = (lat >= e) & (lat < e + 5.0)
        v = np.nanmean(x[:, m]) if m.any() else np.nan
        if np.isfinite(v):   # audit AUD-119: an all-NaN band is skipped, not propagated
            vals.append(v)
            w.append(np.cos(np.deg2rad(e + 2.5)))
    return float(np.average(vals, weights=w)) if vals else np.nan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--last", type=int, default=2025)
    ap.add_argument("--daily", action="store_true")
    ap.add_argument("--jet", action="store_true")
    a = ap.parse_args()
    lat = gs.points()["lat"]
    if a.daily or a.jet:
        return daily(lat, a.last, jet=a.jet)
    rows = []
    for name in gs.months(1991, a.last):
        m = gs.month(name)
        lev = list(m["pressure_level"])
        t50, t100, u50 = m["t"][:, lev.index(50.0)], m["t"][:, lev.index(100.0)], m["u"][:, lev.index(50.0)]
        rows.append((name, band_mean(t50, lat, 60, 90), band_mean(t50, lat, -90, -60), band_mean(t100, lat, 60, 90),
                     band_mean(t100, lat, -90, -60), band_mean(u50, lat, 55, 65), band_mean(u50, lat, -65, -55)))
        print(name, " ".join(f"{v:7.2f}" for v in rows[-1][1:]), flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write("month,T50_NH,T50_SH,T100_NH,T100_SH,U50_60N,U50_60S\n")
        for r in rows:
            f.write(r[0] + "," + ",".join(f"{v:.3f}" for v in r[1:]) + "\n")
    print("wrote", OUT, len(rows), "months")


def daily(lat, last, jet=False):
    out, var, lev, (n_lo, n_hi), hdr = ((OUT_JET, "u", 300.0, (30, 60), "date,U300_NH,U300_SH") if jet else
                                        (OUT_DAILY, "t", 50.0, (60, 90), "date,T50_NH,T50_SH"))
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: never overwritten")
    rows = []
    for name in gs.months(1991, last):
        m = gs.month(name)
        x = m[var][:, list(m["pressure_level"]).index(lev)]
        for i, vt in enumerate(m["valid_time"]):
            rows.append((str(np.datetime64(vt, "D")), band_mean(x[i:i + 1], lat, n_lo, n_hi), band_mean(x[i:i + 1], lat, -n_hi, -n_lo)))
        print(name, len(rows), flush=True)
    with open(out, "w") as f:
        f.write(hdr + "\n")
        f.writelines(f"{d},{n:.3f},{s:.3f}\n" for d, n, s in rows)
    print("wrote", out, len(rows), "days")

if __name__ == "__main__":
    main()
