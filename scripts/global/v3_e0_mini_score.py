"""V3 E0 (V3_FINAL_PLAN §4): score the mini baseline e0_mini vs i5e_base (same recipe, full width) and vs station climatology, DEV 2022-23.
Rule (set before the run): PASS if every CRPS cell of e0_mini is within 5 % of i5e_base and, cell by cell, e0_mini and i5e_base are on
the same side of station climatology (ranking kept). Run from the repo root: python scripts/global/v3_e0_mini_score.py [arm]"""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import rebuild_bench as RB, rebuild_exp as RE
arm = sys.argv[1] if len(sys.argv) > 1 else "e0_mini"
c, y, m, cl = RB.load()
dev = c.year.isin([2022, 2023]).to_numpy()
mods = {"i5e_base": RB.load_model("i5e_base", c), arm: RB.load_model(arm, c), "clim": cl}
RE.report(f"E0: {arm} vs i5e_base (and station clim) - DEV 2022-23", mods, y, dev, c.station.to_numpy(), base="i5e_base")
sc = {k: RE.scores(e, y, dev) for k, e in mods.items()}
worst, flips, n = 0.0, [], 0
for met in sc["i5e_base"]:
    if not met.startswith("crps"):
        continue
    b, a, k = (float(np.nanmean(sc[x][met])) for x in ("i5e_base", arm, "clim"))
    rel = (a - b) / b
    worst = max(worst, rel); n += 1
    if (b < k) != (a < k):
        flips.append(met)
    print(f"  {met:24s} base {b:.4f}  {arm} {a:.4f} ({rel:+.1%})  clim {k:.4f}")
ok = worst <= 0.05 and not flips
print(f"RESULT cells {n}, worst {worst:+.1%}, ranking flips {flips}")
print(f"DONE E0 {'PASS' if ok else 'FAIL'}")
