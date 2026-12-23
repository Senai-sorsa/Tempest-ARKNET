"""0qu: calibration of the api upper T (balloon_msis_f1a, default since 0qs; balloon_msis for reference) on DEV 2022-23.

Same cases as 0qs (NDACC lidar + 400 MLS), api.monte_carlo n 48 seed 0. Per 10 km band: 90 % central-interval coverage,
spread / skill (mean ensemble sd / RMSE of the ensemble mean), bias (mean - truth), and the PIT histogram (10 bins).
The truth has its own error (MLS ~1-3 K, lidar < 1-5 K rising with height) that is not added to the ensemble here, so
coverage slightly below 0.90 is expected for a calibrated ensemble.

Rule (set before, V3_WORKPLAN 0qu): re-fit the api k only if the 90 % coverage of balloon_msis_f1a is outside [0.85, 0.95]
on BOTH truth sets in the same direction in a band; otherwise keep k.

    PYTHONPATH=. python scripts/global/f1a_api_coverage.py --out data/kit/v3/f1a/api_coverage_0qu.json
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BANDS = ((36_000, 46_000), (46_000, 56_000), (56_000, 66_000), (66_000, 76_000))


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def stats(x, y):
    """x (m, L) draws, y (L,) -> dict of per-level arrays: inside 90 %, pit, sd, err of the mean."""
    lo, hi = np.percentile(x, [5, 95], axis=0)
    return {"in90": np.where(np.isfinite(y), (y >= lo) & (y <= hi), np.nan), "pit": np.where(np.isfinite(y), (x < y[None]).mean(0), np.nan),
            "sd": np.where(np.isfinite(y), x.std(0), np.nan), "err": x.mean(0) - y}


def selftest():
    r = np.random.default_rng(0)
    cov = np.nanmean([stats(r.normal(0, 1, (400, 1)), r.normal(0, 1, 1))["in90"][0] for _ in range(3000)])
    assert abs(cov - 0.90) < 0.02, cov
    s = stats(np.zeros((10, 2)), np.array([1.0, np.nan]))
    assert s["in90"][0] == 0 and np.isnan(s["in90"][1]) and s["err"][0] == -1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        print("selftest ok")
        return
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    AJ = _mod("f1a_api_judge")
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    zo = uf.Z[uf.OUT_K].astype(float)
    zg = uf.geometric(zo)
    cases = AJ.lidar_cases("data/raw/ndacc_lidar_T.npz", zo) + AJ.mls_cases("data/kit/v3/f1a/shift_mls_cache_2223.npz", 400, 0)
    rec = {arm: [] for arm in AJ.ARMS}
    src = []
    for k, (s, la, lo, t, y) in enumerate(cases):
        site = api.LaunchSite("judge", la, lo, 0.0)
        for arm in AJ.ARMS:
            mc = api.monte_carlo(site, t, tz="UTC", n=a.n, seed=0, top_m=80_000, step_m=1000, extension=arm)
            alt = mc.mean["alt_m"].to_numpy()
            rec[arm].append(stats(np.array([np.interp(zg, alt, v) for v in mc.values("temp")]), y))
        src.append(s)
        if k % 100 == 0:
            print(f"  {k + 1}/{len(cases)}", flush=True)
    src = np.array(src)
    out = {"n": a.n, "sets": {}}
    for setname in ("lidar", "mls"):
        sel = np.array([s.startswith(setname) for s in src])
        S = {"n": int(sel.sum())}
        for arm in AJ.ARMS:
            A = {key: np.array([r[key] for r in rec[arm]])[sel] for key in ("in90", "pit", "sd", "err")}
            B = {}
            for z0, z1 in BANDS:
                kk = (zo >= z0) & (zo <= z1)
                pit = A["pit"][:, kk].ravel()
                pit = pit[np.isfinite(pit)]
                B[f"{z0 // 1000}-{z1 // 1000}"] = {"cov90": float(np.nanmean(A["in90"][:, kk])),
                                                    "spread_skill": float(np.nanmean(A["sd"][:, kk]) / np.sqrt(np.nanmean(A["err"][:, kk] ** 2))),
                                                    "bias": float(np.nanmean(A["err"][:, kk])), "rmse": float(np.sqrt(np.nanmean(A["err"][:, kk] ** 2))),
                                                    "pit_hist": np.histogram(pit, bins=10, range=(0, 1))[0].tolist()}
            S[arm] = B
            print(f"{setname} {arm}: " + "  ".join(f"{b} cov {v['cov90']:.2f} ss {v['spread_skill']:.2f} bias {v['bias']:+.2f}" for b, v in B.items()), flush=True)
        out["sets"][setname] = S
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", a.out, flush=True)


if __name__ == "__main__":
    main()
