"""Freeze 2026-12-12: runtime check of models/global/modeF_v2 (rec_ens2, no mix). GlobalForecast.correct() (ONNX, the served
path, moment-matched over corrector + member) vs the torch checkpoints moment-matched the same way (0nt), on 50 DEV-2022 rows."""
import os, sys
import numpy as np
sys.path.insert(0, os.getcwd())
from tempest.forecast import modeF_global as mf
from tempest.output.global_forecast import GlobalForecast

B = "models/global/modeF_v2"; M = "results/MF_global"
g = GlobalForecast(B)
assert g.status == "pass" and len(g.members) == 1 and not g.mix and g.r_mixed
r = np.load("data/train/mfg_rows_p300_fixrh.npz")
yr = r["valid"].astype("datetime64[Y]").astype(int) + 1970
i = np.sort(np.random.default_rng(0).choice(np.flatnonzero(yr == 2022), 50, replace=False))
s = {k: r[k][i] for k in ("fc", "lat", "lon", "oro", "valid", "lead_h")}
ref = [mf.predict(mf.load_ck(f"{M}/{n}.pt"), mf.inputs(s)) for n in ("mf2r_rec_s0", "mf2r_rec_s1")]
mus = np.stack([p[0] for p in ref]); sds = np.stack([p[1] for p in ref])
mu_r, sd_r = mus.mean(0), np.sqrt((sds ** 2).mean(0) + mus.var(0))
if g.rep_sd is not None:
    sd_r = np.sqrt(sd_r ** 2 + g.rep_sd ** 2)
d = 0.0
for j in range(len(i)):
    mu, sd = g.correct(s["fc"][j], s["lat"][j], s["lon"][j], s["oro"][j], s["valid"][j], s["lead_h"][j])
    d = max(d, float(np.abs(mu - mu_r[j]).max() / max(1e-6, np.abs(mu_r[j]).max())), float(np.abs(sd - sd_r[j]).max() / sd_r[j].max()))
print(f"ens2 ONNX vs torch moment-matched max rel |d| {d:.2e} on {len(i)} DEV-2022 rows; no mix; rh fix_rh")
assert d < 1e-4
print("PASS")
