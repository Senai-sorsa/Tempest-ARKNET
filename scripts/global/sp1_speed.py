"""SP1 (MASTER_PLAN §4.3b): wall-clock speed parity, Earth-GRAM 2024b vs Tempest, n members at one site on the 44 bench heights.

Times only, no scoring: one site (default Kourou, not a holdout place), climate time 2021-07-15 12 UTC (no 2026 data).
    python scripts/global/sp1_speed.py [--n 1000] [--reps 3]
"""
import argparse
import os
import sys
import tempfile
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "new_plan_kit"))


def best(f, reps):
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        f()
        ts.append(time.perf_counter() - t0)
    return min(ts), ts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--lat", type=float, default=5.24)
    ap.add_argument("--lon", type=float, default=-52.77)
    ap.add_argument("--elev", type=float, default=10.0)
    g = ap.parse_args()
    from tempest.profiles.to_heights import HEIGHTS
    hts = np.asarray(HEIGHTS, float) + g.elev
    t = pd.Timestamp("2021-07-15 12:00")
    rows = []

    import earthgram2024 as eg
    if os.path.exists(eg.EXE):
        wd = tempfile.mkdtemp(prefix="sp1_gram_")
        row = pd.Series(dict(time_utc=t, lat=g.lat, lon=g.lon, case="sp1"))
        bt, ts = best(lambda: eg.run_case24(0, row, hts, "merra2", g.n, wd), g.reps)
        rows.append(("Earth-GRAM 2024b MERRA-2 (exe, 44 heights)", bt, ts))
    else:
        print("Earth-GRAM 2024b not found; skipped", flush=True)

    import tempest_arknet as ta
    from tempest_arknet import api
    ga = api._global_runtime(api.GLOBAL_BUNDLE)
    x, _ = ga.sample(g.lat, g.lon, t, 8, 0, elevation=g.elev)                       # warm-up: loads the bundle
    bt, ts = best(lambda: ga.sample(g.lat, g.lon, t, g.n, 1, elevation=g.elev), g.reps)
    rows.append(("Tempest global generator (bundle_v3, 44 heights)", bt, ts))
    site = ta.LaunchSite("sp1", g.lat, g.lon, g.elev) if hasattr(ta, "LaunchSite") else api.LaunchSite("sp1", g.lat, g.lon, g.elev)
    when = pd.Timestamp("2021-07-15 12:00", tz="UTC")
    try:
        api.monte_carlo(site, when, n=8, seed=0, mode="ensemble")
        bt, ts = best(lambda: api.monte_carlo(site, when, n=g.n, seed=1, mode="ensemble"), g.reps)
        rows.append(("Tempest full API monte_carlo (0-30 km, 250 m, thermo)", bt, ts))
    except Exception as e:                                                          # the API path may refuse this place / mode; report it
        print(f"API monte_carlo skipped: {type(e).__name__}: {e}", flush=True)

    print(f"\nSP1 speed, n = {g.n} members, best of {g.reps} (s):")
    for name, b, ts in rows:
        print(f"  {name:58s} {b:8.2f}   runs {', '.join(f'{x:.2f}' for x in ts)}")


if __name__ == "__main__":
    main()
