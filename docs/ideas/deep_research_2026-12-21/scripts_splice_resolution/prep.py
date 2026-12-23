"""Cache for compare.py: base-model levels (u, v, T) on 16000 real training rows <= 2021, with and without the recipe's departure draw, plus the real anchor_splice of the recipe. CPU."""
import numpy as np, torch, tomllib, sys
from tempest.generator import train as tr, s25_models
torch.manual_seed(5); rng = np.random.default_rng(5); torch.set_num_threads(4)
D = tr._load("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz"); yr = np.asarray(D["year"]); assert yr.max() <= 2021
idx = np.sort(rng.choice(len(yr), 16000, replace=False))
mb = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=True)["members"][0]; n = {k: v.float() for k, v in mb["norm"].items()}; nc = mb["n_cond"]
cond = np.asarray(D["cond"][idx], np.float32); nm = [str(x) for x in D["cond_names"]]; col = lambda k: cond[:, nm.index(k)].astype(float)
lat, doy = col("lat"), np.mod(np.arctan2(col("doy_sin"), col("doy_cos")) / (2 * np.pi) * 365.25, 365.25)
c = (torch.from_numpy(cond[:, :nc]) - n["cm"]) / n["cs"]; t = (torch.from_numpy(np.asarray(D["target"][idx], np.float32)) - n["tm"]) / n["ts"]
H = np.asarray(tr.HEIGHTS, float); nh = 44; P = 176; tm, ts = n["tm"], n["ts"]; s = int(np.searchsorted(H, 11000.)); lev = lambda y: (y[..., :P] * ts[:P] + tm[:P]).reshape(*y.shape[:-1], 4, nh).cumsum(-1)[..., :3, :]
cfg = tomllib.load(open("configs/rebuild/gxs_lr4nf4k_s100.toml", "rb"))
dp = tr.depart_tables(cfg["depart_bank"], cfg["depart_vars"], ts.numpy(), lat, doy, len(tm), var_scale=cfg["depart_var_scale"], var_zmin=cfg["depart_var_zmin"], scale_anom=True,
    scale_zmax=cfg["depart_scale_zmax"], scale_zmin=cfg["depart_scale_zmin"], scale_smooth=cfg["depart_scale_smooth"])
j = dp["start"][dp["key"]] + (rng.random(len(idx)) * dp["cnt"][dp["key"]]).astype(int)
td = t + torch.as_tensor(dp["bank"][j].astype(np.float32)) * torch.as_tensor(rng.random(len(idx)) < cfg["depart_prob"])[:, None]
T = s25_models.load_teacher("models/rebuild/i5e_base.pt", n, "cpu"); hz = torch.as_tensor(H); w = (1 - (hz - hz[s]) / 4500).clamp(0, 1).float()
mu, sd, dr, now = [], [], [], []; K = 24; C = np.zeros((3, 132, 132)); zi = np.digitize(abs(lat), [30, 50]); N = np.zeros(3)
with torch.inference_mode():
    for i in range(0, len(idx), 500):
        q = slice(i, i + 500); a = T(c[q], 4 * K).float(); a = a[:, torch.randperm(4 * K)]; L = lev(a); m = L.mean(1); e = (L - m[:, None]).flatten(2).numpy()
        for z in range(3):
            k = zi[q] == z; f = e[k].reshape(-1, 132).astype(float); C[z] += f.T @ f; N[z] += len(f) * (1 - 1 / (4 * K))
        mu.append(m.numpy()); sd.append(L.std(1).numpy()); dr.append(L[:, :16].numpy()); now.append(lev(tr.anchor_splice(td[q], a[:, 0], s, tm, ts, 4, nh, [0, 1, 2], w)).numpy())
np.savez(sys.argv[1], mu=np.concatenate(mu), sd=np.concatenate(sd), dr=np.concatenate(dr), now=np.concatenate(now), t=lev(t).numpy(), td=lev(td).numpy(), lat=lat, year=yr[idx], C=C / N[:, None, None], n=N, w=w.numpy())
print("rows", len(idx), "years", yr[idx].min(), yr[idx].max(), "zones", np.bincount(zi))
