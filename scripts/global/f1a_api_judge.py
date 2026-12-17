"""0qs: end-to-end DEV judge of the api upper extension: balloon_msis (default) vs balloon_msis_f1a (0qr).

Runs tempest_arknet.api.monte_carlo at each DEV 2022-23 truth profile (NDACC lidar collocations + a random
subset of the 0qq MLS cache) for both extensions and MC seeds, and scores the ensemble CRPS of T at the
F1a output levels (geopotential 36-76 km; api draws interpolated at the matching geometric heights).

Rule (set before, V3_WORKPLAN 0qs): PASS = on both truth sets and both MC seeds, f1a - balloon_msis
36-70 km T CRPS < 0 with bootstrap 95 % CI upper < 0, and no 10 km band worse by > 2 %.

    PYTHONPATH=. python scripts/global/f1a_api_judge.py --out data/kit/v3/f1a/api_judge_0qs.json
"""
import argparse
import importlib.util
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ("balloon_msis", "balloon_msis_f1a")
BANDS = ((36_000, 46_000), (46_000, 56_000), (56_000, 66_000), (66_000, 76_000))


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def crps_ens(x, y):
    """ensemble CRPS per level: x (n, L) draws, y (L,) truth -> (L,) (NaN where y is NaN)."""
    a = np.abs(x - y[None]).mean(0)
    b = np.abs(x[:, None] - x[None]).mean((0, 1))
    return a - 0.5 * b


def boot(d, n=2000, seed=0):
    d = d[np.isfinite(d)]
    r = np.random.default_rng(seed)
    m = np.array([d[r.integers(0, len(d), len(d))].mean() for _ in range(n)])
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def mls_cases(path, n, seed):
    c = np.load(path)
    if int(c["year"].max()) > 2023:
        sys.exit("cache holds years > 2023 (locked)")
    idx = np.sort(np.random.default_rng(seed).choice(len(c["y"]), size=min(n, len(c["y"])), replace=False))
    out = []
    for i in idx:
        t = pd.Timestamp(f"{int(c['year'][i])}-01-01") + pd.Timedelta(days=float(c["doy"][i])) + pd.Timedelta(hours=int(c["hour"][i]))
        out.append(("mls", float(c["lat"][i]), float(c["lon"][i]), t, c["y"][i].astype(float)))
    return out


def lidar_cases(path, zo):
    LJ = _mod("f1a_lidar_judge")
    lid = LJ.L.load_lidar(path)
    out = []
    for i in np.flatnonzero((lid["year"] >= 2022) & (lid["year"] <= 2023)):
        g = LJ.lidar_on_gph(lid["z"][lid["s"][i]:lid["e"][i]], lid["T"][lid["s"][i]:lid["e"][i]], zo)
        if np.isfinite(g).sum() < 5:
            continue
        t = pd.Timestamp(lid["time"][i].astype("datetime64[s]"))
        out.append(("lidar:" + str(lid["site"][i]), float(lid["lat"][i]), float(((lid["lon"][i] + 180.0) % 360.0) - 180.0), t, g))
    return out


def run_case(api, uf, zo, case, n, seeds):
    src, la, lo, t, y = case
    site = api.LaunchSite("judge", la, lo, 0.0)
    zg = uf.geometric(zo)
    res = {}
    for arm in ARMS:
        for sd in seeds:
            mc = api.monte_carlo(site, t, tz="UTC", n=n, seed=sd, top_m=80_000, step_m=1000, extension=arm)
            alt = mc.mean["alt_m"].to_numpy()
            x = np.array([np.interp(zg, alt, r) for r in mc.values("temp")])
            res[(arm, sd)] = (crps_ens(x, y), x.mean(0) - y, x.std(0))
    return res


def selftest():
    r = np.random.default_rng(0)
    y = np.zeros(3)
    x = r.normal(0, 1, (4000, 3))
    c = crps_ens(x, y)
    assert np.allclose(c, (np.sqrt(2) - 1) / np.sqrt(np.pi), atol=0.02), c   # N(0,1) at its mean
    assert crps_ens(np.zeros((5, 3)), np.ones(3)).tolist() == [1.0, 1.0, 1.0]
    m, lo, hi = boot(np.r_[np.ones(50), np.nan])
    assert m == 1.0 and lo == hi == 1.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--mls-cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--n-mls", type=int, default=400)
    ap.add_argument("--max-lidar", type=int, default=0, help="0 = all")
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        print("selftest ok")
        return
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    zo = uf.Z[uf.OUT_K].astype(float)
    cases = lidar_cases(a.lidar, zo)
    if a.max_lidar:
        cases = [cases[i] for i in np.sort(np.random.default_rng(1).choice(len(cases), min(a.max_lidar, len(cases)), replace=False))]
    nl = len(cases)
    cases += mls_cases(a.mls_cache, a.n_mls, 0)
    print(f"{nl} lidar + {len(cases) - nl} MLS DEV profiles; arms {ARMS}; seeds {a.seeds}; n {a.n}", flush=True)
    rec = {(arm, sd): {"crps": [], "bias": [], "sd": [], "src": []} for arm in ARMS for sd in a.seeds}
    t0 = time.time()
    for k, case in enumerate(cases):
        try:
            r = run_case(api, uf, zo, case, a.n, a.seeds)
        except Exception as e:                                   # one bad case must not kill the run; counted below
            print(f"  case {k} {case[0]} {case[3]} failed: {type(e).__name__}: {e}", flush=True)
            continue
        for key, (c, b, s) in r.items():
            rec[key]["crps"].append(c); rec[key]["bias"].append(b); rec[key]["sd"].append(s); rec[key]["src"].append(case[0])
        if k % 25 == 0:
            print(f"  {k + 1}/{len(cases)} {time.time() - t0:.0f}s", flush=True)
    out = {"n_cases": len(cases), "n": a.n, "seeds": a.seeds, "arms": ARMS, "zo": zo.tolist(), "sets": {}}
    verdict = True
    for setname in ("lidar", "mls"):
        S = {}
        for sd in a.seeds:
            src = np.array(rec[(ARMS[0], sd)]["src"])
            sel = np.array([s.startswith(setname) for s in src])
            C = {arm: np.array(rec[(arm, sd)]["crps"])[sel] for arm in ARMS}
            B = {arm: np.array(rec[(arm, sd)]["bias"])[sel] for arm in ARMS}
            SD = {arm: np.array(rec[(arm, sd)]["sd"])[sel] for arm in ARMS}
            if not sel.any():
                verdict = False
                S[sd] = {"n": 0}
                continue
            band = (zo >= 36_000) & (zo <= 70_000)
            pp = {arm: np.nanmean(np.where(band[None], C[arm], np.nan), 1) for arm in ARMS}
            d = pp[ARMS[1]] - pp[ARMS[0]]
            m, lo, hi = boot(d)
            bands = {}
            ok_b = True
            for z0, z1 in BANDS:
                kk = (zo >= z0) & (zo <= z1)
                v = {arm: float(np.nanmean(C[arm][:, kk])) for arm in ARMS}
                rel = v[ARMS[1]] / v[ARMS[0]] - 1.0
                ok_b &= rel <= 0.02
                bands[f"{z0 // 1000}-{z1 // 1000}"] = {**v, "rel": rel,
                                                         **{f"bias_{arm}": float(np.nanmean(B[arm][:, kk])) for arm in ARMS},
                                                         **{f"sd_{arm}": float(np.nanmean(np.where(np.isfinite(C[arm][:, kk]), SD[arm][:, kk], np.nan))) for arm in ARMS}}
            ok = hi < 0 and ok_b
            verdict &= ok
            S[sd] = {"n": int(sel.sum()), "crps_36_70": {arm: float(np.nanmean(pp[arm])) for arm in ARMS},
                     "d_36_70": [m, lo, hi], "bands": bands, "pass": bool(ok)}
            print(f"{setname} seed {sd}: n {int(sel.sum())}  36-70 km CRPS {ARMS[0]} {np.nanmean(pp[ARMS[0]]):.3f}  "
                  f"{ARMS[1]} {np.nanmean(pp[ARMS[1]]):.3f}  d {m:+.3f} [{lo:+.3f}, {hi:+.3f}]  bands "
                  + " ".join(f"{b}:{v['rel']:+.1%}" for b, v in bands.items()) + f"  {'pass' if ok else 'FAIL'}", flush=True)
        out["sets"][setname] = S
    out["verdict"] = "PASS" if verdict else "FAIL"
    print("0qs verdict:", out["verdict"], flush=True)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
