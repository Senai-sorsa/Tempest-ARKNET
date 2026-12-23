"""Idea 2 ladder step (d): of N random departures from the row's own cell (station offsets removed, top 1 % trimmed, factor 1.4 kept) take the one whose
5-10 minus 12.5-17 km T contrast best continues the row's own contrast anomaly (row minus the mean of its lat-zone x month cell, so no model is needed).
Rows <= 2021. RULE set before the run, as in depart_highpass.py: tropics and 25-55: corr(lo,hi) at least half way from current to the sonde value, level
variance within 15 % of the sonde's at 5-12 and 12-18 km. N = 2, 4, 8 fixed in advance; tropics-only pass is stated as such."""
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
cnt0 = dep["cnt"][dep["key"]]; u1, u2 = rng.random(len(rows)), rng.random(len(rows))
def drawn(bank, vs):
    dp = tr.depart_tables(bank, c["depart_vars"], ts, lat, doy, Y.shape[1], vs, None, c["depart_demean"], c["depart_var_zmin"], c["depart_scale_anom"],
                       c["depart_scale_zmax"], c["depart_zone_scale"], c["depart_scale_zmin"], c["depart_scale_smooth"], c["depart_var_zmax"], c["depart_demean_zmin"])
    cnt = dp["cnt"][dp["key"]]; j = dp["start"][dp["key"]] + np.minimum((u1 * cnt).astype(int), np.maximum(cnt - 1, 0))
    return np.asarray(dp["bank"])[np.minimum(j, len(dp["bank"]) - 1)] * ((cnt > 0) & (u2 < c["depart_prob"]))[:, None] * ts
def edit(trim):
    b = dict(np.load(c["depart_bank"])); x = b["depart"][:, tr.PROFILE.index("T")].astype(np.float64); l = b["lat"]
    zn = np.digitize(abs(l), [25, 55]); _, g = np.unique(l, return_inverse=True)
    mean = lambda x, g: (np.stack([np.bincount(g, x[:, k]) for k in range(x.shape[1])], 1) / np.bincount(g)[:, None])[g]
    zm = mean(x, zn); x = x - mean(x, g) + zm
    if trim:
        k = abs((x - zm).mean(1)); th = np.array([np.quantile(k[zn == z], .99) for z in range(3)])[zn]; x = np.where((k > th)[:, None], zm, x)
    b["depart"] = b["depart"].copy(); b["depart"][:, tr.PROFILE.index("T")] = x; p = f"{SCR}/bank_t{int(trim)}.npz"; np.savez(p, **b); return p
SCR = sys.argv[1]; V = dict(c["depart_var_scale"]); V1 = {**V, "T": 1.0}; pS, pT = edit(False), edit(True)
D = drawn(c["depart_bank"], V)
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
YT = prof(Y + tm); con = lambda x: x[:, lo].mean(1) - x[:, hi].mean(1)
key = dep["key"]; cr = con(YT); cr = cr - (np.bincount(key, cr, 72) / np.maximum(np.bincount(key, minlength=72), 1))[key]
base_u1 = u1.copy(); draws = []
for _ in range(8):
    draws.append(prof(drawn(pT, V))); u1 = rng.random(len(rows))
def pick(N):
    s_ = np.stack([con(x) * np.sign(cr) for x in draws[:N]]); return np.stack(draws[:N])[s_.argmax(0), np.arange(len(rows))]
ARMS = [("ERA5 only", 0 * DT), ("current", DT), ("station+trim N=1", draws[0])] + [(f"contrast pick N={N}", pick(N)) for N in (2, 4, 8)]
for zt, a, b in (("0-25", 0, 25), ("25-55", 25, 55), ("55-90", 55, 91)):
    q = (np.abs(lat) >= a) & (np.abs(lat) < b); q2 = (ls >= a) & (ls < b); print(zt, "rows", q.sum(), "sondes", q2.sum()); print("  sonde            ", st(S[q2])); print("  members          ", st(E[q].reshape(-1, nh)))
    for tag, x in ARMS: print(f"  {tag:17s}", st((R0 + x)[q]))
