"""Split the variance of the conditional mean into a base-member part and a fine-tune-seed part (table rows <= 2021 only, CPU).
Member k of every seed starts from base member k. Two independent noise halves A, B make each squared difference unbiased by sampling noise."""
import numpy as np, torch
from tempest.generator.train import load_npz, HEIGHTS
from tempest.generator.sample import Sampler
torch.set_num_threads(4); torch.manual_seed(1)
S, N, M = (100, 200, 300, 400, 500), 1500, 96
d = load_npz("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz")
yr = np.asarray(d["year"]); assert yr.max() <= 2021
ix = np.sort(np.random.default_rng(0).choice(len(yr), N, replace=False))
c = torch.as_tensor(np.asarray(d["cond"][ix], np.float32)); H = np.asarray(HEIGHTS); nh = len(H)
phys = lambda x: np.stack([np.cumsum(x[..., v*nh:(v+1)*nh], -1) for v in range(3)], -2)     # u, v, T levels from the height steps
y = phys(np.asarray(d["target"][ix], np.float64))
@torch.inference_mode()
def mean(model, n, x):
    h = []
    for _ in range(2):
        a = torch.cat([model((q - n["cm"]) / n["cs"], M).float().mean(1) for q in x.split(250)])
        h.append(phys((a * n["ts"] + n["tm"]).double().numpy()))
    return h
P = np.stack([[mean(mo, n, c) for mo, n in Sampler(f"models/rebuild/gxs_lr4nf_s{s}.pt", "cpu").members] for s in S])   # seed, member, half, row, var, level
print("P", P.shape)
bands = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18000)}
def comp(P, r):          # 2-way random effects on the means: base member k (shared), seed-by-member rest
    A, B = P[:, :, 0][:, :, r], P[:, :, 1][:, :, r]; ns, nk = A.shape[:2]
    Ea, Eb = A - A.mean(0), B - B.mean(0); vft = (Ea * Eb).sum(0).mean(0) / (ns - 1)
    a, b = A.mean(0), B.mean(0); vb = ((a - a.mean(0)) * (b - b.mean(0))).sum(0) / (nk - 1) - vft / ns
    return vb.mean(0), vft.mean(0)                                                       # var, level
vb, vf = comp(P, slice(None)); boot = [comp(P, np.random.default_rng(i).integers(0, N, N)) for i in range(20)]
mse = (((P[0].mean((0, 1)) - y) ** 2)).mean(0); print("Row residual uses fine-tune rows (in-sample), so MSE is slightly low")
print("var band | base var  ft var  base share | mse of one file | excess % of mse: 1 file, base part, ft part | removed by 3 ft seeds, by 3 bases+seeds")
for v, nme in enumerate("uvT"):
    for b, (lo, hi) in bands.items():
        j = (H >= lo) & (H < hi if hi < 18000 else H <= hi); B, F, E = vb[v, j].mean(), vf[v, j].mean(), mse[v, j].mean()
        sh = [x[v, j].mean() / (x[v, j].mean() + z[v, j].mean()) for x, z in boot]
        print(f"{nme} {b:6s}| {B:7.4f} {F:7.4f} {B/(B+F):5.2f} [{min(sh):.2f},{max(sh):.2f}] | {E:8.3f} | {100*(B+F)/4/E:5.2f} {100*B/4/E:5.2f} {100*F/4/E:5.2f} | {100*F/4*2/3/E:5.2f} {100*(B+F)/4*2/3/E:5.2f}")
