"""Read-only CPU check: spread by height of base draws, spliced targets and the fine-tuned model on <= 2021 fine-tune rows."""
import os, sys
sys.path.insert(0, os.getcwd())
import numpy as np, torch
from tempest.generator import train as T, s25_models
from tempest.profiles.to_heights import HEIGHTS, PROFILE
torch.manual_seed(0); rng = np.random.default_rng(0)
FT = "models/rebuild/gxs_lr4nf4k_s100.pt"; BASE = "models/rebuild/i5e_base.pt"
ck = torch.load(FT, map_location="cpu", weights_only=True); mb = ck.get("members", [ck])[0]; cfg = mb["cfg"]; norm = {k: v.float() for k, v in mb["norm"].items()}
print({k: v for k, v in cfg.items() if ("depart" in k or "anchor" in k or k in ("init", "keep_last", "ema_decay")) and v})
b = torch.load(BASE, map_location="cpu", weights_only=True); bm = b.get("members", [b]); print("base members", len(bm), "base depart", {k: v for k, v in bm[0]["cfg"].items() if "depart" in k and v})
D = T._load(sys.argv[1]); print({k: v.shape for k, v in D.items() if hasattr(v, "shape") and v.ndim})
yr = np.asarray(D["year"]); N, M = 1500, 48
ix = np.sort(rng.choice(np.flatnonzero(yr <= 2021), N, replace=False)); cond = np.asarray(D["cond"][ix], np.float32); tgt = np.asarray(D["target"][ix], np.float32)
off = mb.get("sp_offset"); print("sp_offset", off)
c = (torch.from_numpy(cond) - norm["cm"]) / norm["cs"]; t = (torch.from_numpy(tgt) - norm["tm"]) / norm["ts"]
na = bm[0]["n_cond"]; tea = s25_models.load_teacher(BASE, {k: (v[:na] if k in ("cm", "cs") else v) for k, v in norm.items()}, "cpu"); stu = s25_models.load_teacher(FT, norm, "cpu")
nh = len(HEIGHTS); H = np.asarray(HEIGHTS, float); tm, ts = norm["tm"], norm["ts"]
lev = lambda y, i: (y[..., i*nh:(i+1)*nh] * ts[i*nh:(i+1)*nh] + tm[i*nh:(i+1)*nh]).cumsum(-1).double().numpy()
with torch.inference_mode():
    A = torch.cat([tea(c[j:j+250, :na], M) for j in range(0, N, 250)]); S = torch.cat([stu(c[j:j+250], M) for j in range(0, N, 250)])
s0 = int(np.searchsorted(H, cfg["ft_anchor_zmin"])); hz = torch.as_tensor(H); w = (1 - (hz - hz[s0]) / cfg["ft_anchor_taper"]).clamp(0, 1).float()
sp = torch.stack([T.anchor_splice(t, A[:, m], s0, tm, ts, len(PROFILE), nh, None, w) for m in range(16)], 1)
rms = lambda x, ax=None: np.sqrt((x ** 2).mean(ax))
for v in "uvT":
    i = PROFILE.index(v); a, s, q, d = lev(A, i), lev(S, i), lev(sp, i), lev(t, i)
    mu, ms = a.mean(1), s.mean(1); aa, ld = a - mu[:, None], d - mu
    be = (aa * aa[..., s0-1:s0]).sum((0, 1)) / (aa[..., s0-1:s0] ** 2).sum()     # pooled regression on the level under the seam
    print(f"\n{v}: z | w beta | sd base draw | rms(data-mu_base) | rms(splice-mu_base) [formula] | rms(beta splice-mu_base) | sd ft | rms(mu_ft-mu_base) | rms(splice-mu_ft) | corr with seam: base splice beta-splice ft")
    g = q - mu[:, None]; g2 = (a[:, :16] + be * (d[:, None, s0-1:s0] - a[:, :16, s0-1:s0])) - mu[:, None]; gd = np.broadcast_to(ld[:, None, s0-1], g.shape[:2])
    cor = lambda x, y: (x * y).mean() / rms(x) / rms(y); ss = s - ms[:, None]
    for z in (9000, 10500, 11000, 12000, 13000, 14000, 15000, 16000, 17000, 18000):
        k = int(np.argmin(abs(H - z))); W = float(w[k]) if k >= s0 else 0
        f = np.sqrt(max((aa[..., k]**2).mean() + W*W*((aa[..., s0-1]**2).mean() + (ld[:, s0-1]**2).mean()) - 2*W*(aa[..., k]*aa[..., s0-1]).mean(), 0))
        print(f"{H[k]:6.0f} | {W:.2f} {be[k]:+.2f} | {rms(aa[...,k])*np.sqrt(M/(M-1)):.2f} | {rms(ld[:,k]):.2f} | {rms(g[...,k]):.2f} [{f:.2f}] | {rms(g2[...,k]):.2f} | {rms(ss[...,k])*np.sqrt(M/(M-1)):.2f} | {rms(ms[:,k]-mu[:,k]):.2f} | {rms(q[...,k]-ms[:,None,k]):.2f} | {cor(aa[...,k],aa[...,s0-1]):+.2f} {cor(g[...,k],gd):+.2f} {cor(g2[...,k],gd):+.2f} {cor(ss[...,k],ss[...,s0-1]):+.2f}")
