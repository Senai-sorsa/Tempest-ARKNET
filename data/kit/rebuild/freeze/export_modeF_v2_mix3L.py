"""NOT ADOPTED (0og: the mix picks carry selection optimism across lat bands; shipped Mode F = rec_ens2 only).
Ran as models/global/modeF_v2 first, then moved to models/global/modeF_v2_mix3L. Freeze 2026-12-12: export the Mode F v2 bundle = mf2r_rec_ens2 (rec_s0 + rec_s1) + D5 3-arm mix with the
lead-banded v3 weights (mf2q_mix3L_noQ02_w.npz, clim arm off at 0-2 d). New folder; export() refuses to overwrite."""
import os, sys
import numpy as np
sys.path.insert(0, os.getcwd())
from tempest.forecast import modeF_global as mf
from tempest.forecast import modeF_global_eval as ev
from tempest.forecast.modeF_global import PROFILE, HEIGHTS

H = np.asarray(HEIGHTS)
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}   # as mf2q_mix3.py


def w_cols(wvb):
    """copy of mf_mix_mm.w_cols (0ny-b eval): (V, bands, K) var x band weights -> (K, D), column = var * NH + height."""
    w = np.zeros((wvb.shape[-1], len(PROFILE) * len(H)))
    for vi in range(len(PROFILE)):
        for bi, (lo, hi) in enumerate(BANDS.values()):
            w[:, vi * len(H) + np.where((H >= lo) & (H < hi))[0]] = wvb[vi, bi][:, None]
    assert np.allclose(w.sum(0), 1)
    return w


M = "results/MF_global"
W = np.load("data/kit/rebuild/final_combo/mf2q_mix3L_noQ02_w.npz")
assert (np.diff(np.r_[-1, W["lead_hi"]]) > 0).all() and (W["lead_lo"][1:] == W["lead_hi"][:-1] + 1).all()   # contiguous bands = runtime searchsorted
WL = np.stack([w_cols(x) for x in W["w"]])   # (L, K, D)
assert list(W["arms"]) == [f"{M}/mf2r_rec_s0.pt", f"{M}/mf2r_rec_s1.pt", f"{M}/mf2q_clim_s0.pt"] and int(W["fit_year"]) <= 2021
ck, s1, q = (mf.load_ck(f"{M}/{n}.pt") for n in ("mf2r_rec_s0", "mf2r_rec_s1", "mf2q_clim_s0"))
man, g = ev.export(ck, f"{M}/eval_do01_p100_2021/copula.npz", "data/train/mfg_rows_p300_fixrh.npz", "models/global/modeF_v2_mix3L",
                   gates="data/kit/rebuild/freeze/gates_modeF_v2.json", version="modeF_v2_mix3L", members=[s1],
                   mix=dict(q=q, w=WL, clim="models/global/clim_1deg_le2020.npz", lead_hi=W["lead_hi"]))
print("onnx vs torch", man["onnx_vs_torch_maxabs"], "status", g["status"], "mix", man.get("mix", {}).get("lead_hi"))
