"""V3 s1.34: IGRA BLH truth. Bulk Richardson boundary-layer height from the IGRA2 height files on disk.

    PYTHONPATH=. python scripts/global/eval_igra_blh.py --tag s1_34 [--first-year 2015] [--last-year 2023]
    PYTHONPATH=. python scripts/global/eval_igra_blh.py --test

Ri_b(z) = g / theta_v(s) * (theta_v(z) - theta_v(s)) * z / max(|U(z)|^2, UFLOOR^2), with Ri_c = 0.25, theta_v from
T, RH, p (thermo.mixing_q / virtual_t) and surface values from the sfc record (else the lowest level). BLH = the first
height where Ri_b crosses Ri_c, linearly interpolated between levels. Heights are metres above the launch surface on
the igra_heights grid (10, 50, 100, 150, 200, 300, 500, 750, 1000 m, ...), so the resolution is that grid's.
Day = local solar time 08-18 h (lon/15 + UTC hour), else night.
Last year 2023 (DEV): 2024+ is refused. The height files already leave out holdout stations.
Output (never overwritten): data/kit/v3/bl/igra_blh_<tag>.npz (station, time, blh, day per sounding) and a
csv of the per-station day/night medians.
"""
import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from tempest.ingest.igra_to_heights import load  # noqa: E402
from tempest.profiles.thermo import mixing_q, virtual_t  # noqa: E402

RIC, UFLOOR, G, P0, KAPPA = 0.25, 1.0, 9.80665, 1e5, 0.2857
ZMAX = 4000.0   # search the lowest 4 km only (deeper crossings are free-troposphere noise)
OUT = os.path.join(ROOT, "data", "kit", "v3", "bl")


def theta_v(T, rh, p):
    rh = np.where(np.isfinite(rh), rh, 0.0)   # missing RH -> dry theta (common in old/cold soundings)
    return virtual_t(T, mixing_q(T, rh, p)) * (P0 / p) ** KAPPA


def blh(z, T, rh, p, u, v, sfc=None):
    """One sounding (levels along the last axis) -> BLH m above surface, NaN if no usable crossing below ZMAX.
    sfc = (T K, p Pa, RH %) or None."""
    k = (z <= ZMAX) & np.isfinite(T) & np.isfinite(p) & np.isfinite(u) & np.isfinite(v)
    z, T, rh, p, u, v = z[k], T[k], rh[k], p[k], u[k], v[k]
    if len(z) < 3:
        return np.nan
    tv = theta_v(T, rh, p)
    if sfc is not None and np.all(np.isfinite(sfc[:2])):
        tvs, zs = float(theta_v(np.float64(sfc[0]), np.float64(sfc[2]), np.float64(sfc[1]))), 0.0
    else:
        tvs, zs = tv[0], z[0]
    dz = z - zs
    ri = G / tvs * (tv - tvs) * dz / np.maximum(u * u + v * v, UFLOOR ** 2)
    ri = np.where(dz > 0, ri, np.where(dz == 0, 0.0, -np.inf))   # the reference level itself has Ri 0
    i = np.flatnonzero(ri >= RIC)
    if not len(i):
        return np.nan
    i = i[0]
    if i == 0 or not np.isfinite(ri[i - 1]):
        return float(z[i])
    return float(z[i - 1] + (RIC - ri[i - 1]) * (z[i] - z[i - 1]) / (ri[i] - ri[i - 1]))


def station(path, fy, ly):
    d = load(path)
    t = pd.DatetimeIndex(d["time"])
    k = (t.year >= fy) & (t.year <= ly)
    z = np.asarray(d["heights"], float)
    out = np.full(k.sum(), np.nan, np.float32)
    idx = np.flatnonzero(k)
    for j, s in enumerate(idx):
        out[j] = blh(z, d["T"][s], d["RH"][s], d["p"][s], d["u"][s], d["v"][s], d["sfc"][s])
    lst = (t[k].hour + d["lon"][k] / 15.0) % 24
    return t[k].values, out, (lst >= 8) & (lst < 18)


def selftest():
    z = np.array([10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000, 2500, 3000], float)
    p = 1e5 * np.exp(-z / 8000.0)
    u, v, rh = np.full_like(z, 5.0), np.zeros_like(z), np.zeros_like(z)
    # 1) well-mixed layer (theta const) to 1000 m, then +10 K/km: theta_v jump makes Ri cross just above 1000 m.
    th = np.where(z <= 1000, 300.0, 300.0 + 0.01 * (z - 1000))
    T = th * (p / P0) ** KAPPA
    h = blh(z, T, rh, p, u, v)
    # hand check: at 1250 m Ri = 9.80665/300 * 2.5 * 1240 / 25 = 4.05 > 0.25; at 1000 m Ri = 0 -> interpolate
    # z = 1000 + 0.25/4.05 * 250 = 1015.4 m
    assert abs(h - (1000 + 0.25 / (G / 300 * 2.5 * 1240 / 25) * 250)) < 0.5, h
    # 2) stable night profile (+20 K/km from the ground), calm: Ri crosses at the first level above the surface.
    th = 290.0 + 0.02 * (z - 10)
    T = th * (p / P0) ** KAPPA
    h = blh(z, T, rh, p, np.zeros_like(z), v)
    # 50 m: Ri = 9.80665/290 * 0.8 * 40 / 1 (u floor) = 1.08 > 0.25 -> interpolate from 10 m (Ri 0): 10 + 0.25/1.08*40
    assert abs(h - (10 + 0.25 / (G / 290 * 0.8 * 40) * 40)) < 0.5, h
    # 3) unstable everywhere below 4 km (theta falls): no crossing -> NaN; 4) surface record used when given.
    th = 305.0 - 0.001 * z
    T = th * (p / P0) ** KAPPA
    assert np.isnan(blh(z, T, rh, p, u, v))
    th = np.where(z <= 500, 300.0, 300.0 + 0.005 * (z - 500))
    T = th * (p / P0) ** KAPPA
    sfc = np.array([300.0, 1e5, 0.0])                       # theta_v(s) = 300 K at z = 0
    hs = blh(z, T, rh, p, u, v, sfc)
    assert 500 < hs < 750 and abs(hs - blh(z, T, rh, p, u, v)) < 1.0, hs
    # moisture raises theta_v: a moist mixed layer under the same theta gives a higher theta_v(s), so a later crossing
    assert blh(z, T, np.where(z < 500, 80.0, 0.0), p, u, v) >= blh(z, T, rh, p, u, v) - 1e-6
    print("eval_igra_blh selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag")
    ap.add_argument("--first-year", type=int, default=2015)
    ap.add_argument("--last-year", type=int, default=2023)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        return selftest()
    if a.last_year >= 2024:
        raise SystemExit("last year is 2023 (DEV); 2024+ is locked")
    if not a.tag:
        raise SystemExit("--tag needed")
    out = os.path.join(OUT, f"igra_blh_{a.tag}.npz")
    csv = out.replace(".npz", "_medians.csv")
    if os.path.exists(out) or os.path.exists(csv):
        raise SystemExit(f"{out} exists: use a new tag")
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(ROOT, "data", "igra_heights", "*.npz")))
    sid, tt, hh, dd, rows = [], [], [], [], []
    for n, f in enumerate(files):
        s = os.path.basename(f)[:-4]
        t, h, day = station(f, a.first_year, a.last_year)
        if not len(t):
            continue
        sid += [s] * len(t); tt.append(t); hh.append(h); dd.append(day)
        ok = np.isfinite(h)
        rows.append(dict(station=s, n=len(h), ok=int(ok.sum()), day_med=np.nanmedian(h[day & ok]) if (day & ok).any() else np.nan,
                         night_med=np.nanmedian(h[~day & ok]) if (~day & ok).any() else np.nan))
        if n % 100 == 0:
            print(f"{n} stations", flush=True)
    t = np.concatenate(tt)
    assert pd.DatetimeIndex(t).year.max() <= 2023
    st = np.array(sorted(set(sid)))
    np.savez_compressed(out, stations=st, station=np.searchsorted(st, sid).astype(np.int16), time=t,
                        blh=np.concatenate(hh), day=np.concatenate(dd), years=np.array([a.first_year, a.last_year]))
    df = pd.DataFrame(rows)
    df.to_csv(csv, index=False, float_format="%.1f")
    h, day = np.concatenate(hh), np.concatenate(dd)
    print(f"wrote {out}: {len(st)} stations, {len(h)} soundings, {np.isfinite(h).mean():.3f} with a BLH; "
          f"median day {np.nanmedian(h[day]):.0f} m, night {np.nanmedian(h[~day]):.0f} m")


if __name__ == "__main__":
    main()
