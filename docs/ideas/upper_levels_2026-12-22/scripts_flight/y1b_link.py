"""Part R3 of y1_temp_19_22.py, repaired: the climatology bench holds missing members, so the strict filter left no case.
Same cases and scores; a case counts when over half its climatology members exist, and they are resampled to 100. T at 16-18 km,
2022-23, ratios only."""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd()
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from earthgram_global import boot, heights  # noqa: E402

R = "data/kit/rebuild/"
c = pd.read_csv(R + "dev_cases.csv")
k = c.year.isin((2022, 2023)).to_numpy()
ic = [int(np.flatnonzero(heights() == h)[0]) for h in (16000, 17000, 18000)]
get = lambda f: np.load(R + f + ".npz")["T"][k][..., ic].astype(float)  # noqa: E731
y = get("dev_truth")
c = c[k].reset_index(drop=True)
rng = np.random.default_rng(0)
B = {"gram 2016": get("dev_gram"), "gram 2026": get("dev_gram26m"), "clim": get("dev_clim"), "recipe": get(sys.argv[1]), "served": get("dev_model")}


def crps(x, yy):
    f = np.full(yy.shape, np.nan)
    for i in range(len(x)):
        for j in range(3):
            z = x[i, :, j][np.isfinite(x[i, :, j])]
            if len(z) < 50 or not np.isfinite(yy[i, j]):
                continue
            z = np.sort(z)
            m = len(z)
            f[i, j] = np.abs(z - yy[i, j]).mean() - ((2 * np.arange(1, m + 1) - m - 1) * z).sum() / (m * (m - 1))
    return np.nanmean(f, 1)


f = {q: crps(x, y) for q, x in B.items()}
ok = np.all([np.isfinite(z) for z in f.values()], 0)
g, a = c.station.to_numpy(), np.abs(c.lat.to_numpy())
print(f"{ok.sum()} cases, {len(set(g[ok]))} stations; CRPS difference in %, below 0 = better than Earth-GRAM")
for nm, w in {"all": ok, "0-23.5": ok & (a < 23.5), "23.5-50": ok & (a >= 23.5) & (a < 50), "50-90": ok & (a >= 50)}.items():
    s = f"{nm:9s}{w.sum():4d}"
    for r in ("gram 2016", "gram 2026"):
        for q in ("clim", "recipe", "served"):
            b = 100 * np.array(boot((f[q] - f[r])[w], g[w], np.random.default_rng(1), 1000)) / f[r][w].mean()
            s += f" | {q} vs {r[5:]} {b[0]:+.1f} [{b[1]:+.1f},{b[2]:+.1f}]"
    print(s)
