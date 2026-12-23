"""NOT ADOPTED (0og: the mix picks carry selection optimism across lat bands; shipped Mode F = rec_ens2 only).
Ran as models/global/modeF_v2 first, then moved to models/global/modeF_v2_mix3L. Freeze 2026-12-12: runtime check of models/global/modeF_v2. GlobalForecast.arms() (ONNX, the served path) vs the torch
checkpoints on 50 DEV-2022 rows of the training rows file; lead-band weight pick vs the 0ny-b eval rule (lead_lo <= h <= lead_hi)."""
import os, sys
import numpy as np
sys.path.insert(0, os.getcwd())
from tempest.forecast import modeF_global as mf
from tempest.output.global_forecast import GlobalForecast
from tempest.geo import clim_global as cg

B = "models/global/modeF_v2_mix3L"; M = "results/MF_global"
g = GlobalForecast(B)
assert g.status == "pass" and len(g.members) == 1 and g.mix and g.mix_w.shape == (4, 3, mf.D)
r = np.load("data/train/mfg_rows_p300_fixrh.npz")
yr = r["valid"].astype("datetime64[Y]").astype(int) + 1970
i = np.sort(np.random.default_rng(0).choice(np.flatnonzero(yr == 2022), 50, replace=False))
s = {k: r[k][i] for k in ("fc", "lat", "lon", "oro", "valid", "lead_h")}
cks = [mf.load_ck(f"{M}/{n}.pt") for n in ("mf2r_rec_s0", "mf2r_rec_s1", "mf2q_clim_s0")]
clim = cg.load(os.path.join(B, "clim.npz"))
ref = [mf.predict(cks[0], mf.inputs(s)), mf.predict(cks[1], mf.inputs(s)), mf.predict(cks[2], mf.inputs(s, clim=clim))]
d = 0.0
for j in range(len(i)):
    a = g.arms(s["fc"][j], s["lat"][j], s["lon"][j], s["oro"][j], s["valid"][j], s["lead_h"][j])
    for k in range(3):
        d = max(d, float(np.abs(a[k][0] - ref[k][0][j]).max() / max(1e-6, np.abs(ref[k][0][j]).max())),
                float(np.abs(a[k][1] - ref[k][1][j]).max() / ref[k][1][j].max()))
W = np.load("data/kit/rebuild/final_combo/mf2q_mix3L_noQ02_w.npz")
for h in (0, 24, 48, 49, 120, 121, 192, 193, 240):
    b = int(np.searchsorted(g.mix["lead_hi"], h)); e = int(np.flatnonzero((W["lead_lo"] <= h) & (h <= W["lead_hi"]))[0])
    assert b == e, (h, b, e)
assert (g.mix_w[0, 2] == 0).all(), "clim arm must be off at 0-2 d"
print(f"arms ONNX vs torch max rel |d| {d:.2e} on {len(i)} DEV-2022 rows; lead bands match the eval rule; clim arm off 0-2 d")
assert d < 1e-4
print("PASS")
