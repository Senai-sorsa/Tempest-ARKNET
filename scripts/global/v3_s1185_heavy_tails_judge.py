"""V3 s1.185: calm and stormy members at 19-34 km (opt-in: StratExt(tails=...), api.STRAT_TAILS).

RULE (plan s1.185, set 2026-12-23 before any served run):
  R1 flag off bit for bit (api.STRAT_TAILS None by default; the served sampler equals StratExt(tails=None); a fixed monte_carlo is
     unchanged after the judge) and tests/test_v3_s1185_heavy_tails.py green;
  R2 means of members unchanged within sampling error (each belt x variable group: mean shift on - off in sd units within 4 SE, and the
     rms shift per cell not above 1.25 x its sampling size);
  Part A, balloons 2020-21 through the served sampler (models/global/strat_v1, true 16-18 km inputs, monthly QBO as served, M >= 400
  members, same seed off and on; M = 3999 and the 99.8 % range = 4th lowest to 4th highest member, which perfect members miss exactly
  .2 % of the time - the linear quantile of 400 members is missed .70 % of the time by perfect members, over the .5 % limit), belt (<25, 25-50, >50 deg) x variable (u, v, T) groups, 20-34 km pooled:
    R3 share of balloons beyond the members' 99.8 % range (.1 - 99.9 % points) not above .5 % in >= 8 of 9 groups, and below the
       flag-off share in every group where that is above .3 %;
    R4 pinball loss at the .1 / 99.9 % points (in units of the predicted sd), pooled, >= 3 % better, station-block 95 % range below 0;
    R5 CRPS (same units, pooled) not worse by more than .2 %;
  Part B, the served path (api.monte_carlo, extension balloon_msis_f1a, n 96, seeds 6 and 7, STRAT_TAILS off vs on):
    R6 F1a T CRPS 36-76 km (SABER + MLS DEV 2022-23, NDACC lidar 2019-23 nights) and u CRPS 36-60 km (balance wind, DEV 2022-23,
       |lat| >= 15) not worse by more than .2 %. Read as two pooled numbers (T over its three instruments, u), each the sum of CRPS
       on over off over both seeds; each instrument and seed is printed.
Usage: PYTHONPATH=. python -W ignore scripts/global/v3_s1185_heavy_tails_judge.py --out FILE.json [--skip-b] [--per-belt N] [--members M]"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, HERE]
from tempest.output import heavy_tails as HT  # noqa: E402
from tempest.output.strat_ext import EXT_M, VARS, StratExt  # noqa: E402

TAILS = "docs/ideas/upper_levels_2026-12-22/scripts_extremes/tails.npz"
BELTS = ("<25", "25-50", ">50")
NE = len(EXT_M)
K20 = EXT_M >= 20_000                     # 20-34 km pooled


def D_mod(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def prof_check(api):
    site = api.LaunchSite("chk", 30.0, -100.0, 0.0)
    t = pd.Timestamp(2019, 3, 1, 0, 30, tz="UTC")
    return api.monte_carlo(site, t, tz="UTC", n=8, seed=0, top_m=80_000, step_m=1000, extension="balloon_msis_f1a").runs


def qbo_hard(tab, t):
    """the served monthly QBO (month <= the record's last month): value of the month the time falls in."""
    s0 = tab.index.values.astype("datetime64[m]").astype(float)
    V = tab[["qbo30", "qbo50"]].to_numpy(float)
    return V[np.searchsorted(s0, np.asarray(t, "datetime64[m]").astype(float), "right") - 1]


def crps_sorted(X, y):
    """ensemble CRPS per cell; X (..., M) sorted along the last axis, y (...)."""
    M = X.shape[-1]
    w = (2 * np.arange(1, M + 1) - M - 1) / M ** 2
    return np.abs(X - y[..., None]).mean(-1) - (X * w).sum(-1)


def pin(y, q, tau):
    return (tau - (y < q)) * (y - q)


def balloons(a, api):
    tab = api._qbo_table()
    d = dict(np.load(os.path.join(ROOT, "data/train/strat_rows.npz")))
    H, t = d["heights"], d["time"]
    yr = t.astype("datetime64[Y]").astype(int) + 1970
    hj = [int(np.flatnonzero(H == h)[0]) for h in (16e3, 17e3, 18e3, *EXT_M)]
    Y = np.stack([d[v][:, hj].astype(np.float32) for v in VARS], 1)
    Y[Y < -9000] = np.nan
    Y /= 10
    la = np.abs(d["lat"])
    ok = (yr >= 2020) & (yr <= 2021) & np.isfinite(Y[:, :, :3]).all((1, 2)) & np.isfinite(Y[:, :, 3:][:, :, K20]).any((1, 2))
    belt = np.digitize(la, [25, 50])
    rng = np.random.default_rng(1185)
    k = np.sort(np.concatenate([rng.choice(np.flatnonzero(ok & (belt == b)), min(a.per_belt, int((ok & (belt == b)).sum())),
                                           replace=False) for b in range(3)]))
    Y, belt = Y[k], belt[k]
    st = d["st"][k]
    lat, lon, elev, tt = d["lat"][k].astype(float), d["lon"][k].astype(float), d["elev"][k].astype(float), t[k].astype("datetime64[m]")
    assert yr[k].min() >= 2020 and yr[k].max() <= 2021
    assert (tt.astype("datetime64[M]") <= np.datetime64(tab.index[-1].to_period("M").to_timestamp(), "M")).all()
    del d
    Q = qbo_hard(tab, tt)
    off = api._strat_ext(api.STRAT_BUNDLE)
    on = StratExt(os.path.join(ROOT, api.STRAT_BUNDLE), tails=os.path.join(ROOT, TAILS))
    assert off.tails is None and on.tails is not None
    M, B = a.members, len(k)
    r = int(round(.001 * (M + 1)))
    assert r >= 1 and abs(.001 * (M + 1) - r) < 1e-9, "members + 1 must be a multiple of 1000 (exact 99.8 % order statistics)"
    acc = {f: np.zeros((B, 3)) for f in ("n", "out_off", "out_on", "pin_off", "pin_on", "crps_off", "crps_on", "shift", "shift2", "se2")}
    t0 = time.time()
    for i in range(B):
        top = {v: np.repeat(Y[i:i + 1, j, :3].astype(float), M, 0) for j, v in enumerate(VARS)}
        q = np.repeat(Q[i:i + 1], M, 0)
        args = (lat[i], lon[i], tt[i], elev[i], top, q)
        sd = off.predict(__import__("tempest.output.strat_ext", fromlist=["features"]).features(*args))[1][0]
        x, w = off.sample(*args, seed=10_000 + i), on.sample(*args, seed=10_000 + i)
        for j, v in enumerate(VARS):
            y = Y[i, j, 3:].astype(float)
            g = K20 & np.isfinite(y)
            if not g.any():
                continue
            s = sd[j * NE:(j + 1) * NE][g]
            Xo, Xn = np.sort(x[v][:, g].T, 1), np.sort(w[v][:, g].T, 1)
            yy = y[g]
            for arm, X in (("off", Xo), ("on", Xn)):
                lo, hi = X[:, r - 1], X[:, M - r]
                acc[f"out_{arm}"][i, j] = ((yy < lo) | (yy > hi)).sum()
                acc[f"pin_{arm}"][i, j] = ((pin(yy, lo, .001) + pin(yy, hi, .999)) / s).sum()
                acc[f"crps_{arm}"][i, j] = (crps_sorted(X, yy) / s).sum()
            dm = (w[v][:, g] - x[v][:, g]) / s                       # members, cells: (m - 1) sd z / sd
            acc["shift"][i, j] = dm.mean(0).sum()
            acc["shift2"][i, j] = (dm.mean(0) ** 2).sum()
            acc["se2"][i, j] = (dm.var(0, ddof=1) / M).sum()
            acc["n"][i, j] = g.sum()
        if i % 2000 == 0:
            print(f"  balloon {i + 1}/{B} {time.time() - t0:.0f}s", flush=True)
    # off arm is the served sampler bit for bit
    chk = StratExt(os.path.join(ROOT, api.STRAT_BUNDLE), tails=None)
    top = {v: np.repeat(Y[:1, j, :3].astype(float), 64, 0) for j, v in enumerate(VARS)}
    same = all(np.array_equal(chk.sample(lat[0], lon[0], tt[0], elev[0], top, np.repeat(Q[:1], 64, 0), seed=5)[v],
                              off.sample(lat[0], lon[0], tt[0], elev[0], top, np.repeat(Q[:1], 64, 0), seed=5)[v]) for v in VARS)
    res = {"balloons": int(B), "members": M, "order_stat": r, "stations": int(len(np.unique(st))), "off_is_served": bool(same), "groups": {}}
    ust, inv = np.unique(st, return_inverse=True)
    wb = np.random.default_rng(0).multinomial(len(ust), np.full(len(ust), 1 / len(ust)), a.n_boot)
    S = {f: np.stack([np.bincount(inv, acc[f][:, j], len(ust)) for j in range(3)], 1) for f in acc}   # (stations, 3 vars)
    for b in range(3):
        mb = belt == b
        for j, v in enumerate(VARS):
            n = acc["n"][mb, j].sum()
            if n == 0:
                continue
            sh = acc["shift"][mb, j].sum() / n
            se_mean = np.sqrt(acc["se2"][mb, j].sum()) / n
            res["groups"][f"{BELTS[b]} {v}"] = {
                "cells": int(n), "share_off": float(acc["out_off"][mb, j].sum() / n), "share_on": float(acc["out_on"][mb, j].sum() / n),
                "pin": float(acc["pin_on"][mb, j].sum() / acc["pin_off"][mb, j].sum() - 1),
                "crps": float(acc["crps_on"][mb, j].sum() / acc["crps_off"][mb, j].sum() - 1),
                "shift": float(sh), "shift_se": float(se_mean),
                "shift_rms_ratio": float(np.sqrt(acc["shift2"][mb, j].sum() / acc["se2"][mb, j].sum()))}
    P = (wb @ S["pin_on"].sum(1)) / (wb @ S["pin_off"].sum(1)) - 1
    C = (wb @ S["crps_on"].sum(1)) / (wb @ S["crps_off"].sum(1)) - 1
    res["pin"] = [float(acc["pin_on"].sum() / acc["pin_off"].sum() - 1), float(np.percentile(P, 2.5)), float(np.percentile(P, 97.5))]
    res["crps"] = [float(acc["crps_on"].sum() / acc["crps_off"].sum() - 1), float(np.percentile(C, 2.5)), float(np.percentile(C, 97.5))]
    res["secs"] = round(time.time() - t0)
    for key, g in res["groups"].items():
        print(f"  {key:8s} cells {g['cells']:7d} beyond 99.8 % off {100 * g['share_off']:.2f} on {100 * g['share_on']:.2f} % | pin "
              f"{100 * g['pin']:+.1f} % | crps {100 * g['crps']:+.2f} % | mean shift {g['shift']:+.4f} (se {g['shift_se']:.4f}) "
              f"rms/se {g['shift_rms_ratio']:.2f}", flush=True)
    print(f"  pooled pin {100 * res['pin'][0]:+.2f} % [{100 * res['pin'][1]:+.2f}, {100 * res['pin'][2]:+.2f}] | crps "
          f"{100 * res['crps'][0]:+.3f} % [{100 * res['crps'][1]:+.3f}, {100 * res['crps'][2]:+.3f}] | {B} balloons, "
          f"{res['stations']} stations, M {M}, {res['secs']} s", flush=True)
    return res


def part_b(a):
    from tempest_arknet import api
    M = D_mod("v3_s1177_tcurve_judge")
    from tempest.output import upper_f1a as uf
    zo = uf.Z[uf.OUT_K].astype(float)
    zg = uf.geometric(zo)
    zT, zU = (zo >= 36_000) & (zo <= 76_000), (zo >= 36_000) & (zo <= 60_000)
    cases = M.saber_cases(a.n_saber, 31)
    cases += M.lidar_cases(a.lidar, zo, 2019, 2023, 0, a.n_lidar, 32)
    cases += M.J.mls_cases(a.mls_cache, a.n_mls, 33)
    for c in cases:
        assert pd.Timestamp(c[3]).year <= 2023 and (c[0].startswith("lidar") or pd.Timestamp(c[3]).year >= 2022)
    bw = dict(np.load(os.path.join(ROOT, "data/kit/v3/d8/balance_wind_dev_v2.npz")))
    pos = {int(x): i for i, x in enumerate(bw["day"])}
    pool = []
    for s, la, lo, t, _ in M.saber_cases(10 ** 9, 41):
        t = pd.Timestamp(t)
        p = pos.get(t.year * 1000 + t.dayofyear)
        if p is None or abs(la) < 15:
            continue
        L = np.deg2rad(lo)
        jb = int(np.argmin(np.abs(bw["lat"] - la)))
        x = bw["uc"][p, :, jb] @ np.array([1, np.cos(L), np.sin(L), np.cos(2 * L), np.sin(2 * L)])
        z = bw["z_km"][p, :, jb] * 1e3
        k = np.isfinite(x) & np.isfinite(z)
        if k.sum() > 3:
            y = np.interp(zg, z[k][np.argsort(z[k])], x[k][np.argsort(z[k])], left=np.nan, right=np.nan)
            if np.isfinite(y[zU]).sum() > 5:
                pool.append(("balance", la, lo, t, y))
    pick = np.sort(np.random.default_rng(42).choice(len(pool), min(a.n_bal, len(pool)), replace=False))
    allc = [("T",) + c for c in cases] + [("u",) + pool[i] for i in pick]
    print(f"part B cases: {len(allc)} (T {len(cases)}, u balance {len(pick)} of {len(pool)})", flush=True)
    arms = {"off": None, "on": os.path.join(ROOT, TAILS)}
    rec = {(arm, sd): [] for arm in arms for sd in a.seeds}
    src, nbad, t0 = [], 0, time.time()
    for k, (var, s, la, lo, t, y) in enumerate(allc):
        site = api.LaunchSite("judge", la, lo, 0.0)
        tu = pd.Timestamp(t).tz_localize("UTC") if pd.Timestamp(t).tzinfo is None else pd.Timestamp(t)
        band = zT if var == "T" else zU
        try:
            r = {}
            for arm, tl in arms.items():
                api.STRAT_TAILS = tl
                for sd in a.seeds:
                    mc = api.monte_carlo(site, tu, tz="UTC", n=a.n, seed=sd, top_m=80_000, step_m=1000, extension="balloon_msis_f1a")
                    alt = mc.mean["alt_m"].to_numpy()
                    X = np.asarray(mc.values("temp" if var == "T" else "u"), float)
                    r[(arm, sd)] = float(np.nanmean(M.crps_ens(np.array([np.interp(zg, alt, row) for row in X]), y)[band]))
        except Exception as e:
            nbad += 1
            print(f"  case {k} {s} {t} failed: {type(e).__name__}: {e}", flush=True)
            continue
        finally:
            api.STRAT_TAILS = None
        for key, c in r.items():
            rec[key].append(c)
        src.append(f"{var}|{s.split(':')[0]}")
        if k % 250 == 0:
            print(f"  {k + 1}/{len(allc)} {time.time() - t0:.0f}s", flush=True)
    src = np.array(src)
    R = {key: np.array(v) for key, v in rec.items()}
    out = {"n_cases": int(len(src)), "failed": nbad, "sets": {}, "pooled": {}, "secs": round(time.time() - t0)}
    for nm in sorted(set(src)):
        sel = (src == nm) & np.all([np.isfinite(R[key]) for key in R], 0)
        out["sets"][nm] = {"n": int(sel.sum()), **{str(sd): float(R[("on", sd)][sel].sum() / R[("off", sd)][sel].sum() - 1) for sd in a.seeds}}
        print(f"  {nm:12s} n {sel.sum():5d} " + " ".join(f"seed {sd} {100 * out['sets'][nm][str(sd)]:+.3f} %" for sd in a.seeds), flush=True)
    rng = np.random.default_rng(3)
    for nm, pre in (("T", "T|"), ("u", "u|")):
        sel = np.char.startswith(src, pre) & np.all([np.isfinite(R[key]) for key in R], 0)
        on = sum(R[("on", sd)][sel] for sd in a.seeds)
        of = sum(R[("off", sd)][sel] for sd in a.seeds)
        ii = rng.integers(0, len(on), (a.n_boot, len(on)))
        b = on[ii].sum(1) / of[ii].sum(1) - 1
        out["pooled"][nm] = [float(on.sum() / of.sum() - 1), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5)), int(sel.sum())]
        print(f"  pooled {nm}: on vs off {100 * out['pooled'][nm][0]:+.3f} % [{100 * out['pooled'][nm][1]:+.3f}, "
              f"{100 * out['pooled'][nm][2]:+.3f}] n {sel.sum()}", flush=True)
    return out


def verdict(res):
    A = res["A"]
    G = A["groups"]
    chk = {"R1 off bit for bit": bool(res["default_bit_for_bit"] and A["off_is_served"] and res.get("pytest_ok", True)),
           "R2 means": all(abs(g["shift"]) <= 4 * g["shift_se"] + 1e-4 and g["shift_rms_ratio"] <= 1.25 for g in G.values()),
           "R3a <= .5 % in >= 8 of 9": len(G) == 9 and sum(g["share_on"] <= .005 for g in G.values()) >= 8,
           "R3b below off where off > .3 %": all(g["share_on"] < g["share_off"] for g in G.values() if g["share_off"] > .003),
           "R4 pin <= -3 %, CI < 0": A["pin"][0] <= -.03 and A["pin"][2] < 0,
           "R5 crps <= +.2 %": A["crps"][0] <= .002}
    if "B" in res:
        chk["R6 F1a T <= +.2 %"] = res["B"]["pooled"]["T"][0] <= .002
        chk["R6 F1a u <= +.2 %"] = res["B"]["pooled"]["u"][0] <= .002
        chk["R6 no failed cases"] = res["B"]["failed"] == 0
    return chk


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--members", type=int, default=3999)
    ap.add_argument("--per-belt", type=int, default=6000)
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--skip-b", action="store_true", help="smoke only: part A")
    ap.add_argument("--no-pytest", action="store_true")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--mls-cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--n-saber", type=int, default=1000)
    ap.add_argument("--n-lidar", type=int, default=600)
    ap.add_argument("--n-mls", type=int, default=1000)
    ap.add_argument("--n-bal", type=int, default=1000)
    ap.add_argument("--n", type=int, default=96)
    ap.add_argument("--seeds", type=int, nargs="+", default=[6, 7])
    a = ap.parse_args()
    out = os.path.join(ROOT, a.out)
    if os.path.exists(out):
        sys.exit(f"{a.out} exists; never overwritten - pick a new --out")
    assert a.members >= 400 or a.skip_b, "rule asks for >= 400 members"
    os.environ.pop("TEMPEST_FINAL_GLOBAL", None)
    t0 = time.time()
    from tempest_arknet import api
    assert api.STRAT_TAILS is None and api.STRAT_LINKS is None
    res = {"tails": TAILS, "bundle": api.STRAT_BUNDLE}
    if not a.no_pytest:
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests/test_v3_s1185_heavy_tails.py"], cwd=ROOT, capture_output=True, text=True)
        res["pytest_ok"] = p.returncode == 0
        print("pytest s1185:", p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.returncode, flush=True)
    before = prof_check(api)
    res["A"] = balloons(a, api)
    if not a.skip_b:
        res["B"] = part_b(a)
    after = prof_check(api)
    res["default_bit_for_bit"] = bool(before.equals(after)) and api.STRAT_TAILS is None
    api.STRAT_TAILS = os.path.join(ROOT, TAILS)
    try:
        on = prof_check(api)
    finally:
        api.STRAT_TAILS = None
    alt = before["alt_m"] if "alt_m" in before else None
    res["on_same_below_18km"] = bool(alt is not None and on[alt <= 18_000].equals(before[alt <= 18_000]))
    res["on_differs"] = not on.equals(before)
    chk = verdict(res)
    res["checks"] = chk
    res["verdict"] = ("PASS" if all(chk.values()) else "FAIL") + (" (part A only)" if a.skip_b else "")
    res["secs"] = round(time.time() - t0)
    print("checks: " + ", ".join(f"{k} {'ok' if v else 'MISS'}" for k, v in chk.items())
          + f" | on same below 18 km {res['on_same_below_18km']}, on differs {res['on_differs']}", flush=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out + ".tmp", "w") as f:
        json.dump(res, f, indent=1)
    os.replace(out + ".tmp", out)
    why = ", ".join(k for k, v in chk.items() if not v)
    print(f"VERDICT s1185 {res['verdict']} ({res['secs']} s){' ' + why if why else ''}", flush=True)


if __name__ == "__main__":
    main()
