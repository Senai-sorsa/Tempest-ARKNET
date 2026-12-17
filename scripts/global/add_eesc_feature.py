"""I9 (MASTER_PLAN §4.5, INNOVATIVE_IDEAS F9): mid-latitude EESC (stratospheric halogen load, ppt) as a generator input,
meant as a linear feature (linear_features += ["eesc"]) so the T 12-18 km trend extrapolates with the physics, not a line.
Source: NOAA GML ODGI table 2 (https://gml.noaa.gov/odgi/odgi_table2.csv, column "EESC SUM (ppt; new)", annual 1992-2024),
downloaded 2026-12-05 to data/raw/innov_eesc_20261205/. Annual values sit at mid-year and are interpolated linearly in time;
shortcut: 1991 is extrapolated from 1992-93 (the table starts at 1992; EESC rose ~50 ppt/yr then), refetch an older table if
pre-1992 rows ever matter. Overlay file (base_npz + the wider cond), as add_clim_wind_feature.py. Never overwrites.

    python scripts/global/add_eesc_feature.py SRC.npz DST.npz
    python scripts/global/add_eesc_feature.py SRC.npz DST.npz --polar   # I9b: also eesc_pol (below)

I9b (opt-in, --polar): eesc_pol = (EESC - 1500 ppt) x polar weight x spring weight. Ozone loss, and the T response to it, is a
high-latitude spring effect, which a global scalar cannot express (I9 v1). Polar weight = clip((|lat| - 50) / 20, 0, 1);
spring weight = max(0, cos(2 pi (doy - peak) / 365.25)), peak 1 Oct (SH) / 15 Mar (NH).
shortcut: fixed seasonal peaks and a linear EESC response, upgrade to a vortex/ozone index if I9b shows signal.
"""
import csv
import os
import sys
import warnings

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
TABLE = os.path.join(ROOT, "data", "raw", "innov_eesc_20261205", "odgi_table2.csv")
NAME = "eesc"


def table(path=TABLE):
    """-> years (float, mid-year), EESC ppt; plain numeric parse of the downloaded CSV (data, never executed)."""
    with open(path, encoding="utf-8", errors="replace") as f:
        rows = list(csv.reader(f))
    k = [h.strip() for h in rows[0]].index("EESC SUM (ppt; new)")
    yr, e = zip(*[(int(r[0]), float(r[k])) for r in rows[1:] if r and r[0].strip().isdigit()])
    yr, e = np.array(yr, float), np.array(e)
    assert np.all(np.diff(yr) == 1) and 1000 < e.min() and e.max() < 3000, "unexpected EESC table"
    return np.r_[yr[0] - 1, yr] + 0.5, np.r_[2 * e[0] - e[1], e]


EXTRAP_YEARS = 5.0   # CMP 0op (2026-12-12): the table ends mid-2024, so every 2025+ case crashed the V2 runtime


def values(times, path=TABLE):
    t = np.asarray(times, "datetime64[s]")
    y = 1970 + t.astype("datetime64[s]").astype(float) / (365.2425 * 86400)
    ty, te = table(path)
    assert y.min() >= ty[0] - 0.51 and y.max() <= ty[-1] + EXTRAP_YEARS, "time outside the EESC table"
    # shortcut: past the old clamp edge (last row + 0.51 yr, values there unchanged) the last annual slope continues (EESC falls
    # smoothly, ~-13 ppt/yr in 2020-24), at most EXTRAP_YEARS; refetch the ODGI table yearly
    edge = ty[-1] + 0.51
    late = y > edge
    v = np.interp(y, ty, te)
    v[late] = te[-1] + (y[late] - edge) * (te[-1] - te[-2]) / (ty[-1] - ty[-2])
    if late.any():   # 0ou: values unchanged, but say that the EESC input is an extrapolation (refetch the ODGI table)
        warnings.warn(f"EESC extrapolated {float(y.max() - edge):.2f} yr past the ODGI table end "
                      f"(limit {EXTRAP_YEARS:g} yr); refetch the table", RuntimeWarning, stacklevel=2)
    return v.astype(np.float32)


POL = "eesc_pol"


def polar_weight(lat, times):
    lat = np.asarray(lat, float)
    doy = (np.asarray(times, "datetime64[D]") - np.asarray(times, "datetime64[Y]")).astype(float)
    peak = np.where(lat < 0, 273.0, 73.0)
    return np.clip((np.abs(lat) - 50) / 20, 0, 1) * np.maximum(0.0, np.cos(2 * np.pi * (doy - peak) / 365.25))


def main(src, dst, polar=False):
    from tempest.generator.train import _load
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    if "base_npz" in np.load(src).files:
        raise SystemExit("src is itself an overlay: pass the full dataset")
    z = _load(src)
    names = [str(x) for x in z["cond_names"]]
    assert NAME not in names
    cond = np.asarray(z["cond"])
    v = values(np.asarray(z["row_time"]))
    cols, new = [v], [NAME]
    if polar:
        cols.append(((v - 1500.0) * polar_weight(cond[:, names.index("lat")], np.asarray(z["row_time"]))).astype(np.float32)); new.append(POL)
        print(f"eesc_pol: {np.mean(cols[1] != 0):.1%} rows nonzero, range {cols[1].min():.0f}..{cols[1].max():.0f}")
    np.savez(dst, base_npz=np.array(os.path.abspath(src)), cond=np.concatenate([cond, np.stack(cols, 1)], 1).astype(cond.dtype),
             cond_names=np.array(names + new))
    print(f"wrote {dst}: {len(v)} rows + eesc, range {v.min():.0f}-{v.max():.0f} ppt")


def _selftest():
    v = values(np.array(["1997-07-02", "2022-07-02", "1991-01-01"], "datetime64[s]"))
    assert abs(v[0] - 1935) < 1 and abs(v[1] - 1538) < 1 and 1700 < v[2] < 1795, v
    t = np.array(["2000-10-01", "2000-10-01", "2000-03-15", "2000-04-01", "2000-10-01"], "datetime64[s]")
    w = polar_weight(np.array([-80.0, -40.0, 75.0, -80.0, 80.0]), t)
    assert abs(w[0] - 1) < 1e-3 and w[1] == 0 and abs(w[2] - 1) < 1e-2 and w[3] == 0 and w[4] == 0, w


if __name__ == "__main__":
    _selftest()
    a = [x for x in sys.argv[1:] if x != "--polar"]
    main(*a[:2], polar="--polar" in sys.argv) if len(a) >= 2 else print("selftest ok")
