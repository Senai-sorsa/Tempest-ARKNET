"""s1.217 fit: near-ground wind-speed daily-cycle table (tempest/output/near_ground_cycle.py).

Truth (plan row s1.217, rule written before the build):
  10 m:  airport 10 m reports (data/raw/asos_global, years FIRST_AIRPORT..fit_last), never the mast or the lidar.
  shape with height: ERA5 10 m / 100 m winds (data/raw/era5_global, land store points of the belt, fit_last-9..fit_last).
Per belt x month group x solar-hour bin (8 bins of 3 h, reports within +-.75 h of the centre):
  cycle = mean speed in the bin - mean over the 8 bins (offsets of exposure and height cancel).
  off10  = mean over the belt's airports of (airport cycle - model 10 m cycle)
  off100 = target - model 100 m cycle; target (FORMS, all three written, chosen on the 2019-21 screen): scaled = A x ERA5 100 m
          cycle, A = airport / ERA5 10 m cycle (least squares, clipped 0..3) [OUT]; era5 = ERA5 100 m cycle [OUT_era5];
          diff = airport cycle + ERA5 (100 m - 10 m) cycle [OUT_diff]
  50 m between in log height; above 100 m off100 fades in log height to 0 at 1 km. A belt with < MIN_SITES airports: 0, untested.
Model cycle: served GlobalAtmosphere (flag off), day 15 of every month of MODEL_YEARS, one 199-member call per bin.

usage: v3_s1217_fit_cycle.py OUT.npz [--fit-last 2018] [--smoke]
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path[:0] = [os.getcwd()]
from tempest.geo.holdout import locked_mask
from tempest.output import near_ground_cycle as ngc

FIRST_AIRPORT = 2016
MIN_SITES = 8
MIN_REPORTS = 25
NB = len(ngc.BIN_H)
NZ = len(ngc.Z)
KS = .514444                                       # knots -> m/s


def stations():
    st = pd.read_csv("data/raw/asos_global/stations.csv")
    return st[~locked_mask(st.lat.to_numpy(), st.lon.to_numpy())].reset_index(drop=True)


def airport_reports(sid, lon, years):
    """-> DataFrame year month bin speed (reports within +-.75 h of a bin centre, finite speeds)"""
    fs = [f"data/raw/asos_global/{sid}/{y}.csv" for y in years]
    fs = [f for f in fs if os.path.exists(f)]
    if not fs:
        return None
    o = pd.concat([pd.read_csv(f, na_values=["M", "T"], usecols=["valid", "sknt"], low_memory=False) for f in fs])
    w = pd.to_datetime(o.valid, errors="coerce")
    s = pd.to_numeric(o.sknt, errors="coerce").to_numpy() * KS
    ok = w.notna().to_numpy() & np.isfinite(s) & (s >= 0) & (s < 75)
    w, s = w[ok], s[ok]
    if w.dt.year.max() > max(years) or w.dt.year.min() < min(years):
        k = w.dt.year.between(min(years), max(years)).to_numpy()
        w, s = w[k], s[k]
    sh = ((w.dt.hour + w.dt.minute / 60).to_numpy() + lon / 15) % 24
    b = np.round(sh / 3).astype(int) % NB
    d = np.abs(sh - ngc.BIN_H[b]); d = np.minimum(d, 24 - d)
    k = d <= .75
    return pd.DataFrame(dict(year=w.dt.year.to_numpy()[k], month=w.dt.month.to_numpy()[k], bin=b[k], speed=s[k]))


def obs_cycle(rep):
    """-> (4, NB) cycle (NaN where a month group lacks a bin with MIN_REPORTS), (4, NB) counts"""
    g = rep.assign(mg=(rep.month % 12) // 3).groupby(["mg", "bin"]).speed.agg(["mean", "size"])
    m = np.full((4, NB), np.nan); c = np.zeros((4, NB), int)
    for (mg, b), r in g.iterrows():
        m[mg, b], c[mg, b] = r["mean"], r["size"]
    m[c < MIN_REPORTS] = np.nan
    bad = ~np.isfinite(m).all(1)
    m = m - np.nanmean(m, 1, keepdims=True)
    m[bad] = np.nan
    return m, c


WBANDS = ("u|0-1 km", "v|0-1 km")                 # blend (climatology) share recorded per call (rulebook §2 blend rule)


def model_speeds(ga, lat, lon, years, seed=0, members=False, raw=False, wlog=None):
    """-> mean speed (len(years), 12, NB, NZ) at ngc.Z from the served model (flag as set by the caller);
    with members=True also the 10 m member speeds (len(years), 12, NB, 199).
    raw=True: the same draws with the climatology blend off (blend weight 0 in every band), for the blend-on / raw-off
    scoring of the rulebook §2 blend rule. wlog: a list that gets the served call's 0-1 km wind blend weights."""
    from tempest.output import global_atmosphere as gam
    M = np.zeros((len(years), 12, NB, NZ)); E = np.zeros((len(years), 12, NB, 199), np.float32) if members else None
    k = np.arange(NZ)
    keep = gam.blend_block
    if raw:
        gam.blend_block = lambda x, q, r, floor, end, col_band: (x, np.zeros(len(floor)))
    try:
        for iy, y in enumerate(years):
            for mo in range(1, 13):
                d0 = pd.Timestamp(y, mo, 15)
                for b, h in enumerate(ngc.BIN_H):
                    when = d0 + pd.Timedelta(hours=float((h - lon / 15) % 24))
                    x, info = ga.sample(lat, lon, when, 199, seed + 1000 * iy + 10 * mo + b)
                    if wlog is not None and not raw:
                        wlog.append([info["blend_w"][w] for w in WBANDS])
                    x = np.asarray(x, np.float64)
                    s = np.hypot(x[:, k], x[:, 44 + k])
                    M[iy, mo - 1, b] = s.mean(0)
                    if members:
                        E[iy, mo - 1, b] = s[:, 0]
    finally:
        gam.blend_block = keep
    return M, E


def season_cycle(M):
    """(years, 12, NB, NZ) -> (4, NB, NZ) cycle: mean over years and the group's months, minus the mean over bins"""
    m = M.mean(0)
    g = np.stack([m[[(3 * q - 1) % 12, 3 * q, 3 * q + 1]].mean(0) for q in range(4)])
    return g - g.mean(1, keepdims=True)


def era5_cycles(years, smoke=False):
    """-> (belts, 4, NB, 2) ERA5 cycle of land-point speed at 10 m and 100 m, (belts,) land points used"""
    from tempest.geo import global_store as gs
    from tempest.geo.statics import statics
    from tempest.ingest.fetch_global import CODE
    p = gs.points()
    land = statics(p["lat"], p["lon"])["lsm"] > .5
    bt = np.array([ngc.belt(a) for a in p["lat"]])
    S = np.zeros((len(ngc.BELTS) - 1, 4, NB, 2)); C = np.zeros((len(ngc.BELTS) - 1, 4, NB))
    names = [m for m in gs.months(min(years), max(years))]
    if smoke:
        names = names[::max(1, len(names) // 4)][:4]
    for name in names:
        with np.load(os.path.join(gs.STORE, f"{name}.npz")) as d:
            vt = d["valid_time"]
            gs.holdout.check(times=vt, what=f"store month {name}")
            sp = [np.hypot(d[f"u{z}"].astype(np.float32) * CODE[f"u{z}"][0], d[f"v{z}"].astype(np.float32) * CODE[f"v{z}"][0])
                  for z in ("10", "100")]
        hr = (vt - vt.astype("datetime64[D]")).astype(int).astype(float)
        sh = (hr[:, None] + p["lon"][None, :] / 15) % 24
        b = np.round(sh / 3).astype(int) % NB
        mg = (int(name[5:7]) % 12) // 3
        for bb in range(len(ngc.BELTS) - 1):
            k = land & (bt == bb)
            bi = b[:, k].ravel()
            np.add.at(C[bb, mg], bi, 1)
            for j in range(2):
                np.add.at(S[bb, mg, :, j], bi, sp[j][:, k].ravel())
    m = S / np.maximum(C, 1)[..., None]
    m[C == 0] = np.nan
    return m - np.nanmean(m, 2, keepdims=True), np.array([int((land & (bt == bb)).sum()) for bb in range(len(ngc.BELTS) - 1)])


FORMS = ("scaled", "era5", "diff")   # 100 m target: A x ERA5 c100 (the row's form) | ERA5 c100 | airport c10 + (ERA5 c100 - ERA5 c10)


def build_table(obs, mod, bel, e, min_sites=MIN_SITES, form="scaled"):
    """obs (sites, 4, NB) cycles (NaN = missing), mod (sites, 4, NB, NZ) model cycles, bel (sites,) belts,
    e (belts, 4, NB, 2) ERA5 cycles -> off (belts, 4, NB, NZ), tested (belts,), n sites (belts,), A (belts, 4)"""
    nb = len(ngc.BELTS) - 1
    off = np.zeros((nb, 4, NB, NZ)); tested = np.zeros(nb, bool); ns = np.zeros(nb, int); A = np.full((nb, 4), np.nan)
    lz = np.log10(ngc.Z)
    for bb in range(nb):
        k = bel == bb
        ns[bb] = int(np.isfinite(obs[k]).all(2).any(1).sum())
        if ns[bb] < min_sites:
            continue
        tested[bb] = True
        for q in range(4):
            v = np.isfinite(obs[k, q]).all(1)
            if v.sum() < min_sites or not np.isfinite(e[bb, q]).all():
                continue
            o = obs[k, q][v].mean(0); m = mod[k, q][v].mean(0)
            o10 = o - m[:, 0]
            e10, e100 = e[bb, q, :, 0], e[bb, q, :, 1]
            A[bb, q] = float(np.clip(o @ e10 / max(e10 @ e10, 1e-9), 0, 3))
            t100 = {"scaled": A[bb, q] * e100, "era5": e100, "diff": o + e100 - e10}[form]
            o100 = t100 - m[:, 2]
            for j, z in enumerate(ngc.Z):
                if z <= 100:
                    f = (lz[j] - 1) / (2 - 1)
                    off[bb, q, :, j] = (1 - f) * o10 + f * o100
                else:
                    off[bb, q, :, j] = o100 * ngc.fade(z)
    return off, tested, ns, A


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--fit-last", type=int, default=2018)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if a.fit_last > 2021:
        raise SystemExit("fit years end by 2021 (DEV 2022-23 is never fitted on)")
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: use a new name")
    t0 = time.time()
    from tempest.output import global_atmosphere as gam
    if gam.NEAR_GROUND_CYCLE is not None:
        raise SystemExit("fit needs the served model with NEAR_GROUND_CYCLE off")
    ga = gam.GlobalAtmosphere(threads=int(os.environ.get("THREADS", "4")))
    st = stations()
    if a.smoke:
        st = st.sample(6, random_state=0)
    ay = list(range(FIRST_AIRPORT, a.fit_last + 1))
    my = [a.fit_last - 1, a.fit_last] if not a.smoke else [a.fit_last]
    obs, mod, bel, ids = [], [], [], []
    for i, r in enumerate(st.itertuples()):
        rep = airport_reports(r.id, r.lon, ay)
        if rep is None or not len(rep):
            continue
        o, _ = obs_cycle(rep)
        if not np.isfinite(o).all(1).any():
            continue
        M, _ = model_speeds(ga, r.lat, r.lon, my, seed=17)
        obs.append(o); mod.append(season_cycle(M)); bel.append(ngc.belt(r.lat)); ids.append(r.id)
        if i % 20 == 0:
            print(f"site {i} {r.id} {time.time() - t0:.0f} s", flush=True)
    obs, mod, bel = np.array(obs), np.array(mod), np.array(bel)
    ey = list(range(a.fit_last - 9, a.fit_last + 1))
    e, nland = era5_cycles(ey, a.smoke)
    tabs = {f: build_table(obs, mod, bel, e, 2 if a.smoke else MIN_SITES, f) for f in FORMS}   # smoke: 6 sites, so 2 per belt
    off, tested, ns, A = tabs["scaled"]
    if not np.isfinite(off).all():
        raise SystemExit("non-finite offsets")
    meta = dict(rule="s1.217", fit_last=a.fit_last, airport_years=ay, model_years=my, era5_years=ey, sites=ids,
                sites_per_belt=ns.tolist(), tested=tested.tolist(), era5_land_points=nland.tolist(),
                A=np.round(A, 3).tolist(), smoke=a.smoke, secs=round(time.time() - t0))
    for f in FORMS:                                  # OUT = scaled, OUT_era5.npz, OUT_diff.npz (same fit draws)
        o_ = a.out if f == "scaled" else a.out[:-4] + f"_{f}.npz"
        if not np.isfinite(tabs[f][0]).all():
            raise SystemExit(f"non-finite offsets ({f})")
        tmp = o_[:-4] + ".tmp.npz"
        np.savez(tmp, off=tabs[f][0], z=ngc.Z, belts=ngc.BELTS, tested=tabs[f][1], meta=json.dumps(dict(meta, form=f)))
        os.replace(tmp, o_)
    np.savez(a.out[:-4] + "_diag.npz", obs=obs, mod=mod, bel=bel, era5=e)
    print(json.dumps(meta)[:2000])
    for bb in range(len(ngc.BELTS) - 1):
        print(f"belt {bb} tested {tested[bb]} sites {ns[bb]} max |off| 10 m {np.abs(off[bb, :, :, 0]).max():.2f} 100 m {np.abs(off[bb, :, :, 2]).max():.2f}")
    print(f"done {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
