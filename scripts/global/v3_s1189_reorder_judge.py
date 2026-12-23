"""V3 s1.189 (b) judge: the served re-order (tempest/output/global_reorder.reorder, api.GLOBAL_REORDER) applied to the bundle_v3
bench members (data/kit/rebuild/dev_model.npz), DEV 2022-23 look only, templates never from the case's own station.
Rule (V3_SPRINT_PLAN s1.189, set 2026-12-23 before the served run, after the bench numbers were seen: a wiring check, not fresh
evidence):
  0. sorted members per height unchanged to 1e-3 (u, v, T);
  1. all five shear scores at least 25 % below the default, range below 0;
  2. balloons above the runs' 95 % level <= .15 on all five shears;
  3. landing energy score from 1, 3, 5, 12, 18 km worse by at most .5 %;
  4. load index and top wind 0-18 km better, range below 0.
Flag off = bit for bit is pinned by tests/test_v3_s1189_reorder.py. Writes <out>.json / .log (never overwritten).

    python scripts/global/v3_s1189_reorder_judge.py data/kit/v3/upper/laneE/s1189_judge_v1
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np  # noqa: E402

import rebuild_bench as RB  # noqa: E402
import v3_flight_tables as FT  # noqa: E402
from tempest.output import global_reorder as GR  # noqa: E402
from tempest_arknet import api  # noqa: E402

out = sys.argv[1]
for e in (".json", ".log"):
    assert not os.path.exists(out + e), f"{out + e} exists (new tag needed)"
os.makedirs(os.path.dirname(out), exist_ok=True)


def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True)
    with open(out + ".log", "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


c, H, dev, st, Y = FT._setup()
bank = GR.load_bank(os.path.join(ROOT, api.GLOBAL_REORDER_BANK))
z = np.load(os.path.join(RB.OUT, "dev_model.npz")); assert list(z["case"]) == c.case.tolist()
idx = np.flatnonzero(dev); sta = c.station.to_numpy()
log(f"bank {api.GLOBAL_REORDER_BANK} templates {len(bank['feat'])}; DEV cases {len(idx)}; same-station templates left out")
R = {v: np.full((len(idx),) + z[v].shape[1:], np.nan) for v in GR.VARS}; used = np.zeros(len(idx), bool); worst = 0.0
for j, i in enumerate(idx):
    x = {v: z[v][i].astype(float) for v in GR.VARS}
    r, used[j] = GR.reorder(x, bank, station=sta[i])
    if used[j]:
        for v in GR.VARS:
            R[v][j] = r[v]; worst = max(worst, float(np.abs(np.sort(r[v], 0) - np.sort(x[v], 0)).max()))
log(f"re-ordered {used.sum()} / {len(idx)}; largest change of a sorted member value {worst:.2e}")
X = {"dev_model": np.stack([z["u"][idx], z["v"][idx]], -1).astype(float), "reorder": np.stack([R["u"], R["v"]], -1)}
T = FT.tables_from(X, log)
P, L = T["peaks"], T["landing"]
r1 = all(P[f"reorder|{m}"]["crps_vs_first"][0] <= -25 and P[f"reorder|{m}"]["crps_vs_first"][2] < 0 for m in FT.SHEARS)
r2 = all(P[f"reorder|{m}"]["above95"] <= .15 for m in FT.SHEARS)
r3 = all(L[f"reorder|{t}"]["es_vs_first"][0] <= .5 for t in FT.TOPS)
r4 = all(P[f"reorder|{m}"]["crps_vs_first"][2] < 0 for m in ("load index", "top wind 0-18"))
rules = {"0_sorted_unchanged_1e-3": worst <= 1e-3, "1_shears_25pct_below_ci_below_0": r1, "2_above95_le_015": r2,
         "3_landing_not_worse_0p5": r3, "4_load_index_top_wind_better": r4}
verdict = "PASS" if all(rules.values()) else "FAIL"
log("rules", rules); log("VERDICT s1189b", verdict)
with open(out + ".json.tmp", "w", encoding="utf-8") as fh:
    json.dump(dict(rules=rules, verdict=verdict, used=int(used.sum()), cases=len(idx), worst_sorted_change=worst, tables=T), fh, indent=1)
os.replace(out + ".json.tmp", out + ".json")
