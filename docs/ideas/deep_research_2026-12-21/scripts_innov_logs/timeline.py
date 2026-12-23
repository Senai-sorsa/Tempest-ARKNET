"""Where did the total gain come from? CRPS of milestone benches on the same 1056 DEV cases (2022-23), change against station climatology and against the step before (station-block CI)."""
import sys, os, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global", os.path.dirname(os.path.abspath(__file__))]
from sounding_update import *
c = pd.read_csv(B + "dev_cases.csv"); k = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()[k]; y = bench("dev_truth", k); prev = base = None
print("change % per cell:", " ".join(a + b for a, b in J))
for f in ["dev_clim", "t1_base", "t37_vortex_am", "t43_am_daily", "i5f_ft", "ra78h_tz1k", "gx22le_s100", "gxs_stkC_s100", "gxs_lr4nf_s100", "gxs_lr4nf4k_s100", "lr4nf4k_msw3a", "lr4nf4k_msw3a_lqm70s50_sshigh_uv"]:
    if not os.path.exists(B + f + ".npz"): print(f, "missing"); continue
    x = bench(f, k); x = np.where(np.isfinite(x), x, np.nanmean(x, 1)[:, None]); C = crps(x, y); per = {q: np.nanmean(C[:, j], 1) for q, j in J.items()}
    if base is None: base = prev = per; continue
    for n, r in (("vs clim", base), ("vs step before", prev)):
        q = [boot(per[a], r[a], st) for a in J]; print(f"{f:34s} {n:15s} mean {np.mean([z[0] for z in q]):+.2f} | " + " ".join("%+.1f%s" % (z[0], "*" if z[1] * z[2] > 0 else "") for z in q), flush=True)
    prev = per
