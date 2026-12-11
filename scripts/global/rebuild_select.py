"""REBUILD T15 (MASTER_PLAN §7): balloon-scored checkpoint selection. Scores the snapshots of one arm on the 2021 selection
set (rebuild_bench.py cases --tag sel; balloon truth, before DEV 2022-23, never 2024-26), paired vs its last step (= what
keep_last saves). The pick is then benched on DEV like any arm.
  python scripts/global/rebuild_bench.py model --tag sel --pt models/rebuild/ARM_stepN.pt --raw --model-out sel_ARM_stepN
  python scripts/global/rebuild_select.py ARM"""
import glob, os, re, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RX


def main(arm):
    fc, ft = RB.case_files("sel")
    c = pd.read_csv(fc)
    assert (c.year <= 2021).all(), "the selection set must stay before DEV"
    z = np.load(ft); assert list(z["case"]) == c.case.tolist()
    y = {v: z[v].astype(float) for v in EG.VARS}
    steps = sorted(int(re.search(r"_step(\d+)\.npz$", f).group(1)) for f in glob.glob(os.path.join(RB.OUT, f"sel_{arm}_step*.npz")))
    assert len(steps) > 1, f"bench at least two snapshots of {arm} on the sel set first"
    cands = {f"step{s}": RB.load_model(f"sel_{arm}_step{s}", c) for s in steps}
    RX.report(f"T15 {arm} snapshots on the 2021 balloon selection set vs the last step", cands, y, np.ones(len(c), bool),
              c.station.to_numpy(), base=f"step{steps[-1]}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
