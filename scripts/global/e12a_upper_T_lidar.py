"""V3 E12a (0q1): 34-76 km temperature layer candidates vs NDACC lidar (data/raw/ndacc_lidar_T.npz).

The shipped extension (balloon_msis) keeps each run's 34 km balloon knot and follows the NRLMSIS 2.1 shape above it
(constant offset) up to the 70-85 km MSIS fairing. This scores that layer offline with an oracle knot (lidar T at
34 km, as v3_17d used an oracle 16-18 km) against variants:
  std76_off      1976 standard shape + knot offset (old extension)
  msis_raw       NRLMSIS 2.1, no offset
  msis_off       shipped: MSIS + constant knot offset
  msis_eH        MSIS + offset * exp(-(z - 34 km) / H), H in 5, 10, 20, 40 km
  msis_lin70     offset tapered linearly to 0 at 70 km (where the MSIS fairing starts)
  msis_off_sw    msis_off with daily F10.7 / F10.7a / Ap (SW-All.csv, dates <= 2023) instead of the "mean" preset
Selection (H family) on fit years 2016-2021, confirmation on DEV 2022-23; 2024+ never read (profiles after 2023 dropped
before any use). Lidar tops are seeded from a model climatology: bins above 70 km are shown, not used for choices.
Bogus pre-1990 records (1902 timestamps) are dropped.

Run: python scripts/global/e12a_upper_T_lidar.py [--out data/kit/v3/e12/e12a_v1.json]   (PYTHONPATH=. for tempest)
     python scripts/global/e12a_upper_T_lidar.py --test
"""
import argparse
import csv
import json
import os
import sys

import numpy as np

Z = np.arange(34_000.0, 76_000.0 + 1, 2_000.0)
ZK = 34_000.0
HS = (5_000.0, 10_000.0, 15_000.0, 20_000.0, 30_000.0, 40_000.0)
LIN_END = (60_000.0, 70_000.0, 80_000.0)
FIT = (2016, 2021)
DEV = (2022, 2023)
SEL_BAND = (36_000.0, 70_000.0)
SITE_FIX = {"hohenpeissenberg": (47.80, 11.02)}      # NDACC files of this site carry no lat / lon (parse gap)
BANDS = ((36_000.0, 50_000.0), (50_000.0, 60_000.0), (60_000.0, 70_000.0), (70_000.0, 76_000.0))


def load_lidar(path):
    d = np.load(path, allow_pickle=False)
    t = d["time"]
    yr = t.astype("datetime64[Y]").astype(int) + 1970
    keep = (yr >= 1990) & (yr <= 2023)
    ps = d["prof_start"]
    pe = np.append(ps[1:], len(d["z_m"]))
    lat, lon = d["lat"][keep].astype(float), d["lon"][keep].astype(float)
    site = d["site"][keep]
    for nm, (la, lo) in SITE_FIX.items():
        m = (site == nm) & ~(np.isfinite(lat) & np.isfinite(lon))
        lat[m], lon[m] = la, lo
    return dict(site=site, time=t[keep], year=yr[keep], lat=lat, lon=lon, s=ps[keep], e=pe[keep], z=d["z_m"], T=d["T_K"])


def on_grid(z, T):
    """Lidar profile -> T on Z (NaN outside its range or across gaps > 3 km)."""
    o = np.argsort(z)
    z, T = z[o].astype(float), T[o].astype(float)
    ok = np.isfinite(T) & (T > 100) & (T < 400)
    z, T = z[ok], T[ok]
    if len(z) < 5:
        return np.full(len(Z), np.nan)
    g = np.interp(Z, z, T, left=np.nan, right=np.nan)
    j = np.clip(np.searchsorted(z, Z), 1, len(z) - 1)
    g[(z[j] - z[j - 1]) > 3_000.0] = np.nan
    return g


def load_sw(path):
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["DATE"] > "2023-12-31":
                break
            try:
                out[r["DATE"]] = (float(r["F10.7_OBS"]), float(r["F10.7_OBS_CENTER81"]), float(r["AP_AVG"]))
            except ValueError:
                pass
    return out


def candidates(tk, zk_std, msis_T, msis_sw_T, std):
    """tk knot T (K); msis_T / msis_sw_T / std on Z -> {name: T on Z}."""
    i0 = int(np.flatnonzero(Z == ZK)[0])
    off_m = tk - msis_T[i0]
    dz = Z - ZK
    c = {"std76_off": std + (tk - zk_std), "msis_raw": msis_T, "msis_off": msis_T + off_m,
         "msis_lin70": msis_T + off_m * np.clip(1 - dz / (70_000.0 - ZK), 0, 1)}
    for ze in LIN_END:
        c[f"msis_lin{int(ze / 1000)}"] = msis_T + off_m * np.clip(1 - dz / (ze - ZK), 0, 1)
    for H in HS:
        c[f"msis_e{int(H / 1000)}"] = msis_T + off_m * np.exp(-dz / H)
    if msis_sw_T is not None:
        c["msis_off_sw"] = msis_sw_T + (tk - msis_sw_T[i0])
    return c


def score(rows):
    """rows: list of (truth on Z, {name: pred on Z}) -> {name: {band: (MAE, bias, n)}}."""
    names = rows[0][1].keys()
    out = {}
    for nm in names:
        err = np.array([p[nm] - t for t, p in rows])
        r = {}
        for lo, hi in BANDS + (SEL_BAND,):
            m = (Z > lo - 1) & (Z < hi + 1)
            e = err[:, m]
            e = e[np.isfinite(e)]
            r[f"{lo / 1000:.0f}-{hi / 1000:.0f}"] = (float(np.mean(np.abs(e))) if len(e) else None,
                                                     float(np.mean(e)) if len(e) else None, int(len(e)))
        out[nm] = r
    return out


def run(lid, sw, years, msis_col, std_T, knot_sd=0.0):
    rows = []
    rng = np.random.default_rng(12)
    std = std_T(Z)
    zk_std = std_T(np.array([ZK]))[0]
    sel = np.flatnonzero((lid["year"] >= years[0]) & (lid["year"] <= years[1]))
    for i in sel:
        g = on_grid(lid["z"][lid["s"][i]:lid["e"][i]], lid["T"][lid["s"][i]:lid["e"][i]])
        tk = g[Z == ZK][0]
        if not np.isfinite(tk) or np.isfinite(g[1:]).sum() < 5 or not (np.isfinite(lid["lat"][i]) and np.isfinite(lid["lon"][i])):
            continue
        t = lid["time"][i].astype("datetime64[s]")
        mT = msis_col(Z, lid["lat"][i], lid["lon"][i], t, None)["T"]
        key = str(t.astype("datetime64[D]"))
        mT_sw = msis_col(Z, lid["lat"][i], lid["lon"][i], t, sw[key])["T"] if key in sw else None
        c = candidates(tk + (rng.normal(0, knot_sd) if knot_sd > 0 else 0.0), zk_std, mT, mT_sw, std)
        if mT_sw is None:
            c["msis_off_sw"] = np.full(len(Z), np.nan)
        g[Z == ZK] = np.nan                           # the knot is the input: not scored
        rows.append((g, c))
    return rows


def selftest():
    std = np.linspace(230, 260, len(Z))
    m = np.linspace(235, 250, len(Z))
    c = candidates(240.0, 230.0, m, m + 1, std)
    i0 = int(np.flatnonzero(Z == ZK)[0])
    for k in ("std76_off", "msis_off", "msis_e5", "msis_lin70", "msis_off_sw"):
        assert abs(c[k][i0] - 240.0) < 1e-9, k
    assert np.allclose(c["msis_off"] - m, 5.0)
    assert abs(c["msis_lin70"][np.flatnonzero(Z == 70_000.0)[0]] - m[np.flatnonzero(Z == 70_000.0)[0]]) < 1e-9
    g = on_grid(np.array([34e3, 35e3, 36e3, 37e3, 51e3, 52e3, 60e3]), np.array([234, 235, 236, 237, 251, 252, 260.0]))
    assert np.isnan(g[Z == 56_000.0]).all() and abs(g[Z == 36_000.0][0] - 236.0) < 1e-9 and np.isnan(g[-1])
    s = score([(m + 1, {"a": m})])
    assert abs(s["a"]["36-70"][0] - 1.0) < 1e-9 and abs(s["a"]["36-70"][1] + 1.0) < 1e-9
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--sw", default="data/raw/spacewx/SW-All.csv")
    ap.add_argument("--out", default="data/kit/v3/e12/e12a_v1.json")
    ap.add_argument("--knot-sd", type=float, default=0.0, help="K of noise on the oracle 34 km knot (model-knot proxy)")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        selftest()
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    from tempest.output.upper_msis import column
    from tempest_arknet.api import std_temperature
    lid = load_lidar(a.lidar)
    sw = load_sw(a.sw)
    res = {}
    for tag, yrs in (("fit", FIT), ("dev", DEV)):
        rows = run(lid, sw, yrs, column, std_temperature, a.knot_sd)
        res[tag] = {"n_profiles": len(rows), "years": yrs, "score": score(rows)}
        print(f"{tag} {yrs}: {len(rows)} profiles", flush=True)
        for nm, r in res[tag]["score"].items():
            print(f"  {nm:12s} " + "  ".join(f"{b} {v[0]:.2f}/{v[1]:+.2f}" if v[0] is not None else f"{b} -"
                                            for b, v in r.items()), flush=True)
    fit = res["fit"]["score"]
    fam = ["msis_off"] + [f"msis_lin{int(z / 1000)}" for z in LIN_END] + [f"msis_e{int(H / 1000)}" for H in HS]
    pick = min(fam, key=lambda k: fit[k]["36-70"][0])
    base = res["dev"]["score"]["msis_off"]["36-70"][0]
    dv = res["dev"]["score"][pick]["36-70"][0]
    res["knot_sd"] = a.knot_sd
    res["choice"] = {"picked_on_fit": pick, "dev_mae_36_70": dv, "dev_mae_shipped": base,
                     "dev_change_pct": 100 * (dv - base) / base}
    print(f"picked on fit years: {pick}; DEV 36-70 km MAE {dv:.2f} vs shipped msis_off {base:.2f} "
          f"({res['choice']['dev_change_pct']:+.1f} %)")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
