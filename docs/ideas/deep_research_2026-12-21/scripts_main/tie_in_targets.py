"""dr.37: where is the u-v-T tie lost: in the base stage's training targets (ERA5 + random-day balloon departure) or in the net?
Real base network, its own training file, rows <= 2021, CPU, nothing fitted (setup copied from scripts_breakthrough_lit/base_target_dipole.py).
Residual = target - ensemble mean (16 members), members = member - ensemble mean, v poleward, band means. Pairs as in scripts_innov_outside/tie_stages.py.
READING RULE set before the run (25-55 deg, v0-1 x T0-1 and u5-12 x T1-5): if the target WITH departures is >= .10 stronger than the members, the net or its loss
does not learn the tie; if departures alone take it away (raw target >= .10 stronger than target + departure), the target construction is (also) at fault."""
import numpy as np, torch
from tempest.generator import train as tr
from tempest.generator.model import make_generator
from tempest.profiles.to_heights import HEIGHTS
torch.manual_seed(0); rng = np.random.default_rng(1)
d = tr._load("data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz")
yr = np.asarray(d["year"]); rows = np.sort(rng.choice(np.flatnonzero(yr <= 2021), 6144, replace=False))
C, Y = (np.asarray(d[k][rows], np.float32) for k in ("cond", "target")); names = list(np.asarray(d["cond_names"]))
mb = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=False)["members"][0]; c = mb["cfg"]
m = make_generator("mlp", mb["n_cond"], mb["n_out"], c["noise_dim"], c["width"], c["depth"], linear_cols=mb["linear_cols"], **mb["model_kw"])
m.load_state_dict(mb["state"]); m.eval(); assert list(mb["cond_names"]) == names
n = {k: torch.as_tensor(np.asarray(v), dtype=torch.float32) for k, v in mb["norm"].items()}; tm, ts = n["tm"].numpy(), n["ts"].numpy()
lat = C[:, names.index("lat")].astype(float); doy = np.mod(np.arctan2(C[:, names.index("doy_sin")], C[:, names.index("doy_cos")]) / (2 * np.pi) * 365.25, 365.25)
dep = tr.depart_tables(c["depart_bank"], c["depart_vars"], ts, lat, doy, Y.shape[1], c["depart_var_scale"], None, c["depart_demean"], c["depart_var_zmin"], c["depart_scale_anom"],
                       c["depart_scale_zmax"], c["depart_zone_scale"], c["depart_scale_zmin"], c["depart_scale_smooth"], c["depart_var_zmax"], c["depart_demean_zmin"])
cnt = dep["cnt"][dep["key"]]; j = dep["start"][dep["key"]] + np.minimum((rng.random(len(rows)) * cnt).astype(int), np.maximum(cnt - 1, 0))
on = (cnt > 0) & (rng.random(len(rows)) < c["depart_prob"]); D = np.asarray(dep["bank"])[np.minimum(j, len(dep["bank"]) - 1)] * on[:, None] * ts
H = np.asarray(HEIGHTS, float); nh = len(H);
P = list(tr.PROFILE); sgn = np.sign(lat); iu, iv, it = (P.index(k) for k in "uvT")
B = [(iu, 5000, 12000), (iu, 0, 1000), (iv, 0, 1000), (iv, 1000, 5000), (it, 0, 1000), (it, 1000, 5000)]
def bands(r, s):
    out = []
    for k, a, b in B:
        x = r[..., k * nh:(k + 1) * nh].cumsum(-1)   # every variable is stored as steps between levels
        x = x[..., (H >= a) & (H <= b)].mean(-1); out.append(x * s if k == iv else x)
    return np.stack(out, -1)
K = 16; X = (torch.tensor(C) - n["cm"]) / n["cs"]
with torch.no_grad(): M = np.concatenate([bands((m(X[i:i + 512], K) * n["ts"] + n["tm"]).numpy(), sgn[i:i + 512, None]) for i in range(0, len(X), 512)])
mu = M.mean(1)
z = {"target raw (ERA5)": bands(Y, sgn) - mu, "target + departure": bands(Y + D, sgn) - mu, "departure alone": bands(D, sgn)[on], "members": (M - mu[:, None]).reshape(-1, len(B))}
A = np.abs(lat); L = {k: (A[on] if k == "departure alone" else np.repeat(A, K) if k == "members" else A) for k in z}
Q = [("v0-1 T0-1", 2, 4), ("v1-5 T0-1", 3, 4), ("u5-12 T1-5", 0, 5), ("u0-1 v0-1", 1, 2)]
print("rows", len(rows), "years", yr[rows].min(), yr[rows].max(), "departures on", round(on.mean(), 2))
for a, b in ((0, 25), (25, 55), (55, 91)):
    print(f"|lat| {a}-{b}")
    for k, x in z.items():
        x = x[(L[k] >= a) & (L[k] < b)]; r = np.corrcoef(x.T); print(f"  {k:20s} n {len(x):6d}  " + "  ".join(f"{q} {r[i, j]:+.2f}" for q, i, j in Q))
