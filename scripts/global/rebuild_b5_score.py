"""B5-lite: score arms on the 2019-21 out-of-time set (rebuild_bench --tag b5). CRPS per var x band (% vs the first arm),
5-95 / 1-99 miss rates. Never reads DEV or 2024-26.  python b5_score.py t46c_wind_half t59p_le2018 t59p_balloon_wbank_t17s500"""
import os, sys
import numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import earthgram_global as EG, rebuild_bench as RB
from h9a_lag_pairs import crps_ens

BANDS = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]
fc, ft = RB.case_files("b5")
c = pd.read_csv(fc); z = np.load(ft); assert list(z["case"]) == c.case.tolist() and c.year.between(2019, 2021).all()
H = EG.heights(); arms = sys.argv[1:]
M = {a: RB.load_model("b5_" + a, c) for a in arms}
rows = []
for v in EG.VARS:
    y = z[v].astype(float)
    for a in arms:
        X = M[a][v]
        cr = crps_ens(np.moveaxis(X, 1, 0), y)
        lo_, hi_ = np.nanquantile(X, [.05, .95], 1), np.nanquantile(X, [.01, .99], 1)
        ok = np.isfinite(y) & np.isfinite(X).all(1)
        r = dict(var=v, arm=a)
        for lo, hi in BANDS:
            b = ok & ((H >= lo) & (H < hi))[None]
            r[f"{lo // 1000}-{hi // 1000} km"] = cr[b].mean()
        r["miss5-95"] = ((y < lo_[0]) | (y > lo_[1]))[ok].mean()
        r["miss1-99"] = ((y < hi_[0]) | (y > hi_[1]))[ok].mean()
        rows.append(r)
df = pd.DataFrame(rows)
print(f"B5-lite: {len(c)} cases 2019-21, 44 stations; CRPS (m/s, K) and % vs {arms[0]}; nominal misses for 100 members .118 / .039")
for v, g in df.groupby("var", sort=False):
    g = g.set_index("arm"); base = g.iloc[0]
    for a, r in g.iterrows():
        bands = "  ".join(f"{k} {r[k]:.3f} ({100 * (r[k] / base[k] - 1):+.1f}%)" for k in g.columns if k.endswith("km"))
        print(f"{v} {a:28s} {bands}  miss {r['miss5-95']:.3f}/{r['miss1-99']:.3f}")
