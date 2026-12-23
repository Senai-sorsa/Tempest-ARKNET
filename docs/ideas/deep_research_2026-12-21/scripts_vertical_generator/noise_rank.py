"""Vertical-generator diagnostic (CPU, prints only): how many noise directions the trained net uses, and how the
step -> level map is conditioned. Conditions = rows of a <= 2021 fine-tune table, read by offset (few MB of RAM).
Usage: PYTHONPATH=. python noise_rank.py <checkpoint name>"""
import sys, zipfile
import numpy as np, torch
sys.path[:0] = ["."]
from tempest.generator.model import make_generator
from tempest.profiles.to_heights import HEIGHTS, PROFILE

torch.manual_seed(0); rng = np.random.default_rng(0)
ck = torch.load(f"models/rebuild/{sys.argv[1]}.pt", map_location="cpu", weights_only=True)
k = ck.get("members", [ck])[0]; cfg = k["cfg"]
net = make_generator(cfg.get("arch", "mlp"), k["n_cond"], k["n_out"], cfg["noise_dim"], cfg["width"], cfg["depth"], linear_cols=k.get("linear_cols"), **k.get("model_kw", {}))
net.load_state_dict(k["state"]); net.eval()
norm = {a: b.float() for a, b in k["norm"].items()}
nh, nv, H = len(HEIGHTS), len(PROFILE), np.asarray(HEIGHTS, float)
N = nh * nv
print(sys.argv[1], "n_cond", k["n_cond"], "n_out", k["n_out"], "profile columns", N, "noise", cfg["noise_dim"], "head", tuple(net.head[1].weight.shape))
path = "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz"
with zipfile.ZipFile(path) as z, z.open("cond.npy") as f:
    np.lib.format.read_magic(f); (nr, nc), _, dt = np.lib.format.read_array_header_1_0(f); o = f.tell()
    rows = np.sort(rng.integers(0, nr, 24)); c = []
    for i in rows:
        f.seek(o + int(i) * nc * dt.itemsize); c.append(np.frombuffer(f.read(nc * dt.itemsize), dt))
c = torch.tensor(np.nan_to_num(np.stack(c)), dtype=torch.float32)
print("cond table", nr, nc)
c = (c[:, :k["n_cond"]] - norm["cm"]) / norm["cs"]
ts = norm["ts"][:N]
with torch.no_grad():
    s = net(c, 3000)[..., :N]                                                       # (24, 3000, N) normalised steps
    lev = (s * ts).view(24, 3000, nv, nh).cumsum(-1)[:, :, :3].flatten(2)           # u, v, T levels, raw units
    a = lev - lev.mean(1, keepdim=True); a = a / a.std(1, keepdim=True)
    ev = torch.linalg.svdvals(a) ** 2; cw = (ev / ev.sum(1, keepdim=True)).cumsum(1)
    print("global cloud, u v T levels: PCs for 90/95/99/99.9 %:", [int(((cw < q).sum(1) + 1).median()) for q in (.9, .95, .99, .999)])
    sd = (lev - lev.mean(1, keepdim=True)).std(1)
    # local tangent: central differences in each noise direction, chi fixed at its mean (t dims act as Gaussian)
    dims = cfg["noise_dim"]; h = .05; R = []; shares = []
    chi = torch.full((24, 1, int((net.noise_t or {}).get("dims", 0))), float((net.noise_t or {}).get("nu", 1)))
    kw = {"chi": chi.expand(-1, 2 * dims, -1)} if net.noise_t else {}
    for _ in range(4):
        e0 = torch.randn(24, 1, dims); E = torch.cat([e0 + h * torch.eye(dims), e0 - h * torch.eye(dims)], 1)
        y = (net(c, 2 * dims, eps=E, **kw)[..., :N] * ts).view(24, 2 * dims, nv, nh).cumsum(-1)[:, :, :3].flatten(2) / sd[:, None]
        J = (y[:, :dims] - y[:, dims:]) / (2 * h); sv = torch.linalg.svdvals(J) ** 2; cs = (sv / sv.sum(1, keepdim=True)).cumsum(1)
        R.append([int(((cs < q).sum(1) + 1).median()) for q in (.9, .99, .999)]); shares.append((J ** 2).sum((0, 2)))
    sh = torch.stack(shares).mean(0); sh = sh / sh.sum()
    print("local tangent (max", dims, "): directions for 90/99/99.9 %:", R)
    print("share of tangent variance: first 8 (t) dims %.2f, largest single dim %.3f, smallest %.4f" % (sh[:8].sum(), sh.max(), sh.min()))
# conditioning of normalised steps -> standardised levels, per variable
print("ps from the 24-row cloud (conditional + between rows)")
ps = lev.flatten(0, 1).std(0).numpy()
C = np.tril(np.ones((nh, nh)))
for i, v in enumerate(PROFILE[:3]):
    t = ts[i * nh:(i + 1) * nh].numpy(); p = ps[i * nh:(i + 1) * nh]
    m = np.diag(1 / p) @ C @ np.diag(t); g = np.sqrt((m ** 2).sum(1))
    print(v, "cond number", round(float(np.linalg.cond(m)), 1), "| sd of standardised level if steps were independent at 10 m, 1, 5, 12, 18 km:", [round(float(g[int(np.argmin(abs(H - q)))]), 2) for q in (10, 1000, 5000, 12000, 18000)])
