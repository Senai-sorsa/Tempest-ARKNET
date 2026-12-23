"""I15 add 2021 (info only, 2026-12-11): does adding the 2021 year to the plain HRES Mode F arm's training help on DEV 2022?
Same recipe as ref_p100 (w512 d3, constant lr), trained 2016-21 for 11 epochs (ref_p100's best epoch was 10); 2021 is then both
train and validation, so the kept checkpoint is ~the last epoch. Judged on DEV 2022 vs ref_p100; seed noise = ref_p100 vs
ref_s1_p100. Rows data/train/mfg_rows_p100.npz; nothing here reads 2023+.
Rule (set before the run), per var x lead band (16 cells), gap = CRPS(2016-21) / CRPS(2016-20) - 1, bar = max(2 x seed gap, 0.3 %):
  R1 gap < -bar in >= 8/16 cells and no cell gap > +bar -> HELPS: train the freeze retrain on 2016-21.
  R2 gap < -bar in <= 3/16 cells -> no gain.  else inconclusive.
  python -u data/kit/info/i15_add2021_hres.py train|judge
"""
import os, sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global"]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
OUT = "results/MF_global/ref_add21_p100.pt"
r = dict(np.load("data/train/mfg_rows_p100.npz"))
assert not bool(r.pop("fix_rh", False)) and "ratio100" not in r   # same row conventions as ref_p100 (legacy RH, fixed 1.4)
assert r["year"].max() <= 2022

if sys.argv[1] == "train":
    assert not os.path.exists(OUT), f"{OUT} exists: never overwritten"
    mg.TRAIN = (2016, 2021)
    mg.train(r, OUT, None, width=512, depth=3, epochs=11, seed=0)
else:
    k = r["year"] == 2022
    t = {n: v[k] for n, v in r.items()}
    y = t["obs"].astype(np.float64) - t["fc"]   # predict() gives the residual ERA5 - forecast
    c = {}
    for nm in ("ref_p100", "ref_s1_p100", "ref_add21_p100"):
        ck = torch.load(f"results/MF_global/{nm}.pt", weights_only=False)
        assert not ck.get("clim") and ck["width"] == 512 and ck["depth"] == 3
        c[nm] = mg.crps_gauss(*mg.predict(ck, mg.lag_inputs(t, False, None)), y)
    n1 = nw = 0
    print(f"I15 judge DEV 2022 (n {len(y):,}): CRPS 2016-20 (seed0), seed gap %, 2016-21 gap %")
    for L, (lo, hi) in D.LEADS.items():
        jl = (t["lead_h"] >= lo) & (t["lead_h"] <= hi)
        for vi, v in enumerate(D.PROFILE):
            cs = slice(vi * D.NH, (vi + 1) * D.NH)
            a, s, b = (c[n][jl, cs].mean() for n in ("ref_p100", "ref_s1_p100", "ref_add21_p100"))
            sg, g = 100 * abs(s / a - 1), 100 * (b / a - 1)
            bar = max(2 * sg, 0.3)
            hit = g < -bar
            n1 += hit; nw += g > bar
            print(f"  {L:6s} {v:3s} {a:.3f}  seed {sg:4.2f} %  2016-21 {g:+5.2f} %  {'*' if hit else ''}")
    print(f"cells better than -bar: {n1}/16, worse than +bar: {nw} -> " + ("R1 HELPS: train on 2016-21" if n1 >= 8 and nw == 0 else "R2 NO GAIN" if n1 <= 3 else "INCONCLUSIVE"))
