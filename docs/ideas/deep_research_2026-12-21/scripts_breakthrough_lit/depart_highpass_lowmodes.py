"""EXPLORATORY follow-up of depart_highpass.py (grid chosen after its result: only mode 0, or modes 0-1). Does removing part of the SMOOTH (lowest DCT modes in height) part of the random-day T departure give base targets whose vertical T structure
matches real soundings? Rows <= 2021, nothing fitted: g is a grid, not an estimate. Sonde reference: b5 soundings <= 2021 minus the served mean.
READING RULE set before the run: a variant is worth a training arm if, in the tropics and in 25-55, corr(lo,hi) moves at least half way to the sonde
value and the mean per-level variance stays within 15 % of the sonde's in each of 5-12 and 12-18 km."""
import sys; sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_open_checks")
import oc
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

j_ = np.arange(nh); Q = np.sqrt(2 / nh) * np.cos(np.pi * (j_ + .5) * j_[:, None] / nh); Q[0] /= np.sqrt(2)
P = lambda k: Q[:k].T @ Q[:k]
DT = prof(D); b1, b2 = (H > 5000) & (H <= 12000), H > 12000
ca, k = oc.cases("b5"); yy = oc.truth("b5", k)["T"]; xx = np.load(oc.K + "b5_lr4nf4k_msw3a.npz")["T"][k].astype(np.float32); S = yy - xx.mean(1); S = S[np.isfinite(S).all(1)]
ls = ca.lat.abs().to_numpy()[np.isfinite(yy).all(1)]
def st(x):
    x = x - x.mean(0); v = f(x); return f"corr {np.corrcoef(v[:, 0], v[:, 1])[0, 1]:+.2f} col {v[:, 2].var():5.2f} lo {v[:, 0].var():5.2f} hi {v[:, 1].var():5.2f} | level var 5-12 {x[:, b1].var(0).mean():5.2f} 12-18 {x[:, b2].var(0).mean():5.2f} | step var 5-12 {np.diff(x, axis=1)[:, b1[1:]].var(0).mean():.3f} 12-18 {np.diff(x, axis=1)[:, b2[1:]].var(0).mean():.3f}"
for zt, a, b in (("0-25", 0, 25), ("25-55", 25, 55), ("55-90", 55, 91)):
    q = (np.abs(lat) >= a) & (np.abs(lat) < b); q2 = (ls >= a) & (ls < b); print(zt, "rows", q.sum(), "sondes", q2.sum()); print("  sonde            ", st(S[q2])); print("  members          ", st(E[q].reshape(-1, nh)))
    for tag, x in [("ERA5 only", 0 * DT), ("current", DT)] + [(f"-{g} of modes<{kk}", DT - g * DT @ P(kk)) for kk in (1, 2) for g in (.5, 1.)]: print(f"  {tag:17s}", st((R0 + x)[q]))
