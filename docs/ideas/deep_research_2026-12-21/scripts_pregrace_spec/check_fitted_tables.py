"""Real fitted tables in the patched copy of train.py. Years <= 2021, CPU. usage: PYTHONPATH=. python check_fitted_tables.py GAIN.npz COND_TABLE.npz RESIDUAL_BANK.npz"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_pregrace as T  # noqa: E402
from tempest.generator import s25_models  # noqa: E402


class F:
    def mktemp(self, n):
        return Path(tempfile.mkdtemp(prefix=n))


gain, cond, bank = sys.argv[1:4]
N = T.mods.__wrapped__(F())[1] if hasattr(T.mods, "__wrapped__") else T.mods.__pytest_wrapped__.obj(F())[1]
N.REPO_ROOT = str(Path.cwd())                              # the copy lives in a temporary folder; configs are read from the repo
H = T.heights(N)
base_cfg = N.load_config("configs/rebuild/i5e_base.toml")
print("arm configs: keys that differ from their parent")
for f in sorted((Path(__file__).resolve().parent / "arms").glob("*.toml")):
    c = N.load_config(str(f))
    par = N.load_config(T._toml(f)["base"])
    assert set(c) - {"base"} <= set(N.DEFAULTS) | set(par), f.name
    print(" ", f.stem, {k: v for k, v in c.items() if k != "base" and par.get(k) != v})

# dr.20 on other rows than the fit is likely to have used (another random draw of the same training table)
D = T._rows(N, "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz", 8000, seed=77)
mb = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=True)["members"][0]
n = {k: v.float() for k, v in mb["norm"].items()}
nm = D["meta"]["cond_names"]
g = lambda k: D["cond"][:, nm.index(k)].astype(float)
lat, doy = g("lat"), np.mod(np.arctan2(g("doy_sin"), g("doy_cos")) / (2 * np.pi) * 365.25, 365.25)
c = {**N.DEFAULTS, **T._toml("configs/rebuild/gxs_lr4nf4k_s100.toml")}
seam = int(np.searchsorted(H, c["ft_anchor_zmin"]))
tab, ed = N.load_splice_gain(gain, "models/rebuild/i5e_base.pt", seam, [0, 1, 2], "cpu")
dp = N.depart_tables(T.BANK, c["depart_vars"], n["ts"].numpy(), lat, doy, 179, var_scale=c["depart_var_scale"], var_zmin=c["depart_var_zmin"], scale_anom=True, scale_zmax=c["depart_scale_zmax"],
                     scale_zmin=c["depart_scale_zmin"], scale_smooth=c["depart_scale_smooth"])
rng = np.random.default_rng(1)
j = dp["start"][dp["key"]] + (rng.random(len(lat)) * dp["cnt"][dp["key"]]).astype(int)
t = (torch.from_numpy(D["target"]) - n["tm"]) / n["ts"]
t0 = t
t = t + torch.as_tensor(dp["bank"][j].astype(np.float32)) * torch.as_tensor(rng.random(len(lat)) < c["depart_prob"])[:, None]
X = (torch.from_numpy(D["cond"][:, :mb["n_cond"]]) - n["cm"]) / n["cs"]
net = s25_models.load_teacher("models/rebuild/i5e_base.pt", n, "cpu")
torch.manual_seed(1)
w = torch.as_tensor(np.clip(1 - (H - H[seam]) / c["ft_anchor_taper"], 0, 1), dtype=torch.float32)
out = {"data": [], "data + departure": [], "now": [], "ft_anchor_gain": [], "base draw": []}
lev = lambda y: ((y * n["ts"] + n["tm"])[..., :132].reshape(*y.shape[:-1], 3, 44)).cumsum(-1)
z = torch.from_numpy(np.digitize(np.abs(lat), ed))
with torch.inference_mode():
    for i in range(0, len(X), 500):
        A = net(X[i:i + 500], 16).float()
        q = slice(i, i + 500)
        k = torch.randint(A.shape[1], (len(A),))
        a = A[torch.arange(len(A)), k]
        m = lev(A).mean(1)
        for name, y in (("data", t0[q]), ("data + departure", t[q]), ("now", N.anchor_splice(t[q], a, seam, n["tm"], n["ts"], 4, 44, [0, 1, 2], w)), ("ft_anchor_gain", N.anchor_splice_gain(t[q], A, k, z[q], seam, n["tm"], n["ts"], 44, tab)), ("base draw", a)):
            out[name].append((lev(y) - m).numpy())
out = {k: np.concatenate(v) for k, v in out.items()}
print("\ndr.20, residual from the base mean: corr of 5-11 with 12-18 km (u, v, T); level sd at 12.5-18 km / that of a base draw")
for lab, q in (("all latitudes", np.abs(lat) < 91), ("0-30", np.abs(lat) < 30), ("30-50", (np.abs(lat) >= 30) & (np.abs(lat) < 50)), ("50-90", np.abs(lat) >= 50)):
    sd0 = out["base draw"][q][..., H > 12500].std(0).mean(-1)
    print(" ", lab)
    for k, x in out.items():
        r = [np.corrcoef(T.layer(N, x[q][:, v], 5000, 10999), T.layer(N, x[q][:, v], 12000, 18000))[0, 1] for v in range(3)]
        print(f"    {k:17s}", np.round(r, 2), np.round(x[q][..., H > 12500].std(0).mean(-1) / sd0, 3))

# dr.14: soundings of the bank itself (truth = ERA5 + own departure)
pr = N._load_one("data/train/balloon_pairs.npz")
yr = np.asarray(pr["time"]).astype("datetime64[Y]").astype(int) + 1970
cand = np.flatnonzero(yr <= 2021)
ok = np.concatenate([(np.isfinite(pr["obs"][r][:, :3] - pr["era"][r][:, :3]).sum(2) >= 36).all(1) for r in np.array_split(cand, 40)])
idx = cand[ok]
if len(idx) > 200_000:
    idx = np.sort(np.random.default_rng(0).choice(idx, 200_000, replace=False))
with np.load(T.BANK) as f, np.load(bank) as f2:
    d0, blat, mon, d1 = f["depart"][:, :3], f["lat"], f["month"], f2["depart"][:, :3]
assert len(idx) == len(d0) and yr[idx].max() <= 2021
key = N.depart_key(blat, (mon.astype(float) - 1) * 30.44 + 15)
s = np.sort(rng.choice(len(idx), 30000, replace=False))
e = pr["era"][idx[s]][:, :3].astype(np.float64)
fin = np.isfinite(e).all((1, 2))
s, e = s[fin], e[fin]
tb = {k: torch.as_tensor(v, dtype=torch.float64) for k, v in N.load_depart_cond(cond, bank).items() if k in ("mu", "sd", "P", "cmean", "W")}
tt = np.zeros((len(s), 179))
tt[:, :132] = np.diff(e, axis=2, prepend=0).reshape(len(s), -1)
sh = N.depart_cond_shift(torch.as_tensor(tt), torch.as_tensor(key[s]), tb, torch.zeros(179, dtype=torch.float64), torch.ones(179, dtype=torch.float64), 44).numpy()[:, :132].reshape(-1, 3, 44).cumsum(2)
own = np.abs(sh + d1[s] - d0[s]).max()
order = np.argsort(key, kind="stable")
st, ct = np.searchsorted(key[order], np.arange(72)), np.bincount(key, minlength=72)
rj = order[st[key[s]] + (rng.random(len(s)) * ct[key[s]]).astype(int)]
anom = lambda x: x - N.cell_mean(x.reshape(len(x), -1), key[s], 72).reshape(x.shape)
tr_, a_, b_ = anom(e + d0[s]), anom(e + d0[rj]), anom(e + sh + d1[rj])
print(f"\ndr.14: conditional part + own residual gives back the own departure within {own:.1e}")
print("sd of (ERA5 + departure) / sd of the real sounding, inside zone x month, unscaled departures: random departure now -> conditional")
for nm_, zz in (("tropics", (2, 3)), ("30-60", (1, 4)), ("polar", (0, 5))):
    q = np.isin(key[s] // 12, zz)
    for v in range(3):
        print(f"  {nm_:8s}{'uvT'[v]}", {int(h): f"{a_[q][:, v, k].std() / tr_[q][:, v, k].std():.2f} -> {b_[q][:, v, k].std() / tr_[q][:, v, k].std():.2f}" for h in (100, 5000, 10000, 15000, 16000, 18000) for k in [int(np.abs(H - h).argmin())]})
