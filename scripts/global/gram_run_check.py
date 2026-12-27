"""Is an Earth-GRAM benchmark file complete? python scripts/global/gram_run_check.py FILE.npz CASES.csv OUT.json [CASE ...]
PASS: every case is there in the same order and u, v, T have no gap. A CASE named at the end may be empty, but only as a whole
(a bad balloon record Earth-GRAM cannot run); v3_goal2_table.py leaves an empty case out on both sides. Prints counts only, never a value."""
import json, sys
import numpy as np
import pandas as pd

f, cases, out, *bad = sys.argv[1:]
c = pd.read_csv(cases).case.astype(str).tolist()
with np.load(f) as z:
    r = dict(cases=len(c), same_order=z["case"].astype(str).tolist() == c, shape=list(z["T"].shape), gaps={k: int((~np.isfinite(z[k])).sum()) for k in "uvT"})
    use = np.array([k not in bad for k in c]); r["named_empty"] = [k for k in bad if k in c and not any(np.isfinite(z[v][c.index(k)]).any() for v in "uvT")]
    r["other_gaps"] = sum(int((~np.isfinite(z[k][use])).sum()) for k in "uvT")
r["verdict"] = "PASS" if r["same_order"] and not r["other_gaps"] and r["named_empty"] == bad else "FAIL"
print(r)
if r["verdict"] == "FAIL":
    raise SystemExit(1)
json.dump(r, open(out, "w"))
