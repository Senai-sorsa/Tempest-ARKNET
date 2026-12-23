"""0qt: Earth-GRAM ratio scorecard 36-76 km T (DEV 2022-23 NDACC lidar + MLS sample, same cases as 0qs).

Earth-GRAM 2016 (NCEP; its own 1997-2015 climatology, so DEV truth is fine) is run at each truth profile with 100 Monte Carlo
profiles at the geometric heights of the F1a output levels (site elev 0), via new_plan_kit/b9_earthgram_run.run_case. Tempest
api.monte_carlo (n 24, seed 0) with balloon_msis and balloon_msis_f1a at the same profiles. Fair ensemble CRPS (corrected for
the member count) so 24 and 100 members compare. Written out as RATIOS ONLY (Tempest / GRAM; never absolute GRAM numbers),
plus the Tempest-minus-GRAM per-profile difference sign test with a bootstrap CI expressed relative to GRAM's mean.

Rule (set before, V3_WORKPLAN 0qt): report; "matches GRAM" = ratio <= 1.00 in a band on both truth sets, "beats" = CI of the
relative difference entirely < 0.

    PYTHONPATH=. python scripts/global/f1a_gram_scorecard.py --jobs 8 --out data/kit/v3/f1a/gram_scorecard_0qt.json
"""
import argparse
import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BANDS = ((36_000, 46_000), (46_000, 56_000), (56_000, 66_000), (66_000, 76_000), (36_000, 70_000))


def _mod(name, d=HERE):
    spec = importlib.util.spec_from_file_location(name, os.path.join(d, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def crps_fair(x, y):
    """fair ensemble CRPS per level (unbiased for the member count m): x (m, L), y (L,)."""
    m = x.shape[0]
    a = np.abs(x - y[None]).mean(0)
    b = np.abs(x[:, None] - x[None]).sum((0, 1)) / (m * (m - 1))
    return a - 0.5 * b


def selftest():
    r = np.random.default_rng(0)
    y = np.zeros(2)
    v = np.mean([crps_fair(r.normal(0, 1, (5, 2)), y)[0] for _ in range(4000)])
    assert abs(v - (np.sqrt(2) - 1) / np.sqrt(np.pi)) < 0.01, v           # unbiased even with 5 members


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--n-mls", type=int, default=400)
    ap.add_argument("--max-lidar", type=int, default=0)
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--mc", type=int, default=100)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        print("selftest ok")
        return
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    AJ = _mod("f1a_api_judge")
    sys.path[:0] = [ROOT, os.path.join(ROOT, "new_plan_kit")]
    from b9_earthgram_run import COLS, run_case
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    zo = uf.Z[uf.OUT_K].astype(float)
    zg = uf.geometric(zo)
    cases = AJ.lidar_cases("data/raw/ndacc_lidar_T.npz", zo)
    if a.max_lidar:
        cases = [cases[i] for i in np.sort(np.random.default_rng(1).choice(len(cases), min(a.max_lidar, len(cases)), replace=False))]
    cases += AJ.mls_cases("data/kit/v3/f1a/shift_mls_cache_2223.npz", a.n_mls, 0)
    print(f"{len(cases)} DEV cases; GRAM mc {a.mc}, Tempest n {a.n}", flush=True)
    work = os.path.join(ROOT, "data", "earthgram", "runs", "f1a_0qt")
    os.makedirs(work, exist_ok=True)
    jT = COLS.index("Tpert")
    t0 = time.time()

    def gram(k):
        src, la, lo, t, y = cases[k]
        row = SimpleNamespace(time_utc=str(t), lat=la, lon=lo, case=f"{src}|{t}")
        try:
            return run_case(k, row, zg, "ncep", a.mc, work, keep=True)[..., jT]
        except Exception as e:
            print(f"  GRAM case {k} failed: {type(e).__name__}: {e}"[:300], flush=True)
            return None

    with ThreadPoolExecutor(a.jobs) as ex:
        G = list(ex.map(gram, range(len(cases))))
    print(f"GRAM done {time.time() - t0:.0f}s, {sum(g is None for g in G)} failed", flush=True)
    rows = []
    for k, case in enumerate(cases):
        if G[k] is None:
            continue
        src, la, lo, t, y = case
        site = api.LaunchSite("judge", la, lo, 0.0)
        r = {"src": src, "gram": crps_fair(G[k].astype(float), y)}
        for arm in AJ.ARMS:
            mc = api.monte_carlo(site, t, tz="UTC", n=a.n, seed=0, top_m=80_000, step_m=1000, extension=arm)
            alt = mc.mean["alt_m"].to_numpy()
            r[arm] = crps_fair(np.array([np.interp(zg, alt, v) for v in mc.values("temp")]), y)
        rows.append(r)
        if k % 50 == 0:
            print(f"  tempest {k + 1}/{len(cases)} {time.time() - t0:.0f}s", flush=True)
    out = {"n_cases": len(rows), "gram_mc": a.mc, "n": a.n, "note": "ratios only (Tempest / Earth-GRAM 2016 NCEP)", "sets": {}}
    for setname in ("lidar", "mls"):
        sel = [r for r in rows if r["src"].startswith(setname)]
        if not sel:
            continue
        S = {"n": len(sel)}
        g = np.array([r["gram"] for r in sel])
        for arm in AJ.ARMS:
            x = np.array([r[arm] for r in sel])
            B = {}
            for z0, z1 in BANDS:
                kk = (zo >= z0) & (zo <= z1)
                pg, px = np.nanmean(g[:, kk], 1), np.nanmean(x[:, kk], 1)
                ok = np.isfinite(pg) & np.isfinite(px)
                gm = pg[ok].mean()
                m, lo, hi = AJ.boot(px[ok] - pg[ok])
                B[f"{z0 // 1000}-{z1 // 1000}"] = {"ratio": float(px[ok].mean() / gm), "rel_diff_ci": [m / gm, lo / gm, hi / gm], "n": int(ok.sum())}
            S[arm] = B
            print(f"{setname} {arm}: " + "  ".join(f"{b} {v['ratio']:.3f} [{v['rel_diff_ci'][1]:+.1%},{v['rel_diff_ci'][2]:+.1%}]" for b, v in B.items()), flush=True)
        out["sets"][setname] = S
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", a.out, flush=True)


if __name__ == "__main__":
    main()
