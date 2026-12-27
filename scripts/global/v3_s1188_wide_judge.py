"""iss.37 / 0xac: judge of the wider api.MONTH_SLIDE (TIDI wind, tropical wind table, MLS T table, day by share of the month).

Rule (row s1.188, set before the run): T and density CRPS 34-80 km on SABER 2019-21 at most .5 % worse with the flag on, on
both upper paths and both seeds; no empty value in any served column. Off = base. The steps themselves are unit tests
(tests/test_v3_s1188_month_slide.py). Density is compared as ln rho.

    PYTHONPATH="scripts/global;." python scripts/global/v3_s1188_wide_judge.py --out data/kit/v3/upper/s1188_wide.json
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "../../docs/ideas/upper_levels_2026-12-22/scripts_upper_34_80/cache2")
PATHS = ("balloon_msis_f1a", "balloon_msis")
YEARS = (2019, 2020, 2021)
WORSE = 0.005


def cases(n, seed):
    """n SABER profiles of 2019-21, half of them within 5 days of a month change (where the flag acts most)."""
    out = []
    for y in YEARS:
        c = np.load(os.path.join(CACHE, f"saber_{y}.npz"))
        assert set(np.unique(c["year"]).tolist()) == {y}
        for i in range(len(c["T"])):
            t = pd.Timestamp("1970-01-01", tz="UTC") + pd.Timedelta(days=int(c["day"][i]), hours=int(c["hour"][i]))
            m0 = t.normalize().replace(day=1)
            near = min(t - m0, m0 + pd.DateOffset(months=1) - t) < pd.Timedelta(days=5)
            out.append((float(c["lat"][i]), float((c["lon"][i] + 180.0) % 360.0 - 180.0), t, c["T"][i].astype(float), c["lnrho"][i].astype(float), near))
    r, near = np.random.default_rng(seed), np.array([o[5] for o in out])
    k = np.concatenate([r.choice(np.flatnonzero(near == b), n // 2, replace=False) for b in (True, False)])
    return [out[i] for i in np.sort(k)], float(near.mean())


def crps(x, y):
    """fair CRPS per level; x (members, levels)."""
    s, n = np.sort(x, 0), len(x)
    w = (2 * np.arange(1, n + 1) - n - 1)[:, None]
    return np.abs(x - y).mean(0) - (w * s).sum(0) / (n * (n - 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cases", type=int, default=300)
    ap.add_argument("--n", type=int, default=64)
    ap.add_argument("--t-table", action="store_true", help="also slide the MLS T table (api.MONTH_SLIDE_T; the first run, 0xb0)")
    ap.add_argument("--seeds", type=int, nargs="+", default=[4, 5])
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit("give a new --out")
    from tempest.output import upper_f1a as uf
    from tempest_arknet import api
    C, share = cases(a.cases, 21)
    zz = np.asarray(uf.geometric(34000.0 + 2000.0 * np.arange(C[0][3].size)))          # the cache's levels, build_cache.py
    g = (zz >= 34e3) & (zz <= 80e3)
    rec, holes, t0 = {}, 0, time.time()
    for k, (la, lo, t, T, R, near) in enumerate(C):
        for ext in PATHS:
            for sd in a.seeds:
                for on in (False, True):
                    api.MONTH_SLIDE, api.MONTH_SLIDE_T = on, on and a.t_table
                    mc = api.monte_carlo(api.LaunchSite("judge", la, lo, 0.0), t, tz="UTC", n=a.n, seed=sd, top_m=80_000, step_m=1000, extension=ext)
                    api.MONTH_SLIDE = api.MONTH_SLIDE_T = False
                    alt = mc.mean["alt_m"].to_numpy()
                    x = {v: np.asarray(mc.values(v), float) for v in ("temp", "rho", "u", "v")}
                    holes += int(sum((~np.isfinite(q)).sum() for q in x.values()))
                    for nm, q, y in (("T", x["temp"], T), ("lnrho", np.log(x["rho"]), R)):
                        z = np.array([np.interp(zz[g], alt, r) for r in q])
                        rec.setdefault((ext, nm, sd, on), []).append(crps(z, y[g]))
        if k % 50 == 0:
            print(f"{k + 1}/{len(C)} {time.time() - t0:.0f}s", flush=True)
    near = np.array([c[5] for c in C])
    w = np.where(near, share / near.mean(), (1 - share) / (1 - near.mean()))           # back to the true share of month-end days
    r = np.random.default_rng(0)
    B = r.integers(0, len(C), (2000, len(C)))
    res = {"n": len(C), "t_table": a.t_table, "near_share": share, "empty_values": holes, "cells": {}}
    ok = holes == 0
    for ext in PATHS:
        for nm in ("T", "lnrho"):
            for sd in a.seeds:
                p, q = (np.array(rec[(ext, nm, sd, on)]) for on in (True, False))
                P, Q = np.nanmean(p, 1), np.nanmean(q, 1)
                f = np.isfinite(P) & np.isfinite(Q)
                P, Q = np.where(f, P, 0), np.where(f, Q, 0)
                b = (w * P)[B].sum(1) / (w * Q)[B].sum(1) - 1
                d = float((w * P).sum() / (w * Q).sum() - 1)
                res["cells"][f"{ext} {nm} s{sd}"] = dict(rel=d, ci=np.percentile(b, [2.5, 97.5]).tolist(), near=float(P[near].sum() / Q[near].sum() - 1),
                                                         base=float((w * Q).sum() / w[f].sum()), n=int(f.sum()))
                ok &= d <= WORSE
    res["verdict"] = "PASS" if ok else "FAIL"
    for k, v in res["cells"].items():
        print(f"{k:28s} base {v['base']:.4f} n {v['n']} {v['rel']:+.2%} [{v['ci'][0]:+.2%}, {v['ci'][1]:+.2%}] month ends {v['near']:+.2%}")
    print("empty", holes, res["verdict"])
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()
