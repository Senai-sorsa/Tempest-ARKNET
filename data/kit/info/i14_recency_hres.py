"""I14 recency (info only, 2026-12-11): does the training window's age matter for the plain HRES Mode F arm? Same recipe as
I13 (ref_p100 settings, 50 epochs), trained on 2016-18 instead of 2018-20 (same size), val 2021, judged on DEV 2022.
Seed noise = ref_p100 vs ref_s1_p100. Rows data/train/mfg_rows_p100.npz; nothing here reads 2023+.
Rule (set before the run), per var x lead band (16 cells), gap = CRPS(2016-18) / CRPS(2018-20) - 1:
  R1 gap > max(2 x seed gap, 0.3 %) in >= 8/16 cells -> drift: recent years matter (add 2021 at the freeze retrain, weight recency).
  R2 that in <= 3/16 cells -> no drift: years are interchangeable.  else inconclusive.
  python -u data/kit/info/i14_recency_hres.py train|judge
"""
import os, sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global"]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
OUT = "results/MF_global/ref_lc1618_p100.pt"
r = dict(np.load("data/train/mfg_rows_p100.npz"))
assert not bool(r.pop("fix_rh", False)) and "ratio100" not in r   # same row conventions as ref_p100 (legacy RH, fixed 1.4)
assert r["year"].max() <= 2022

if sys.argv[1] == "train":
    assert not os.path.exists(OUT), f"{OUT} exists: never overwritten"
    mg.TRAIN = (2016, 2018)
    mg.train(r, OUT, None, width=512, depth=3, epochs=50, seed=0)
else:
    k = r["year"] == 2022
    t = {n: v[k] for n, v in r.items()}
    y = t["obs"].astype(np.float64) - t["fc"]   # predict() gives the residual ERA5 - forecast
    c = {}
    for nm in ("ref_p100", "ref_s1_p100", "ref_lc1820_p100", "ref_lc1618_p100"):
        ck = torch.load(f"results/MF_global/{nm}.pt", weights_only=False)
        assert not ck.get("clim") and ck["width"] == 512 and ck["depth"] == 3
        c[nm] = mg.crps_gauss(*mg.predict(ck, mg.lag_inputs(t, False, None)), y)
    n1 = 0
    print(f"I14 judge DEV 2022 (n {len(y):,}): CRPS 2018-20, seed gap %, 2016-18 vs 2018-20 gap %")
    for L, (lo, hi) in D.LEADS.items():
        jl = (t["lead_h"] >= lo) & (t["lead_h"] <= hi)
        for vi, v in enumerate(D.PROFILE):
            cs = slice(vi * D.NH, (vi + 1) * D.NH)
            a0, s, a, b = (c[n][jl, cs].mean() for n in ("ref_p100", "ref_s1_p100", "ref_lc1820_p100", "ref_lc1618_p100"))
            sg, g = 100 * abs(s / a0 - 1), 100 * (b / a - 1)
            hit = g > max(2 * sg, 0.3)
            n1 += hit
            print(f"  {L:6s} {v:3s} {a:.3f}  seed {sg:4.2f} %  2016-18 {g:+5.2f} %  {'*' if hit else ''}")
    print(f"cells over the bar: {n1}/16 -> " + ("R1 DRIFT: recent years matter" if n1 >= 8 else "R2 NO DRIFT" if n1 <= 3 else "INCONCLUSIVE"))
