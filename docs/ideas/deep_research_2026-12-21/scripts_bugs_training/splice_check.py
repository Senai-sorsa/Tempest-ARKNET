"""Variance and cross-seam correlation of the ft_anchor target: linear taper vs regression gain (Matheron). CPU, rows <= 2021 only."""
import numpy as np, torch, tomllib
from tempest.generator import train as tr, s25_models
torch.manual_seed(0); rng = np.random.default_rng(0); torch.set_num_threads(4)
P = "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz"
D = tr._load(P); yr = np.asarray(D["year"]); print({k: getattr(v, "shape", None) for k, v in D.items() if getattr(v, "size", 0) > 1000})
print("year==0 rows", (yr == 0).sum(), "of", len(yr), "range", yr[yr > 0].min(), yr.max())
ok = np.flatnonzero((yr >= 1991) & (yr <= 2021)); idx = np.sort(rng.choice(ok, 4000, replace=False))
ck = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=True); mb = ck["members"][0]
n = {k: v.float() for k, v in mb["norm"].items()}; nc = mb["n_cond"]
cond = np.stack([D["cond"][i] for i in idx]).astype(np.float32)
names_ = [str(x) for x in D["cond_names"]]; q = {k: np.asarray(D["cond"][:, names_.index(k)]) for k in ("lat", "doy_sin", "doy_cos")}
lat = q["lat"][idx].astype(float); doy = np.mod(np.arctan2(q["doy_sin"][idx], q["doy_cos"][idx]) / (2 * np.pi) * 365.25, 365.25)
trm, vam = tr.split(yr, np.stack([q["doy_sin"], q["doy_cos"]], 1), ["doy_sin", "doy_cos"], {"val_block_frac": 0.1}); print("train share", trm.mean(), "val", vam.mean())
y = torch.as_tensor(np.stack([D["target"][i] for i in idx]).astype(np.float32))
names = [str(x) for x in mb["cond_names"]]; dn = [str(x) for x in D["cond_names"]][:nc]; print("cols match", names == dn)
c = (torch.as_tensor(cond[:, :nc]) - n["cm"]) / n["cs"]
T = s25_models.load_teacher("models/rebuild/i5e_base.pt", n, "cpu")
H = np.asarray(tr.HEIGHTS, float); nh = len(H); s = int(np.searchsorted(H, 11000.)); np_ = 4 * nh
with torch.no_grad():
    a = torch.cat([T(c[i:i + 200], 64).float() for i in range(0, len(c), 200)])[:, :, :np_]   # B,64,176 mixture over 4 members
tm, ts = n["tm"], n["ts"]
lev = lambda t: (t * ts[:np_] + tm[:np_]).reshape(*t.shape[:-1], 4, nh).cumsum(-1)
A = lev(a); mu = A.mean(1); Ad = (A - mu[:, None]) * np.sqrt(64 / 63)
t = (y - tm) / ts if y.shape[1] == len(tm) else None; assert t is not None, y.shape
cfg = tomllib.load(open("configs/rebuild/gxs_lr4nf4k_s100.toml", "rb"))
dp = tr.depart_tables(cfg["depart_bank"], cfg["depart_vars"], ts.numpy(), lat, doy, len(tm), var_scale=cfg["depart_var_scale"], var_zmin=cfg["depart_var_zmin"],
                      scale_anom=True, scale_zmax=cfg["depart_scale_zmax"], scale_zmin=cfg["depart_scale_zmin"], scale_smooth=cfg["depart_scale_smooth"])
j = dp["start"][dp["key"]] + (rng.random(len(idx)) * dp["cnt"][dp["key"]]).astype(int)
td = t + torch.as_tensor(dp["bank"][j].astype(np.float32)) * torch.as_tensor(rng.random(len(idx)) < .7)[:, None]
z3 = np.digitize(np.abs(lat), [30, 60])
kk = dp["key"]; hs = [0, 2, 4, 6, 8, 11, 17, 27, 33, 41]
allk = np.repeat(np.arange(72), dp["cnt"])
for vi, v in enumerate("uvT"):
    B = np.cumsum(dp["bank"][:, vi * nh:(vi + 1) * nh].astype(np.float64) * ts[vi * nh:(vi + 1) * nh].numpy(), 1); cmz = np.stack([np.bincount(allk, B[:, h], 72) / dp["cnt"] for h in hs], 1)
    print("bank", v, "km", H[hs] / 1e3, "\n  row-weighted mean", np.round(cmz[kk].mean(0), 2), "\n  rms cell mean", np.round(np.sqrt((cmz[kk] ** 2).mean(0)), 2),
          "\n  sd", np.round(np.sqrt(np.stack([np.bincount(allk, (B[:, h] - cmz[allk, i]) ** 2, 72) / dp["cnt"] for i, h in enumerate(hs)], 1)[kk].mean(0)), 2))
L0, Ld = lev(t[:, :np_]), lev(td[:, :np_])
w = np.clip(1 - (H - H[s]) / 4500, 0, 1); pick = A[torch.arange(len(A)), torch.randint(64, (len(A),))]
z3 = np.digitize(np.abs(lat), [30, 60]); show = [s, s + 2, s + 4, s + 6, s + 8, s + 10, nh - 1]
print("levels km", H[show] / 1e3, " w", np.round(w[show], 2))
for vi, v in enumerate("uvT"):
    for zn, m in [("all", z3 >= 0), ("trop", z3 == 0), ("mid", z3 == 1), ("polar", z3 == 2)]:
        m = torch.as_tensor(m); X = Ad[m][:, :, vi].reshape(-1, nh); C = (X.T @ X / len(X)).numpy(); var = np.diag(C)
        K = C[s - 1] / var[s - 1]; rho = C[s - 1] / np.sqrt(var * var[s - 1])
        out = {"rho": rho, "K": K}
        for nm, L in [("nodep", L0), ("dep", Ld)]:
            r = (L[m, vi] - mu[m, vi]).numpy()                    # data (or data + departure) minus the init's row mean
            rp = (pick[m, vi] - mu[m, vi]).numpy()
            e = r[:, s - 1:s] - rp[:, s - 1:s]
            lin, mat = rp + w * e, rp + K * e
            out[nm + " sd data/init"] = r.std(0) / np.sqrt(var)
            out[nm + " sd lin/init"] = lin.std(0) / np.sqrt(var); out[nm + " sd mat/init"] = mat.std(0) / np.sqrt(var)
            cr = lambda q: np.array([np.corrcoef(r[:, s - 1], q[:, k])[0, 1] for k in range(nh)])
            if nm == "nodep": out["corr10.5 data"], out["corr10.5 lin"], out["corr10.5 mat"] = cr(r), cr(lin), cr(mat)
        print(f"--- {v} {zn} n={int(m.sum())}")
        for k, q in out.items(): print(f"  {k:20s}", " ".join(f"{x:6.2f}" for x in np.asarray(q)[show]))
