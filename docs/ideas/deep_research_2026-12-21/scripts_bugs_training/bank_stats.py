"""Departure bank as the trainer sees it: raw vs after the recipe's switches. Cell mean (rms over 72 cells, equal weight) and within-cell sd by height."""
import numpy as np, torch, tomllib
from tempest.generator import train as tr
mb = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=True)["members"][0]; ts = mb["norm"]["ts"].numpy().astype(float); nh = 44; H = np.asarray(tr.HEIGHTS)
c = tomllib.load(open("configs/rebuild/gxs_lr4nf4k_s100.toml", "rb")); hs = [0, 2, 4, 6, 8, 11, 17, 27, 33, 41]; print("km", H[hs] / 1e3)
for tag, kw in {"raw": {}, "recipe": dict(var_scale=c["depart_var_scale"], var_zmin=c["depart_var_zmin"], scale_anom=True, scale_zmax=c["depart_scale_zmax"], scale_zmin=c["depart_scale_zmin"], scale_smooth=c["depart_scale_smooth"])}.items():
    d = tr.depart_tables(c["depart_bank"], c["depart_vars"], ts, np.zeros(1), np.zeros(1), len(ts), **kw); k = np.repeat(np.arange(72), d["cnt"])
    for vi, v in enumerate("uvT"):
        B = np.cumsum(d["bank"][:, vi * nh:(vi + 1) * nh].astype(np.float32) * ts[vi * nh:(vi + 1) * nh].astype(np.float32), 1)[:, hs]
        m = np.stack([np.bincount(k, B[:, i], 72) / d["cnt"] for i in range(len(hs))], 1); sd = np.stack([np.bincount(k, (B[:, i] - m[k, i]) ** 2, 72) / d["cnt"] for i in range(len(hs))], 1)
        print(tag, v, "mean", np.round(m.mean(0), 2), "\n      rms cell mean", np.round(np.sqrt((m ** 2).mean(0)), 2), "\n      sd", np.round(np.sqrt(sd.mean(0)), 2))
