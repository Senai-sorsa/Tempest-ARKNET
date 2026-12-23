"""V3 0r5: score gram_output's BoundaryLayerDepth_m (Turner / Golder / parcel scheme, tempest_arknet/gram_output.py
boundary_layer) against ERA5 hourly blh from the D22 point time series (data/raw/era5_d22_ts), DEV 2022-23.

Sample: --points store points (seed 0) among the D22 files present, --times random DEV hours each (seed 0). For each
case an api.monte_carlo (n 4, 0-6 km, 100 m step) feeds gram_output with the default z0 0.1 (arm "scheme") and with a
sea roughness 0.0002 where the land-sea mask < 0.5 (arm "scheme_z0sea"). Reference arm "clim": the median ERA5 blh of
the same point, month and UTC hour over the fit years 2012-2021 (fit <= 2021 only; a fair "what a climatology knows").

Score: per-case |log10(h / blh)| (blh spans 10-3000 m, so a log error), mean with a case bootstrap CI; also by land /
sea and day / night (solar elevation > 0), and the median ratio h / blh (bias).

Rule (set before, 0r5): the scheme is "fit for the output" if its log error is not clearly worse than clim
(d = scheme - clim, CI lower <= 0). Otherwise FAIL -> 0r6 tunes the scheme (variants of the neutral / stable depth
constants and the parcel excess) against the same cases, keeping gram_output's defaults bit-for-bit until one passes.
Reads only data/raw/era5_d22_ts (1991-2023 by construction); scores 2022-23 only.

0r6 (--tune): opt-in gram_output knobs (BL_SEA_NEUTRAL, BL_H_MAX_M, C_STABLE, BL_H_MIN_M, C_NEUTRAL) as arms TUNE on the
same kind of sample. Rule (set before, 0r6): pick the arm with the lowest log error on seed 0; it becomes the default
only if (a) its d vs "scheme" has CI upper < 0, (b) no land / sea x day / night cell is worse than "scheme" by > 0.02,
and (c) a fresh sample (--seed 1) repeats (a) and (b). Otherwise the defaults stay and the line goes on with new variants.

Run: python scripts/global/bl_depth_era5_check.py --out data/kit/v3/bl/bl_depth_0r5.json
     python scripts/global/bl_depth_era5_check.py --test
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

D22 = "data/raw/era5_d22_ts"
FIT = (2012, 2021)
DEV = (2022, 2023)
Z0_SEA = 0.0002
TUNE = {"scheme": {},                          # the module defaults (0r6 flip: sea neutral, cap 2000 m, C_NEUTRAL 0.20)
        "old_0p8": {"BL_SEA_NEUTRAL": False, "BL_H_MAX_M": None, "C_NEUTRAL": 0.25},
        "sea": {"BL_SEA_NEUTRAL": True},
        "sea_cap3k": {"BL_SEA_NEUTRAL": True, "BL_H_MAX_M": 3000.0},
        "sea_cap3k_st08": {"BL_SEA_NEUTRAL": True, "BL_H_MAX_M": 3000.0, "C_STABLE": 0.8},
        "sea_cap3k_min100": {"BL_SEA_NEUTRAL": True, "BL_H_MAX_M": 3000.0, "BL_H_MIN_M": 100.0},
        "sea_cap3k_st08_min50": {"BL_SEA_NEUTRAL": True, "BL_H_MAX_M": 3000.0, "C_STABLE": 0.8, "BL_H_MIN_M": 50.0},
        "sea_cap2k_cn20": {"BL_SEA_NEUTRAL": True, "BL_H_MAX_M": 2000.0, "C_NEUTRAL": 0.20},
        # 0r7: past the 0r6 grid edge (cap / C_NEUTRAL lower, stable depth deeper)
        "sea_cap1500_cn20": {"BL_SEA_NEUTRAL": True, "BL_H_MAX_M": 1500.0, "C_NEUTRAL": 0.20},
        "sea_cap2k_cn15": {"BL_SEA_NEUTRAL": True, "BL_H_MAX_M": 2000.0, "C_NEUTRAL": 0.15},
        "sea_cap2k_cn20_st08_min50": {"BL_SEA_NEUTRAL": True, "BL_H_MAX_M": 2000.0, "C_NEUTRAL": 0.20, "C_STABLE": 0.8,
                                      "BL_H_MIN_M": 50.0},
        "sea_cap1500_cn15_st08_min50": {"BL_SEA_NEUTRAL": True, "BL_H_MAX_M": 1500.0, "C_NEUTRAL": 0.15, "C_STABLE": 0.8,
                                        "BL_H_MIN_M": 50.0},
        # V3 s1.18 (B3): ensemble-mean speed into the BL scheme instead of |mean wind vector|
        "b3_speed": {"BL_SCALAR_SPEED": True}}


def arm_depth(go, mc, knobs):
    """BoundaryLayerDepth_m with gram_output module knobs set for one call, restored after."""
    old = {k: getattr(go, k) for k in knobs}
    try:
        for k, v in knobs.items():
            setattr(go, k, v)
        return float(go.gram_output(mc).BoundaryLayerDepth_m.iloc[0])
    finally:
        for k, v in old.items():
            setattr(go, k, v)


def boot(d, n=2000, seed=0):
    d = np.asarray(d, float)
    r = np.random.default_rng(seed)
    b = d[r.integers(0, d.size, (n, d.size))].mean(1)
    return [float(d.mean()), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))]


def log_err(h, blh):
    return np.abs(np.log10(np.maximum(h, 1.0) / np.maximum(blh, 1.0)))


def clim_ref(vt, blh, t):
    """Median blh over FIT years at the month and UTC hour of t (vt: hourly datetime64[h] axis)."""
    yr = vt.astype("datetime64[Y]").astype(int) + 1970
    mo = vt.astype("datetime64[M]").astype(int) % 12 + 1
    hr = (vt - vt.astype("datetime64[D]")).astype(int)
    k = (yr >= FIT[0]) & (yr <= FIT[1]) & (mo == t.month) & (hr == t.hour)
    return float(np.median(blh[k]))


def verdict(d_ci):
    return not (d_ci[1] > 0)


def selftest():
    vt = np.arange(np.datetime64("2012-01-01T00"), np.datetime64("2022-01-01T00"), np.timedelta64(1, "h"))
    hr = (vt - vt.astype("datetime64[D]")).astype(int)
    blh = np.where(hr == 12, 1000.0, 100.0)
    assert clim_ref(vt, blh, pd.Timestamp("2022-07-03 12:00")) == 1000.0
    assert clim_ref(vt, blh, pd.Timestamp("2022-07-03 03:00")) == 100.0
    assert np.isclose(log_err(np.array([1000.0]), np.array([100.0]))[0], 1.0)
    assert verdict([0.05, -0.01, 0.1]) and not verdict([0.2, 0.1, 0.3])
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--points", type=int, default=150)
    ap.add_argument("--times", type=int, default=6)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--arms", help="with --tune: comma list of TUNE arms to run (default all), e.g. b3_speed")
    ap.add_argument("--score-csv", help="re-score a saved <out>_cases.csv (no api calls)")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        return selftest()
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    knobs = {r: TUNE[r] for r in a.arms.split(",")} if a.arms else TUNE     # KeyError on an unknown arm
    if a.score_csv:
        df = pd.read_csv(a.score_csv)
        return score(df, a, int(df.pt.nunique()))
    from tempest_arknet import api, gram_output as go
    from tempest.geo.statics import statics
    vt = np.load(os.path.join(D22, "times.npz"))["valid_time"].astype("datetime64[h]")
    yr = vt.astype("datetime64[Y]").astype(int) + 1970
    dev = np.flatnonzero((yr >= DEV[0]) & (yr <= DEV[1]))
    files = sorted(f for f in os.listdir(D22) if f.startswith("p") and f.endswith(".npz"))
    rng = np.random.default_rng(a.seed)
    pick = rng.choice(len(files), min(a.points, len(files)), replace=False)
    rows = []
    for j, fi in enumerate(pick):
        with np.load(os.path.join(D22, files[fi])) as d:
            blh = d["blh"].astype(float)
            lat, lon = float(d["store_lat"]), float(d["store_lon"])
        st = statics([lat], [lon])
        elev, lsm = max(float(st["oro_m"][0]), 0.0), float(st["lsm"][0])
        site = api.LaunchSite(f"p{fi}", lat, lon, elev)
        for k in rng.choice(dev, a.times, replace=False):
            t = pd.Timestamp(str(vt[k]), tz="UTC")
            mc = api.monte_carlo(site, t, tz="UTC", n=4, seed=0, top_m=elev + 6000.0, step_m=100)
            g = go.gram_output(mc)
            h0 = float(g.BoundaryLayerDepth_m.iloc[0])
            row = {"pt": int(fi), "t": str(t), "land": lsm >= 0.5, "day": float(g.SolarElevation_deg.iloc[0]) > 0,
                   "blh": blh[k], "scheme": h0, "clim": clim_ref(vt, blh, t)}
            if a.tune:
                row.update({arm: arm_depth(go, mc, kn) for arm, kn in knobs.items() if arm != "scheme"})
            else:
                row["scheme_z0sea"] = h0 if lsm >= 0.5 else float(go.gram_output(mc, z0=Z0_SEA).BoundaryLayerDepth_m.iloc[0])
            rows.append(row)
        if j % 10 == 9:
            print(f"{j + 1}/{len(pick)} points", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(a.out[:-5] + "_cases.csv", index=False)
    return score(df, a, int(len(pick)))


def score(df, a, n_points):
    out = {"cases": len(df), "points": n_points}
    arms = (tuple(r for r in TUNE if r in df) if a.tune else ("scheme", "scheme_z0sea")) + ("clim",)
    e = {arm: log_err(df[arm].to_numpy(), df.blh.to_numpy()) for arm in arms}
    for arm in e:
        out[arm] = {"log_err": float(e[arm].mean()), "median_ratio": float(np.median(df[arm] / df.blh.clip(lower=1)))}
        for name, m in (("land", df.land), ("sea", ~df.land), ("day", df.day), ("night", ~df.day)):
            out[arm][name] = float(e[arm][m.to_numpy()].mean())
        print(arm, json.dumps(out[arm]), flush=True)
    for arm in arms[:-1]:
        out[arm]["d_vs_clim"] = boot(e[arm] - e["clim"])
        print(f"{arm} - clim log err d {out[arm]['d_vs_clim']}", flush=True)
    if a.tune:
        best = min(arms[:-1], key=lambda r: out[r]["log_err"])
        ci = boot(e[best] - e["scheme"])
        cells = {c: out[best][c] - out["scheme"][c] for c in ("land", "sea", "day", "night")}
        out["best"] = {"arm": best, "d_vs_scheme": ci, "cell_d": cells,
                       "pass": bool(best != "scheme" and ci[2] < 0 and max(np.nan_to_num(list(cells.values()))) <= 0.02)}
        for r in arms[:-1]:
            out[r]["d_vs_scheme"] = boot(e[r] - e["scheme"])
            print(f"{r} - scheme d {out[r]['d_vs_scheme']}", flush=True)
        print("best", json.dumps(out["best"]), flush=True)
        out["pass"] = out["best"]["pass"]
        with open(a.out, "w") as f:
            json.dump(out, f, indent=1)
        print("verdict", "PASS" if out["pass"] else "FAIL", out["best"]["arm"], "->", a.out, flush=True)
        return
    out["pass"] = bool(verdict(out["scheme"]["d_vs_clim"]))
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print("verdict", "PASS" if out["pass"] else "FAIL (-> 0r6 tuning)", "->", a.out, flush=True)


if __name__ == "__main__":
    main()
