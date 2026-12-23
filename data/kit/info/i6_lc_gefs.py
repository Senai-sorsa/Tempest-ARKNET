"""I6 learning curve (info only, 2026-12-11): does the GEFS clim arm (Q = dp6_G_clim, trained 2016-17) still gain from more
training years? Train the same arm on 2016 only (30 epochs = the same optimiser steps as 15 on two years), judge both on 2019.
Seed noise = dp6_G_clim vs dp6_G_clim_s1. Years 2016-19 only (GEFS archive); nothing here reads 2020+.
Rule (set before the run), per var x lead band (16 cells), gap = CRPS(2016 only) / CRPS(2016-17) - 1:
  R1 gap > max(2 x seed gap, 0.5 %) in >= 8/16 cells -> data-limited: more reforecast years (2000-15) are worth a retrain.
  R2 that in <= 3/16 cells -> saturated at this size: extra years not worth it.  else inconclusive.
  python -u data/kit/info/i6_lc_gefs.py train|judge
"""
import os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
from tempest.profiles.to_heights import PROFILE
D.CLIM = os.path.join(ROOT, "results", "MF_global", "clim_1deg_le2015.npz")
TAG = "_clim_lc16"

if sys.argv[1] == "train":
    out = D.arm_path("G", TAG)
    assert not os.path.exists(out), f"{out} exists: never overwritten"
    mg.TRAIN, mg.VAL = (2016, 2016), (2018, 2018)
    mg.train(D.load("G"), out, width=1024, depth=3, epochs=30, cosine=True, dropout=0.1, wd=1e-4, seed=0, lag=False, clim=D._clim())
else:
    z = np.load(D.ROWS)
    te = z["year"] == 2019
    r = {k: v[te] for k, v in z.items()}
    assert r["year"].max() <= 2019
    r["fc"] = r["fc_lag"]
    y = r["obs"]
    c = {t: mg.crps_gauss(*D.preds("G", r, t), y) for t in ("_clim", "_clim_s1", TAG)}
    n1 = n2 = 0
    print("I6 judge 2019: CRPS 2016-17 (seed0), seed gap %, 2016-only gap %")
    for L, (lo, hi) in D.LEADS.items():
        jl = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
        for vi, v in enumerate(PROFILE):
            cs = slice(vi * D.NH, (vi + 1) * D.NH)
            a, s, b = (c[t][jl, cs].mean() for t in ("_clim", "_clim_s1", TAG))
            sg, g = 100 * abs(s / a - 1), 100 * (b / a - 1)
            hit = g > max(2 * sg, 0.5)
            n1 += hit
            print(f"  {L:6s} {v:3s} {a:.3f}  seed {sg:4.2f} %  2016-only {g:+5.2f} %  {'*' if hit else ''}")
    print(f"cells over the bar: {n1}/16 -> " + ("R1 DATA-LIMITED: more years worth it" if n1 >= 8 else "R2 SATURATED" if n1 <= 3 else "INCONCLUSIVE"))
