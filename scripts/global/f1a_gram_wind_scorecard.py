"""0qz: Earth-GRAM ratio scorecard for the 36-76 km winds (DEV 2022-23, same 400 cases and truth as the 0qx / 0qy judge).

Truth: MLS v5 balance winds (|lat| >= 15; geostrophic waves 1-2, so v truth is smooth and favours climatologies).
Earth-GRAM 2016 (NCEP; its own 1997-2015 climatology) is run at each case with 100 Monte Carlo profiles at the geometric
heights of the F1a output levels (EWpert / NSpert columns); Tempest api.monte_carlo n 48 seed 0 balloon_msis_f1a with
F1A_WINDS False (the 0q4 layer) and the default (0qy: u half-blend with the F1a net). Fair ensemble CRPS. Written out as
RATIOS ONLY (Tempest / GRAM, never absolute GRAM numbers) plus the bootstrap CI of the difference relative to GRAM's mean.

Rule (set before, V3_WORKPLAN 0qz): report; "matches GRAM" = ratio <= 1.00 in a band, "beats" = relative-difference CI < 0.

    PYTHONPATH=. python scripts/global/f1a_gram_wind_scorecard.py --jobs 6 --out data/kit/v3/f1a/gram_wind_scorecard_0qz.json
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--mc", type=int, default=100)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--cases", type=int, default=400)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    SC = _mod("f1a_gram_scorecard")
    WJ = _mod("f1a_api_wind_judge")
    SC.selftest()
    WJ.selftest()
    if a.test:
        print("selftest ok")
        return
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    sys.path[:0] = [ROOT, os.path.join(ROOT, "new_plan_kit")]
    from b9_earthgram_run import COLS, run_case
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    with np.load(WJ.BAL) as z:
        Bw = {k: z[k] for k in z.files}
    zo = uf.Z[uf.OUT_K].astype(float)
    zg = uf.geometric(zo)
    C = WJ.cases(Bw, a.cases, 0)
    Y = np.array([WJ.truth_at(Bw, i, j, lon, zg) for i, j, lon, _ in C])
    print(f"{len(C)} DEV cases; GRAM mc {a.mc}, Tempest n {a.n}", flush=True)
    work = os.path.join(ROOT, "data", "earthgram", "runs", "f1a_0qz")
    os.makedirs(work, exist_ok=True)
    ju, jv = COLS.index("EWpert"), COLS.index("NSpert")
    t0 = time.time()

    def gram(k):
        i, j, lon, t = C[k]
        row = SimpleNamespace(time_utc=str(t), lat=float(Bw["lat"][j]), lon=lon, case=f"bal|{t}")
        try:
            g = run_case(k, row, zg, "ncep", a.mc, work, keep=True)
            return g[..., ju], g[..., jv]
        except Exception as e:
            print(f"  GRAM case {k} failed: {type(e).__name__}: {e}"[:300], flush=True)
            return None

    with ThreadPoolExecutor(a.jobs) as ex:
        G = list(ex.map(gram, range(len(C))))
    print(f"GRAM done {time.time() - t0:.0f}s, {sum(g is None for g in G)} failed", flush=True)
    arms = (("layer", False), ("default", api.F1A_WINDS))
    rows = []
    for k, (i, j, lon, t) in enumerate(C):
        if G[k] is None:
            continue
        site = api.LaunchSite("judge", float(Bw["lat"][j]), lon, 0.0)
        r = {"gram": [SC.crps_fair(G[k][q].astype(float), Y[k, q]) for q in (0, 1)]}
        for arm, flag in arms:
            f0 = api.F1A_WINDS
            api.F1A_WINDS = flag
            try:
                mc = api.monte_carlo(site, t, tz="UTC", n=a.n, seed=0, top_m=80_000, step_m=1000, extension="balloon_msis_f1a")
            finally:
                api.F1A_WINDS = f0
            alt = mc.mean["alt_m"].to_numpy()
            r[arm] = [SC.crps_fair(np.array([np.interp(zg, alt, x) for x in mc.values(v)]), Y[k, q]) for q, v in enumerate(("u", "v"))]
        rows.append(r)
        if k % 50 == 0:
            print(f"  tempest {k + 1}/{len(C)} {time.time() - t0:.0f}s", flush=True)
    out = {"n_cases": len(rows), "gram_mc": a.mc, "n": a.n, "note": "ratios only (Tempest / Earth-GRAM 2016 NCEP)", "vars": {}}
    for q, v in enumerate(("u", "v")):
        g = np.array([r["gram"][q] for r in rows])
        S = {}
        for arm, _ in arms:
            x = np.array([r[arm][q] for r in rows])
            B = {}
            for z0, z1 in BANDS:
                kk = (zo >= z0) & (zo <= z1)
                pg, px = np.nanmean(g[:, kk], 1), np.nanmean(x[:, kk], 1)
                ok = np.isfinite(pg) & np.isfinite(px)
                gm = pg[ok].mean()
                m, lo, hi = WJ.boot(px[ok] - pg[ok])
                B[f"{z0 // 1000}-{z1 // 1000}"] = {"ratio": float(px[ok].mean() / gm), "rel_diff_ci": [m / gm, lo / gm, hi / gm], "n": int(ok.sum())}
            S[arm] = B
            print(f"{v} {arm}: " + "  ".join(f"{b} {w['ratio']:.3f} [{w['rel_diff_ci'][1]:+.1%},{w['rel_diff_ci'][2]:+.1%}]" for b, w in B.items()), flush=True)
        out["vars"][v] = S
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", a.out, flush=True)


if __name__ == "__main__":
    main()
