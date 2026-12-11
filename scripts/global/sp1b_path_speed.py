"""SP1b (MASTER_PLAN §4.3b, FINISHING_PLAN item 5): wall-clock speed on a 10-node path, Earth-GRAM 2024b vs Tempest (bundle_v3).

Times only, no scoring. Ten nodes 0.5 deg apart eastward from Kourou, n members each, on the 44 bench heights, climate time
2021-07-15 12 UTC (no 2026 data). Prints only the speed RATIO GRAM/Tempest per profile (repo rule: no absolute GRAM numbers).
    python scripts/global/sp1b_path_speed.py [--n 100] [--reps 2]
"""
import argparse
import os
import sys
import tempfile
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "new_plan_kit"))


def best(f, reps):
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        f()
        ts.append(time.perf_counter() - t0)
    return min(ts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--reps", type=int, default=2)
    g = ap.parse_args()
    from tempest.profiles.to_heights import HEIGHTS
    elev = 10.0
    hts = np.asarray(HEIGHTS, float) + elev
    t = pd.Timestamp("2021-07-15 12:00")
    nodes = [(5.24, -52.77 + 0.5 * k) for k in range(10)]
    assert len(nodes) == 10 and len({n for n in nodes}) == 10                        # self-check: 10 distinct nodes

    import earthgram2024 as eg
    if not os.path.exists(eg.EXE):
        raise SystemExit("Earth-GRAM 2024b not found")
    wd = tempfile.mkdtemp(prefix="sp1b_gram_")

    def gram_path():
        for k, (la, lo) in enumerate(nodes):
            r = eg.run_case24(k, pd.Series(dict(time_utc=t, lat=la, lon=lo, case=f"n{k}")), hts, "merra2", g.n, wd)
            assert np.isfinite(r["T"]).mean() > 0.9

    from tempest_arknet import api
    ga = api._global_runtime(api.GLOBAL_BUNDLE)
    ga.sample(nodes[0][0], nodes[0][1], t, 8, 0, elevation=elev)                     # warm-up: loads the bundle

    def tempest_path():
        for la, lo in nodes:
            x, _ = ga.sample(la, lo, t, g.n, 1, elevation=elev)
            assert np.isfinite(np.asarray(x, float)).all()

    tg = best(gram_path, g.reps)
    tt = best(tempest_path, g.reps)
    prof = len(nodes) * g.n
    print(f"SP1b 10-node path, {prof} profiles, best of {g.reps}: Tempest {tt / prof * 1e3:.3f} ms/profile; "
          f"speed ratio GRAM/Tempest = {tg / tt:.1f}x  {'PASS' if tg > tt else 'FAIL'}", flush=True)


if __name__ == "__main__":
    main()
