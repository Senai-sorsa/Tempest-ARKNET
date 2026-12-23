"""Which tropopause table (1991-2023 or <= 2021) made ztrop_clim in the base and fine-tune tables? 20,000 rows <= 2021 each."""
import numpy as np, pandas as pd
from tempest.generator.train import _load
from tempest.geo.tropo_clim import lookup
T = {"bundle": dict(np.load("models/global/bundle_v3/tropo_clim.npz")), "le2021": dict(np.load("data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz"))}
for n, t in T.items(): print(n, {k: t[k].tolist() for k in t if np.asarray(t[k]).size == 1})
g = np.random.default_rng(0)
for p in ("rebuild_g4v3_1M_vfad_tf_ee_tfd25", "rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle"):
    d = _load(f"data/train/{p}.npz"); n = [str(x) for x in d["cond_names"]]
    s = np.sort(g.choice(np.flatnonzero(np.asarray(d["year"]) <= 2021), 20000, replace=False))
    C = np.array(d["cond"][s]); la, lo, z = (C[:, n.index(k)] for k in ("lat", "lon", "ztrop_clim"))
    mo = pd.DatetimeIndex(np.asarray(d["row_time"])[s]).month.to_numpy()
    q = {k: lookup(t, la, lo, mo) for k, t in T.items()}
    print(p); [print("  equal to", k, f"{np.mean(np.abs(v - z) < 1):.4f}") for k, v in q.items()]
    e = q["bundle"] - q["le2021"]; print(f"  bundle vs le2021: differ {np.mean(np.abs(e) > 1):.4f}, rms {np.sqrt((e**2).mean()):.0f} m, max {np.abs(e).max():.0f} m")
