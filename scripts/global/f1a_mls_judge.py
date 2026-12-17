"""V3 stage 2 S2-3 / F1a judge on independent truth: Aura MLS v5 T (36-76 km) collocated with the D6 MERRA-2 days.
Each screened MLS profile within 3 h of a MERRA-2 time (00 / 12 UTC) gets the MERRA-2 column at the nearest grid point as
input (18-34 km: what the net sees), and is scored against MLS T on the same geopotential grid (MERRA-2 H is geopotential;
MLS gph is used unconverted).

Candidates, all from the same MERRA-2 input column:
  shipped  the api chain today: blend 0.6 MSIS + 0.4 fit MLS T climatology, knot offset e-fold 10 km (knot = M2 34 km T)
  relax    F1a bar: MERRA-2 training-year climatology + knot e-fold 10 km
  net      F1a mean (CRPS with its own sd)
  m2       MERRA-2 analysis itself at 36-76 km (the ceiling the net is trained toward, not a forecast candidate)
CRPS: net Gaussian with its sd; relax Gaussian with the training residual sd; shipped / m2 deterministic (CRPS = MAE).
Paired bootstrap CI over profiles of net - shipped and net - relax, 36-76 km mean.

S2-3 rule part (set before, V3_WORKPLAN): on DEV 2022-23 the net beats the shipped chain in 36-70 km CRPS with CI < 0.
Years <= 2021 here are a pipeline / fit-year look only.

    PYTHONPATH=. python scripts/global/f1a_mls_judge.py --test
    PYTHONPATH=. python scripts/global/f1a_mls_judge.py --pt models/global/f1a/<tag>.pt --years 2004 2005 --out data/kit/v3/f1a/<tag>_mls_0405.json
"""
import argparse
import glob
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


T = _mod("f1a_train")
D6 = _mod("build_d6_clim")
E = _mod("e12e_upper_T_mls")
ZO = T.Z[T.OUT_K]
assert np.allclose(E.Z[1:22], ZO)                                       # e12e grid 34-80 km contains 36-76 km


def mls_on_gph(gph, Tm, prec, z=ZO):
    ok = np.isfinite(gph) & np.isfinite(Tm) & (prec > 0) & (Tm > 120) & (Tm < 360)
    if ok.sum() < 5:
        return np.full(len(z), np.nan)
    o = np.argsort(gph[ok])
    return np.interp(z, gph[ok][o], Tm[ok][o], left=np.nan, right=np.nan)


def nearest(lat, lon, la, lo):
    i = int(np.argmin(np.abs(lat - la)))
    j = int(np.argmin(np.abs(((lon - lo + 180) % 360) - 180)))
    return i * lon.size + j


def collect(mls_dir, m2_dir, years, per_day, seed, msis_col, Cm):
    """-> dict of arrays: X (n, 5, Z) M2 columns, lat, lon, month, doy, hour, y_mls (n, 21), shipped (n, 21)."""
    import xarray as xr
    rng = np.random.default_rng(seed)
    out = {k: [] for k in ("X", "lat", "lon", "month", "doy", "hour", "year", "y", "shipped")}
    for f in sorted(glob.glob(os.path.join(mls_dir, "*.npz"))):
        y, doy, m = E.day_info(f)
        if not (years[0] <= y <= years[1]) or y > 2023:
            continue
        date = np.datetime64(f"{y}-01-01") + np.timedelta64(doy - 1, "D")
        p2 = os.path.join(m2_dir, str(date).replace("-", "") + ".nc4")
        if not os.path.exists(p2):
            continue
        z = np.load(f, allow_pickle=False)
        if "T" not in z.files:
            continue
        d = {k: z[k] for k in z.files}
        idx = np.flatnonzero(E.screen(d))
        if len(idx) > per_day:
            idx = np.sort(rng.choice(idx, per_day, replace=False))
        if not len(idx):
            continue
        with xr.open_dataset(p2) as ds:
            m2h = ds["time"].values.astype("datetime64[s]")
        res, lat, lon = D6.read_day(p2)
        for i in idx:
            t = E.TAI93 + np.timedelta64(int(d["time_tai93"][i]), "s")
            dt = np.abs((m2h - t).astype(float)) / 3600.0
            k = int(np.argmin(dt))
            if dt[k] > 3.0:
                continue
            la, lo = float(d["lat"][i]), float(d["lon"][i])
            col = res[k][[0, 1, 2, 3, 5]][:, :, nearest(lat, lon, la, lo)]          # (5, Z)
            if not np.isfinite(col[:3, T.Z <= 34_000]).all():
                continue
            g = mls_on_gph(d["gph_m"][i].astype(float), d["T"][i].astype(float), d["T_prec"][i].astype(float))
            if np.isfinite(g).sum() < 8:
                continue
            tk = col[0, T.Z == 34_000][0]
            sh = E.candidates(tk, msis_col(E.Z, la, lo, t)["T"], E.clim_at(Cm, m, la))["blend40_e10"][1:22]
            out["X"].append(col.astype(np.float32)); out["lat"].append(la); out["lon"].append(lo)
            out["month"].append(m); out["doy"].append(doy - 1); out["year"].append(y); out["hour"].append(int(m2h[k].astype("datetime64[h]").astype(int) % 24))
            out["y"].append(g); out["shipped"].append(sh)
        print(f"  {os.path.basename(f)}: {len(out['y'])} collocated so far", flush=True)
    a = {k: np.array(v) for k, v in out.items()}
    a["lat"], a["lon"] = a["lat"].astype(np.float32), a["lon"].astype(np.float32)
    a["month"], a["hour"], a["doy"] = a["month"].astype(np.int8), a["hour"].astype(np.int8), a["doy"].astype(np.float32)
    a["year"] = a["year"].astype(np.int16)
    return a


def band_scores(err_abs, crps, ok):
    out = {}
    for lo, hi in ((36_000.0, 50_000.0), (50_000.0, 64_000.0), (66_000.0, 76_000.0), (36_000.0, 70_000.0), (36_000.0, 76_000.0)):
        k = (ZO >= lo) & (ZO <= hi)
        m = ok[:, k]
        out[f"{lo / 1000:.0f}-{hi / 1000:.0f}"] = (float(err_abs[:, k][m].mean()), float(crps[:, k][m].mean()), int(m.sum()))
    return out


def per_profile(c, ok, lo=36_000.0, hi=70_000.0):
    k = (ZO >= lo) & (ZO <= hi)
    with np.errstate(invalid="ignore"):
        return np.nanmean(np.where(ok[:, k], c[:, k], np.nan), 1)


def boot(d, n=2000, seed=0):
    d = d[np.isfinite(d)]
    r = np.random.default_rng(seed)
    m = np.array([d[r.integers(0, d.size, d.size)].mean() for _ in range(n)])
    return [float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def selftest():
    gph = np.linspace(30_000, 90_000, 40)
    g = mls_on_gph(gph, 200 + 0.001 * gph, np.ones(40))
    assert np.allclose(g, 200 + 0.001 * ZO)
    lat, lon = np.arange(-90, 90.1, 2.0), np.arange(-180, 180, 2.5)
    j = nearest(lat, lon, 10.9, 179.0)
    assert lat[j // lon.size] == 10.0 and lon[j % lon.size] == -180.0, (lat[j // lon.size], lon[j % lon.size])   # 179E wraps to 180
    ok = np.ones((3, ZO.size), bool)
    assert band_scores(np.ones((3, ZO.size)), np.zeros((3, ZO.size)), ok)["36-76"][:2] == (1.0, 0.0)
    print("f1a_mls_judge selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pt", required=False)
    ap.add_argument("--years", nargs=2, type=int, default=[2004, 2005])
    ap.add_argument("--mls", default="data/raw/sat_d8/mls")
    ap.add_argument("--m2", default="data/raw/merra2_d6")
    ap.add_argument("--clim", default="data/kit/v3/e12/e12e_mls_v3_clim.npz")
    ap.add_argument("--per-day", type=int, default=150)
    ap.add_argument("--out", default=None)
    ap.add_argument("--sd-scale", default=None, help="opt-in: f1a_calib.py JSON; net T sd *= k (adds net_raw + CI net - net_raw)")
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
    c = collect(a.mls, a.m2, a.years, a.per_day, 31, lambda z, la, lo, t: column(z, la, lo, t), Cm)
    n = len(c["y"])
    print(f"{n} collocated MLS profiles, years {a.years}", flush=True)
    if n < 100:
        sys.exit("too few collocations")
    rx, mu, sd = T.predict(a.pt, c)
    rx, mu, sd = rx[:, 0], mu[:, 0], sd[:, 0]                               # T only
    sd_raw = None
    if a.sd_scale:
        with open(a.sd_scale) as f:
            sd_raw, sd = sd, sd * np.asarray(json.load(f)["k"], float)[0]
    import torch
    ck = torch.load(a.pt, weights_only=False)
    y = c["y"]
    ok = np.isfinite(y)
    m2 = c["X"][:, 0, T.OUT_K]
    ok &= np.isfinite(m2)
    # relax sd: the model's training residual scale for T (rs = per-output sd of the residual from relax)
    sd_rx = np.broadcast_to(ck["rs"].reshape(3, -1)[0], rx.shape)
    yy = np.nan_to_num(y)
    cand = {"shipped": (np.abs(c["shipped"] - y), np.abs(c["shipped"] - y)),
            "relax": (np.abs(rx - y), T.crps_gauss(rx, sd_rx, yy)),
            "net": (np.abs(mu - y), T.crps_gauss(mu, sd, yy)),
            "m2": (np.abs(m2 - y), np.abs(m2 - y))}
    if sd_raw is not None:
        cand["net_raw"] = (np.abs(mu - y), T.crps_gauss(mu, sd_raw, yy))
    res = {"pt": a.pt, "years": a.years, "n": n, "scores": {}, "ci_36_70_crps": {}}
    if a.sd_scale:
        res["sd_scale"] = a.sd_scale
    for nm, (e, cr) in cand.items():
        res["scores"][nm] = band_scores(np.nan_to_num(e), np.nan_to_num(cr), ok)
        print(f"{nm:8s} " + "  ".join(f"{b} {v[0]:.2f}/{v[1]:.2f}" for b, v in res["scores"][nm].items()), flush=True)
    pn = per_profile(cand["net"][1], ok)
    for ref in ("shipped", "relax") + (("net_raw",) if sd_raw is not None else ()):
        res["ci_36_70_crps"][f"net-{ref}"] = boot(pn - per_profile(cand[ref][1], ok))
        print(f"net - {ref} 36-70 km CRPS: {res['ci_36_70_crps'][f'net-{ref}']}", flush=True)
    sp = np.nanmean(np.where(ok, sd, np.nan)); rm = np.sqrt(np.nanmean(np.where(ok, (mu - y) ** 2, np.nan)))
    res["net_spread_skill"] = float(sp / rm)
    print(f"net spread / skill vs MLS {res['net_spread_skill']:.2f} (MLS noise inflates skill error)")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
