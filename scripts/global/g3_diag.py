"""G3 gate diagnosis, read-only, numpy only (login node, no GPU): python scripts/global/g3_diag.py [RESULTS_DIR]
(1) worst block-CV bands per fold, (2) the ERA5 truth's own step along each seam transect (same rows and bins as
the seam step), (3) Mode F continental vs per-box rows at NM/TX. A RESULTS_DIR other than results/G3 prints only (1)."""
import glob
import sys
import numpy as np
import pandas as pd
from tempest.geo import global_store as gs
from tempest.scoring.spatial import _cond_rows, _shear_t2m, seam_check

R = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "results/G3"
pd.set_option("display.width", 200)
for p in sorted(glob.glob(f"{R}/blk*_cal2021_fair_report/summary.csv")):
    s = pd.read_csv(p).nsmallest(5, "skill_unknown")
    print(f"\n{R} {p.replace(chr(92), '/').split('/')[-2][:4]} worst 5 bands\n", s[["var", "band", "skill_unknown", "skill_gauss", "cov90_unknown"]].round(3).to_string(index=False))
if R != "results/G3":
    sys.exit(0)

for t in ("w", "nm"):
    d, k = _cond_rows(f"data/train/g3_seam_{t}.npz")
    lon = gs.points()["lon"][np.asarray(d["row_point"])[k]]
    sh, t2 = _shear_t2m(np.asarray(d["target"][k], np.float64))
    b = np.floor(lon / 2.0)
    u = np.unique(b)
    st = {"median_t2m": [np.median(t2[b == x]) for x in u], "spread_t2m": [t2[b == x].std() for x in u],
          "shear99": [np.quantile(sh[b == x], 0.99) for x in u]}
    tr = seam_check((u + 0.5) * 2.0, st, {q: np.inf for q in st})
    print(f"\nseam_{t}: ERA5 truth's own largest step (model step in gate_g3.csv), {len(k)} rows, {len(u)} bins\n",
          tr[["stat", "max_step", "at"]].round(3).to_string(index=False))

c, b = (pd.read_csv(f"results/G3/mf_{n}_at_nmtx.csv") for n in ("na", "nmtx"))
j = c.merge(b, on=["lead_days", "var"], suffixes=("_cont", "_box"))
j = j[(j.lead_days >= 1) & (j.lead_days <= 7)]
j["ratio"] = j.crps_cor_cont / j.crps_cor_box
print("\nMode F at NM/TX (ratio < 1 = continental better)\n",
      j.pivot(index="lead_days", columns="var", values="ratio").round(3).to_string(), "\nn per lead:", j.groupby("lead_days").n_cont.first().tolist())
