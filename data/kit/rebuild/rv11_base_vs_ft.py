"""RV11 (read-only): is the ensemble-mean overshoot (RV8/RV9 slope / r < 1) made by the balloon fine-tune or inherited from the
ERA5-trained base? DEV 2022-23 within-station slope and split-half r (rv9 stats) for i5e_base, i5f_ft, ra78h_tz1k.
PYTHONPATH=. python -u data/kit/rebuild/rv11_base_vs_ft.py"""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import rebuild_bench as RB
from rv9_member_noise import BANDS, stats, selfcheck
from tempest.profiles.to_heights import HEIGHTS

selfcheck(); c, y, _, cl = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()[dev]
res = {}
for MODEL in (sys.argv[1:] or ("i5e_base", "i5f_ft", "ra78h_tz1k")):   # opt-in: model names from argv
    m = RB.load_model(MODEL, c); print(f"{MODEL}: members {m['u'].shape[1]}")
    for v in "uv":
        for b, (lo, hi) in BANDS.items():
            k = (HEIGHTS >= lo) & (HEIGHTS < hi); rng = np.random.default_rng(1)
            sd, rd = stats(m[v][dev], y[v][dev], np.nanmean(cl[v][dev], 1), st, k, rng)
            res[MODEL, v, b] = sd / rd
            print(f"{MODEL} {v} {b:5s}: DEV slope {sd:.3f} r {rd:.3f} ratio {sd/rd:.2f}")
if sys.argv[1:]: sys.exit()   # argv run: slopes only
d = np.array([res["ra78h_tz1k", v, b] - res["i5e_base", v, b] for v in "uv" for b in BANDS])
print("ra78h - i5e_base ratio diff per cell:", np.round(d, 2))
print(f"cells ft >= 0.10 lower: {(d <= -0.10).sum()}/8, within 0.05: {(abs(d) <= 0.05).sum()}/8")
