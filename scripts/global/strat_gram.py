"""Earth-GRAM 2016 (NCEP) above 18 km at the 704 global comparison cases, the baseline for the stratosphere extension.

    .venv/Scripts/python -W ignore scripts/global/strat_gram.py --jobs 12   # -> data/kit/global_earthgram_ncep_strat.npz

Same runner, cases, seeds and 100 Monte Carlo profiles as earthgram_global.py gram; heights = station elevation + EXT_M.
"""
import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "new_plan_kit")]
KIT = os.path.join(ROOT, "data", "kit")
EXT_M = np.array([*range(19_000, 30_001, 1000), 32_000, 34_000], float)   # heights above ground, as tempest/output/strat_ext.py


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    from b9_earthgram_run import COLS, run_case
    c = pd.read_csv(os.path.join(KIT, "global_cases.csv"))
    if a.limit:
        c = c.iloc[:a.limit]
    work = os.path.join(ROOT, "data", "earthgram", "runs", "global_ncep_strat")
    os.makedirs(work, exist_ok=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        A = np.stack(list(ex.map(lambda ir: run_case(ir[0], ir[1], ir[1].elev + EXT_M, "ncep", 100, work), c.iterrows())))
    j = {k: i for i, k in enumerate(COLS)}
    tag = "_smoke" if a.limit else ""
    np.savez_compressed(os.path.join(KIT, f"global_earthgram_ncep_strat{tag}.npz"), case=c.case.to_numpy(str), heights=EXT_M,
                        u=A[..., j["EWpert"]].astype(np.float32), v=A[..., j["NSpert"]].astype(np.float32), T=A[..., j["Tpert"]].astype(np.float32),
                        p=A[..., j["PresPert"]].astype(np.float32))
    print(f"wrote global_earthgram_ncep_strat{tag}.npz: {A.shape}; median T {np.median(A[..., j['Tpert']]):.1f} K")


if __name__ == "__main__":
    main()
