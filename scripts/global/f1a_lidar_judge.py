"""V3 S2-3 / F1a judge on NDACC Rayleigh lidar T (0ql): truth that is not assimilated into MERRA-2 (unlike MLS after
2004). Each lidar profile (mean time) gets the MERRA-2 column from the D6L site pull (fetch_d6l_lidar_sites.py, all 8
three-hourly times, nearest grid point, nearest time within 1.5 h) as input; scored against the lidar T converted from
geometric altitude to geopotential height (MERRA-2 H is geopotential) on the 36-76 km output grid.

Candidates as f1a_mls_judge.py: shipped (api chain blend40_e10), relax, net (Gaussian CRPS with its sd, optionally sd * k
from f1a_calib.py via --sd-scale), m2 (MERRA-2 itself, the ceiling). Paired bootstrap CI over profiles, 36-70 km. A UTC-hour net (trained on 00 / 12 UTC only) gets the nearer of
00 / 12 as its hour input; an lst net (--time-feat lst) gets the true hour.

0ql rule (set before, V3_WORKPLAN): DEV 2022-23 lidar net beats shipped AND relax in 36-70 km CRPS with CI < 0 = PASS;
fewer than 100 profiles = report only (underpowered). Years <= 2021 are a pipeline look only.

    PYTHONPATH=. python scripts/global/f1a_lidar_judge.py --test
    PYTHONPATH=. python scripts/global/f1a_lidar_judge.py --pt models/global/f1a/f1a_s23_d.pt --years 2022 2023 \
        --sd-scale data/kit/v3/f1a/f1a_s23_d_sdk_2021.json --out data/kit/v3/f1a/f1a_s23_d_lidar_dev.json
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RE = 6_371_000.0


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


J = _mod("f1a_mls_judge")
T, D6, E = J.T, J.D6, J.E
L = _mod("e12a_upper_T_lidar")
ZO = J.ZO


def lidar_on_gph(z, Tk, zo=ZO):
    """geometric altitude (m) lidar T -> T on geopotential zo (NaN outside the profile or across gaps > 3 km)."""
    h = z.astype(float) * RE / (RE + z.astype(float))
    o = np.argsort(h)
    h, Tk = h[o], Tk[o].astype(float)
    ok = np.isfinite(Tk) & (Tk > 100) & (Tk < 400)
    h, Tk = h[ok], Tk[ok]
    if len(h) < 5:
        return np.full(len(zo), np.nan)
    g = np.interp(zo, h, Tk, left=np.nan, right=np.nan)
    j = np.clip(np.searchsorted(h, zo), 1, len(h) - 1)
    g[(h[j] - h[j - 1]) > 3_000.0] = np.nan
    return g


def collect(lid, d6l, years, msis_col, Cm):
    out = {k: [] for k in ("X", "lat", "lon", "month", "doy", "hour", "year", "y", "shipped", "site")}
    cache = {}
    miss = 0
    for i in np.flatnonzero((lid["year"] >= years[0]) & (lid["year"] <= years[1])):
        if lid["year"][i] > 2023:
            continue
        s, t = str(lid["site"][i]), lid["time"][i].astype("datetime64[s]")
        p = os.path.join(d6l, f"{s}_{str(t.astype('datetime64[D]')).replace('-', '')}.nc4")
        if not os.path.exists(p):
            miss += 1
            continue
        if p not in cache:
            import xarray as xr
            with xr.open_dataset(p) as ds:
                h = ds["time"].values.astype("datetime64[s]")
            cache = {p: (h,) + D6.read_day(p)}                           # one night at a time (profiles are date-sorted per site)
        m2h, res, la_g, lo_g = cache[p]
        dt = np.abs((m2h - t).astype(float)) / 3600.0
        k = int(np.argmin(dt))
        if dt[k] > 1.5:
            continue
        la, lo = float(lid["lat"][i]), float(((lid["lon"][i] + 180.0) % 360.0) - 180.0)
        col = res[k][[0, 1, 2, 3, 5]][:, :, J.nearest(la_g, lo_g, la, lo)]
        if not np.isfinite(col[:3, T.Z <= 34_000]).all():
            continue
        g = lidar_on_gph(lid["z"][lid["s"][i]:lid["e"][i]], lid["T"][lid["s"][i]:lid["e"][i]])
        if np.isfinite(g).sum() < 5:
            continue
        mo = int(t.astype("datetime64[M]").astype(int) % 12)
        tk = col[0, T.Z == 34_000][0]
        sh = E.candidates(tk, msis_col(E.Z, la, lo, t)["T"], E.clim_at(Cm, mo, la))["blend40_e10"][1:22]
        out["X"].append(col.astype(np.float32)); out["lat"].append(la); out["lon"].append(lo); out["month"].append(mo)
        out["doy"].append(int((t.astype("datetime64[D]") - t.astype("datetime64[Y]").astype("datetime64[D]")).astype(int)))
        out["hour"].append(int(m2h[k].astype("datetime64[h]").astype(int) % 24)); out["year"].append(int(lid["year"][i]))
        out["y"].append(g); out["shipped"].append(sh); out["site"].append(s)
    print(f"  {miss} profiles without a D6L file", flush=True)
    a = {k: np.array(v) for k, v in out.items()}
    if len(a["y"]):
        a["lat"], a["lon"] = a["lat"].astype(np.float32), a["lon"].astype(np.float32)
        a["month"], a["hour"], a["doy"] = a["month"].astype(np.int8), a["hour"].astype(np.int8), a["doy"].astype(np.float32)
        a["year"] = a["year"].astype(np.int16)
    return a


def utc_hour_feed(h):
    """hour -> 0 or 12, the nearer D6 analysis hour (18-05 UTC -> 0, 06-17 -> 12)."""
    h = np.asarray(h) % 24
    return np.where((h >= 6) & (h < 18), 12, 0).astype(np.int8)


def selftest():
    assert list(utc_hour_feed([0, 3, 5, 6, 12, 17, 18, 21])) == [0, 0, 0, 12, 12, 12, 0, 0]
    z = np.arange(30_000.0, 90_001.0, 300.0)
    g = lidar_on_gph(z, 200.0 + z / 1000.0)
    h60 = 60_000.0                                                          # geopotential 60 km is geometric ~60.57 km
    zg = h60 * RE / (RE - h60)
    assert abs(g[ZO == h60][0] - (200.0 + zg / 1000.0)) < 1e-3, g[ZO == h60]
    zz = z.copy(); zz[(zz > 50_000) & (zz < 55_000)] = np.nan
    g2 = lidar_on_gph(np.where(np.isfinite(zz), zz, 0.0), np.where(np.isfinite(zz), 250.0, np.nan))
    assert np.isnan(g2[ZO == 52_000.0][0]) and np.isfinite(g2[ZO == 40_000.0][0])
    print("f1a_lidar_judge selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pt")
    ap.add_argument("--years", nargs=2, type=int, default=[2022, 2023])
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--d6l", default="data/raw/merra2_d6l")
    ap.add_argument("--clim", default="data/kit/v3/e12/e12e_mls_v3_clim.npz")
    ap.add_argument("--sd-scale", default=None)
    ap.add_argument("--out")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        return
    if a.years[1] > 2023:
        sys.exit("years > 2023 are locked")
    if not a.pt or not a.out or os.path.exists(a.out):
        sys.exit("give --pt and a new --out")
    from tempest.output.upper_msis import column
    Cm = np.load(a.clim)["T"].astype(float)
    c = collect(L.load_lidar(a.lidar), a.d6l, a.years, lambda z, la, lo, t: column(z, la, lo, t), Cm)
    n = len(c["y"])
    print(f"{n} collocated lidar profiles, years {a.years}, sites {dict(zip(*np.unique(c['site'], return_counts=True))) if n else {}}", flush=True)
    if n < 20:
        sys.exit("too few collocations")
    import torch
    ck = torch.load(a.pt, weights_only=False)
    tf = ck.get("time_feat", "utc")
    if tf == "utc":                       # a UTC-hour net saw 00 / 12 UTC only (sin hour = 0): feed the nearer of the two
        c["hour"] = utc_hour_feed(c["hour"])
    rx, mu, sd = T.predict(a.pt, c)
    rx, mu, sd = rx[:, 0], mu[:, 0], sd[:, 0]
    sd_raw = None
    if a.sd_scale:
        with open(a.sd_scale) as f:
            sd_raw, sd = sd, sd * np.asarray(json.load(f)["k"], float)[0]
    y = c["y"]
    m2 = c["X"][:, 0, T.OUT_K]
    ok = np.isfinite(y) & np.isfinite(m2)
    sd_rx = np.broadcast_to(ck["rs"].reshape(3, -1)[0], rx.shape)
    yy = np.nan_to_num(y)
    cand = {"shipped": (np.abs(c["shipped"] - y), np.abs(c["shipped"] - y)),
            "relax": (np.abs(rx - y), T.crps_gauss(rx, sd_rx, yy)),
            "net": (np.abs(mu - y), T.crps_gauss(mu, sd, yy)),
            "m2": (np.abs(m2 - y), np.abs(m2 - y))}
    if sd_raw is not None:
        cand["net_raw"] = (np.abs(mu - y), T.crps_gauss(mu, sd_raw, yy))
    res = {"pt": a.pt, "years": a.years, "n": n, "sd_scale": a.sd_scale, "time_feat": tf, "scores": {}, "ci_36_70_crps": {},
           "underpowered": bool(n < 100)}
    for nm, (e, cr) in cand.items():
        res["scores"][nm] = J.band_scores(np.nan_to_num(e), np.nan_to_num(cr), ok)
        print(f"{nm:8s} " + "  ".join(f"{b} {v[0]:.2f}/{v[1]:.2f}" for b, v in res["scores"][nm].items()), flush=True)
    pn = J.per_profile(cand["net"][1], ok)
    for ref in ("shipped", "relax", "m2") + (("net_raw",) if sd_raw is not None else ()):
        res["ci_36_70_crps"][f"net-{ref}"] = J.boot(pn - J.per_profile(cand[ref][1], ok))
        print(f"net - {ref} 36-70 km CRPS: {res['ci_36_70_crps'][f'net-{ref}']}", flush=True)
    sp = np.nanmean(np.where(ok, sd, np.nan)); rm = np.sqrt(np.nanmean(np.where(ok, (mu - y) ** 2, np.nan)))
    res["net_spread_skill"] = float(sp / rm)
    print(f"net spread / skill vs lidar {res['net_spread_skill']:.2f}")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
