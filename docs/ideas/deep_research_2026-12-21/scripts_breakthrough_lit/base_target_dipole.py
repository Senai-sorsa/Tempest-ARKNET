"""Where is the T dipole lost: in the base stage's targets (random-day departures) or in what the base learned from them?
Real base network, its own training file, rows <= 2021, CPU, nothing fitted. Residual = target - ensemble mean (16 members); compared with
member - ensemble mean. Layers: lo 5-10 km, hi 12.5-17 km, col = mean of all 44 levels. Reported: corr(lo, hi) and target/member variance ratios.
READING RULE set before the run: if the target WITH departures is >= .10 more negative than the members, the objective/architecture under-learns it
(base-stage functional score is on target); if the departures alone remove it, the target construction is at fault instead."""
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
H = np.asarray(HEIGHTS, float); nh = len(H); it = list(tr.PROFILE).index("T"); prof = lambda r: r[..., it * nh:(it + 1) * nh].cumsum(-1)
K = 16; X = (torch.tensor(C) - n["cm"]) / n["cs"]
with torch.no_grad(): M = np.concatenate([prof((m(X[i:i + 512], K) * n["ts"] + n["tm"]).numpy()) for i in range(0, len(X), 512)])
mu = M.mean(1); R0, R1, E = prof(Y) - mu, prof(Y + D) - mu, M - mu[:, None]
lo, hi = (H >= 5000) & (H <= 10000), (H >= 12500) & (H <= 17000); f = lambda x: np.stack([x[..., lo].mean(-1), x[..., hi].mean(-1), x.mean(-1)], -1)
z = {"target raw": f(R0), "target + departure": f(R1), "departure alone": f(prof(D))[on], "members": f(E).reshape(-1, 3)}
L = {k: (np.abs(lat)[on] if k == "departure alone" else np.repeat(np.abs(lat), K) if k == "members" else np.abs(lat)) for k in z}
print("rows", len(rows), "years", yr[rows].min(), yr[rows].max(), "departures on", round(on.mean(), 2))
for zt, a, b in (("all", 0, 91), ("0-25", 0, 25), ("25-55", 25, 55), ("55-90", 55, 91)):
    print(zt); q = lambda x: x - x.mean(0)
    vm = (z["members"][(L["members"] >= a) & (L["members"] < b)] ** 2).mean(0) * K / (K - 1)
    for k, x in z.items():
        x = x[(L[k] >= a) & (L[k] < b)]; x = x if k == "members" else q(x); r = np.corrcoef(x[:, 0], x[:, 1])[0, 1]
        s = [np.corrcoef(*x[g][:, :2].T)[0, 1] for g in (rng.integers(0, len(x), (100, min(len(x), 6000))) if len(x) <= 6144 else [])]
        v = (x ** 2).mean(0) * (K / (K - 1) if k == "members" else 1 / (1 + 1 / K) if k != "departure alone" else 1) / vm
        print(f"  {k:20s} corr(lo,hi) {r:+.3f}{f' (se {np.std(s):.3f})' if s else ''}  var / member var: lo {v[0]:.2f} hi {v[1]:.2f} col {v[2]:.2f}")
