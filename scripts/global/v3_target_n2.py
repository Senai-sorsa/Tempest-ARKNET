# V3 s1.44 (2026-12-17): unstable-layer (theta-decreasing) share of training T targets by band: ERA5, + random-day departure (x1, anomaly x1.4), and after stab_adjust. 200k rows <= 2021. Diagnosis only.
import sys, numpy as np
sys.path[:0] = ["scripts/global", "."]
from v3_bl_score import p_hydro
from tempest.generator.train import HEIGHTS, depart_key
z = np.asarray(HEIGHTS, float)
e = np.load("data/train/rebuild_g4v3_1M_vfad.npz", mmap_mode="r")
tn = list(e["target_names"]); i0 = tn.index("T_sfc10"); yr = np.asarray(e["year"])
cn = list(e["cond_names"]); rng = np.random.default_rng(0)
rows = np.sort(rng.choice(np.flatnonzero(yr <= 2021), 200000, replace=False))
tgt = np.asarray(e["target"][rows], float); cond = np.asarray(e["cond"][rows], float)
T0 = np.cumsum(tgt[:, i0:i0 + 44], 1)
lat = cond[:, cn.index("lat")]; doy = np.mod(np.arctan2(cond[:, cn.index("doy_sin")], cond[:, cn.index("doy_cos")]) / (2 * np.pi) * 365.25, 365.25)
b = np.load("data/train/depart_bank.npz"); dT = b["depart"][:, 2].astype(float)   # PROFILE u, v, T, RH
bk = depart_key(b["lat"], (b["month"] - 1) * 30.44 + 15); rk = depart_key(lat, doy)
cnt = np.bincount(bk, minlength=72); cm = np.stack([np.bincount(bk, dT[:, j], 72) for j in range(44)], 1) / np.maximum(cnt, 1)[:, None]
o = np.argsort(bk, kind="stable"); st = np.concatenate([[0], np.cumsum(cnt)[:-1]])
j = o[st[rk] + (rng.random(len(rk)) * cnt[rk]).astype(int)]
w = np.clip((16000 + 2000 - z) / 2000, 0, 1); f = 1 + 0.4 * w
zm = 0.5 * (z[1:] + z[:-1]); bands = [(0, 1500), (1500, 5000), (5000, 12000), (12000, 16000), (1500, 16000)]
def share(T):
    th = T * (1e5 / p_hydro(z, T)) ** 0.2857; d = np.diff(th, axis=1)
    return "  ".join(f"{lo/1e3:g}-{hi/1e3:g}km {(d[:, (zm >= lo) & (zm < hi)] <= 0).mean():.4f}" for lo, hi in bands)
print("ERA5 target           ", share(T0))
print("+ departure x1        ", share(T0 + dT[j]))
print("+ departure anom x1.4 ", share(T0 + cm[bk[j]] + f * (dT[j] - cm[bk[j]])))
print("bank dT step std (K) per band:", [round(float(np.diff(dT, axis=1)[:, (zm >= lo) & (zm < hi)].std()), 3) for lo, hi in bands])
print("ERA5 T step std (K)  per band:", [round(float(np.diff(T0, axis=1)[:, (zm >= lo) & (zm < hi)].std()), 3) for lo, hi in bands])
import torch
from tempest.generator.train import stab_adjust
Ta = T0 + cm[bk[j]] + f * (dT[j] - cm[bk[j]])
x = torch.as_tensor(np.concatenate([Ta[:, :1], np.diff(Ta, axis=1)], 1))
z0 = torch.zeros(44, dtype=torch.float64); o1 = torch.ones(44, dtype=torch.float64)
for n2 in (1e-5, 2e-5):
    y = stab_adjust(x, z0, o1, 0, 44, n2, 1500.0).numpy().cumsum(1)
    print(f"stab_adjust n2 {n2:g} 5 sweeps     ", share(y), " mean |dT| K", round(float(np.abs(y - Ta).mean()), 3))
