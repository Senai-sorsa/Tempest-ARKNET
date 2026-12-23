"""I13 learning curve (info only, 2026-12-11): is the plain HRES Mode F arm (ref_p100: train 2016-20, val 2021, width 512,
depth 3, 30 epochs, constant lr) data-limited? Retrain the same arm on 2018-20 only (3 of 5 years; the most recent kept, so
recency cannot inflate the gap) for 50 epochs (= the same optimiser steps), val 2021, judge both on DEV 2022.
Seed noise = ref_p100 vs ref_s1_p100. Rows data/train/mfg_rows_p100.npz (2016-22); nothing here reads 2023+.
Rule (set before the run), per var x lead band (16 cells), gap = CRPS(2018-20) / CRPS(2016-20) - 1:
  R1 gap > max(2 x seed gap, 0.3 %) in >= 8/16 cells -> data-limited: more training years (pre-2016 HRES or ERA5-forced rows) pay.
  R2 that in <= 3/16 cells -> saturated at five years.  else inconclusive.
  python -u data/kit/info/i13_lc_hres.py train|judge
"""
import os, sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global"]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
OUT = "results/MF_global/ref_lc1820_p100.pt"
r = dict(np.load("data/train/mfg_rows_p100.npz"))
assert not bool(r.pop("fix_rh", False)) and "ratio100" not in r   # same row conventions as ref_p100 (legacy RH, fixed 1.4)
assert r["year"].max() <= 2022

if sys.argv[1] == "train":
    assert not os.path.exists(OUT), f"{OUT} exists: never overwritten"
    mg.TRAIN = (2018, 2020)
    mg.train(r, OUT, None, width=512, depth=3, epochs=50, seed=0)
else:
    k = r["year"] == 2022
    t = {n: v[k] for n, v in r.items()}
    y = t["obs"].astype(np.float64) - t["fc"]   # predict() gives the residual ERA5 - forecast
    c = {}
    for nm in ("ref_p100", "ref_s1_p100", "ref_lc1820_p100"):
        ck = torch.load(f"results/MF_global/{nm}.pt", weights_only=False)
        assert not ck.get("clim") and ck["width"] == 512 and ck["depth"] == 3
        c[nm] = mg.crps_gauss(*mg.predict(ck, mg.lag_inputs(t, False, None)), y)
    n1 = 0
    print(f"I13 judge DEV 2022 (n {len(y):,}): CRPS 2016-20 (seed0), seed gap %, 2018-20-only gap %")
    for L, (lo, hi) in D.LEADS.items():
        jl = (t["lead_h"] >= lo) & (t["lead_h"] <= hi)
        for vi, v in enumerate(D.PROFILE):
            cs = slice(vi * D.NH, (vi + 1) * D.NH)
            a, s, b = (c[n][jl, cs].mean() for n in ("ref_p100", "ref_s1_p100", "ref_lc1820_p100"))
            sg, g = 100 * abs(s / a - 1), 100 * (b / a - 1)
            hit = g > max(2 * sg, 0.3)
            n1 += hit
            print(f"  {L:6s} {v:3s} {a:.3f}  seed {sg:4.2f} %  2018-20 {g:+5.2f} %  {'*' if hit else ''}")
    print(f"cells over the bar: {n1}/16 -> " + ("R1 DATA-LIMITED: more years worth it" if n1 >= 8 else "R2 SATURATED" if n1 <= 3 else "INCONCLUSIVE"))
