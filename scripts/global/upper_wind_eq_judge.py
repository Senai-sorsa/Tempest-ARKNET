"""0r1: end-to-end api judge of the opt-in UPPER_WIND_EQ (tropical MERRA-2 climatology blend of the upper-wind layer).

Truth: MERRA-2 D6 day files of DEV 2022-23 (00 / 12 UTC), columns |lat| < 25 sampled area-weighted (seeded), u, v on the
D6 heights 36-70 km. Arms: api.monte_carlo n 24, served default extension (balloon_msis_f1a, F1a u half blend) with
UPPER_WIND_EQ False (default) / True; MC seeds 0, 1. Per case: ensemble CRPS 36-70 km and by 10 km band.
Caveat: the truth is MERRA-2, the eq layer is MERRA-2's own fit-year climatology (shared reanalysis bias); there is no
independent tropical wind truth 36-70 km in stage 1 (MLS balance winds need |lat| >= 15).

Rule (set before, V3_WORKPLAN 0r1): PASS = v CRPS d (eq - off) 36-70 km < 0 with bootstrap CI upper < 0 on both seeds,
u d mean <= +1 % of the off CRPS on both seeds, and no 10 km band of u or v more than 2 % worse on either seed
-> flip UPPER_WIND_EQ True with a test. Otherwise it stays opt-in. Years after 2023 are refused.

    PYTHONPATH=. python scripts/global/upper_wind_eq_judge.py --out data/kit/v3/e11/upper_wind_eq_judge_0r1.json
    PYTHONPATH=. python scripts/global/upper_wind_eq_judge.py --test
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from f1a_api_wind_judge import boot, crps  # noqa: E402

SRC = "data/raw/merra2_d6"
DEV = (2022, 2023)
SEL = (36_000.0, 70_000.0)
BANDS = ((36_000.0, 46_000.0), (46_000.0, 56_000.0), (56_000.0, 70_000.0))
LAT_MAX = 25.0


def dev_files(src):
    out = []
    for p in sorted(glob.glob(os.path.join(src, "[12][0-9][0-9][0-9][01][0-9][0-3][0-9].nc4"))):
        y = int(os.path.basename(p)[:4])
        if y > 2023:
            continue                                             # never read later years
        if DEV[0] <= y <= DEV[1]:
            out.append(p)
    return out


def pick_cols(lat_g, nlon, n, rng):
    js = np.flatnonzero(np.abs(lat_g) < LAT_MAX)
    w = np.cos(np.deg2rad(lat_g[js]))
    return rng.choice(js, n, p=w / w.sum()), rng.integers(0, nlon, n)


def summarize(R, z):
    kk = (z >= SEL[0]) & (z <= SEL[1])
    out = {}
    for v in ("u", "v"):
        a, b = R["off"][v], R["eq"][v]
        d = np.nanmean(b[:, kk], 1) - np.nanmean(a[:, kk], 1)
        out[v] = {"off": float(np.nanmean(a[:, kk])), "eq": float(np.nanmean(b[:, kk])), "d_ci": boot(d),
                  "bands": {f"{z0 / 1000:g}-{z1 / 1000:g}": [float(np.nanmean(a[:, (z >= z0) & (z <= z1)])),
                                                             float(np.nanmean(b[:, (z >= z0) & (z <= z1)]))] for z0, z1 in BANDS}}
    return out


def verdict(per_seed):
    ok = True
    for S in per_seed:
        ok &= S["v"]["d_ci"][0] < 0 and S["v"]["d_ci"][2] < 0
        ok &= S["u"]["d_ci"][0] <= 0.01 * S["u"]["off"]
        ok &= all(b[1] <= 1.02 * b[0] for v in ("u", "v") for b in S[v]["bands"].values())
    return bool(ok)


def selftest():
    r = np.random.default_rng(0)
    lat = np.arange(-90.0, 90.1, 2.0)
    j, i = pick_cols(lat, 144, 500, r)
    assert np.all(np.abs(lat[j]) < 25) and i.max() < 144
    z = np.array([36_000.0, 50_000.0, 60_000.0, 80_000.0])
    R = {"off": {"u": np.ones((40, 4)), "v": np.ones((40, 4))}, "eq": {"u": np.ones((40, 4)), "v": np.full((40, 4), 0.9)}}
    S = summarize(R, z)
    assert np.isclose(S["v"]["d_ci"][0], -0.1) and verdict([S, S])
    R["eq"]["u"][:, 0] = 1.05
    assert not verdict([summarize(R, z)])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out")
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--per-time", type=int, default=3)
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        print("selftest ok")
        return
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    from build_d6_clim import read_day
    from tempest_arknet import api
    files = dev_files(a.src)
    if not files:
        sys.exit("no DEV day files")
    rng = np.random.default_rng(0)
    C = []                                                       # (t, lat, lon, u (Z), v (Z))
    zg = None
    for p in files:
        r, lat_g, lon_g = read_day(p)
        from build_d6_clim import Z
        zg = Z.astype(float)
        b = os.path.basename(p)
        for ti, hour in enumerate((0, 12)):
            js, il = pick_cols(lat_g, lon_g.size, a.per_time, rng)
            for j, i in zip(js, il):
                col = j * lon_g.size + i
                tu, tv = r[ti, 1][:, col], r[ti, 2][:, col]
                kk = (zg >= SEL[0]) & (zg <= SEL[1])                 # finite on the scored heights (top levels may be NaN)
                if np.isfinite(tu[kk]).all() and np.isfinite(tv[kk]).all():
                    C.append((pd.Timestamp(f"{b[:4]}-{b[4:6]}-{b[6:8]} {hour:02d}:00", tz="UTC"), float(lat_g[j]),
                              float(lon_g[i]), tu, tv))
    print(f"{len(C)} cases from {len(files)} DEV days", flush=True)
    per_seed = []
    for seed in [int(s) for s in a.seeds.split(",")]:
        R = {arm: {"u": [], "v": []} for arm in ("off", "eq")}
        for k, (t, lat, lon, tu, tv) in enumerate(C):
            site = api.LaunchSite("eq", lat, lon, 0.0)
            for arm in ("off", "eq"):
                api.UPPER_WIND_EQ = arm == "eq"
                try:
                    mc = api.monte_carlo(site, t, tz="UTC", n=a.n, seed=seed, top_m=80_000, step_m=1000)
                finally:
                    api.UPPER_WIND_EQ = False
                alt = mc.mean["alt_m"].to_numpy()
                for v, y in (("u", tu), ("v", tv)):
                    x = np.array([np.interp(zg, alt, q) for q in mc.values(v)])
                    R[arm][v].append(crps(x, y))
            if k % 50 == 0:
                print(f"  seed {seed} {k + 1}/{len(C)}", flush=True)
        R = {arm: {v: np.array(x) for v, x in A.items()} for arm, A in R.items()}
        S = summarize(R, zg)
        S["seed"] = seed
        per_seed.append(S)
        for v in ("u", "v"):
            q = S[v]
            print(f"seed {seed} {v}: CRPS off {q['off']:.3f} eq {q['eq']:.3f} d {q['d_ci'][0]:+.3f} [{q['d_ci'][1]:+.3f}, "
                  f"{q['d_ci'][2]:+.3f}]  bands " + " ".join(f"{b} {p[0]:.2f}/{p[1]:.2f}" for b, p in q["bands"].items()), flush=True)
    ok = verdict(per_seed)
    with open(a.out, "w") as f:
        json.dump({"n": a.n, "cases": len(C), "per_seed": per_seed, "pass": ok}, f, indent=1)
    print("verdict", "PASS" if ok else "FAIL", "->", a.out, flush=True)


if __name__ == "__main__":
    main()
