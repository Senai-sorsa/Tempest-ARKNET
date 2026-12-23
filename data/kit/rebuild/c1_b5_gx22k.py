"""C1 / 0kq (2026-12-10): other-years check of the final generator. Raw GX22k vs raw GX22h on the B5 2019-21 sonde bench, seed-paired,
only cases outside the fine-tune train / val rows (rv10_b5_split: none / gap). Stacks left out (V3 / CM1c are fit on B5 2021).
Rule (set before): PASS if on >= 2 of 3 seeds no cell is > 0.3 pt worse with CI > 0 and crps T 12-18 is not worse with CI > 0. Read-only, CPU."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_exp as RE
K = "data/kit/rebuild/"
cb = pd.read_csv(K + "b5_cases.csv"); sp = pd.read_csv(K + "rv10_b5_split.csv")
assert cb.year.between(2019, 2021).all() and sp.case.tolist() == cb.case.tolist()
sel = sp.split.isin(["none", "gap"]).to_numpy(); assert sel.sum() > 1000
tb = np.load(K + "b5_truth.npz"); assert list(tb["case"]) == cb.case.tolist()
y = {v: tb[v].astype(float) for v in ("u", "v", "T")}
st = cb.station.to_numpy()
print("B5 out-of-sample cases:", int(sel.sum()), flush=True)
for s in ("", "_s100", "_s200"):
    cands = {}
    for lab, m in (("GX22h", "gx22h_ssruv" + s), ("GX22k", "gx22k_tfade3" + s)):
        z = np.load(K + f"b5_{m}.npz"); assert list(z["case"]) == cb.case.tolist()
        cands[lab] = {v: z[v].astype(float) for v in ("u", "v", "T")}
    RE.report(f"0kq seed '{s or '0'}': raw GX22k vs raw GX22h, B5 2019-21 out of sample", cands, y, sel, st, base="GX22h", tw=True)
