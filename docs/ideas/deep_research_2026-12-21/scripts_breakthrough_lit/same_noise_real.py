"""Real networks, CPU, training rows <= 2021 only, nothing fitted. Does the fine-tuned net still use the noise like its frozen base, and what
does an anchor target built with the SAME noise look like against one built with an independent draw?
PASS RULE (set before the run): the same-noise anchor is worth a GPU test if (a) same-noise member correlation of T at 11-14 km >= .7 (kill line
from theory_tradeoffs 3.2 for the post-hoc splice; the training version only needs it at step 0, where it is 1), and (b) the T dipole
(corr of within-ensemble 5-10 km and 12.5-17 km layer means) of the splice [base low + same-noise base high] equals the base's and is at least
.05 more negative than with the independent draw. Reported, not judged: fine-tuned dipole, column-mean variance."""
import sys, numpy as np, torch
from tempest.generator import train as tr
from tempest.generator.model import make_generator
from tempest.profiles.to_heights import HEIGHTS
torch.manual_seed(0); rng = np.random.default_rng(0)
d = tr._load("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz")
yr = np.asarray(d["year"]); rows = np.sort(rng.choice(np.flatnonzero(yr <= 2021), 1536, replace=False))
C, Y = (np.asarray(d[k][rows], np.float32) for k in ("cond", "target"))
def build(path):
    mb = torch.load(path, map_location="cpu", weights_only=False)["members"][0]; c = mb["cfg"]
    m = make_generator("mlp", mb["n_cond"], mb["n_out"], c["noise_dim"], c["width"], c["depth"], linear_cols=mb["linear_cols"], **mb["model_kw"])
    m.load_state_dict(mb["state"]); n = {k: torch.as_tensor(np.asarray(v), dtype=torch.float32) for k, v in mb["norm"].items()}
    return m.eval(), n, mb["n_cond"], list(mb["cond_names"])
ft, nf, kf, cf = build("models/rebuild/gxs_lr4nf4k_s100.pt"); b0, nb, kb, cb = build("models/rebuild/i5e_base.pt"); assert cf[:kb] == cb
H = np.asarray(HEIGHTS, float); nh = len(H); PV = list(tr.PROFILE); NP = len(PV) * nh; K = 16; R = len(rows)
phys = lambda r: r[..., :NP].reshape(*r.shape[:-1], len(PV), nh).cumsum(-1)
def run(m, n, k, e, c):
    X = (torch.tensor(C[:, :k]) - n["cm"]) / n["cs"]; out = []
    for i in range(0, R, 256):
        q = slice(i * K, (i + 256) * K); out.append(phys(m(X[i:i + 256], K, eps=e[q], chi=c[q]) * n["ts"] + n["tm"]))
    return torch.cat(out).numpy()
nz = lambda: (torch.randn(R * K, 32), torch.distributions.Chi2(4.).sample((R * K, 8)))
n1, n2 = nz(), nz()
with torch.no_grad(): F1, B1, B2 = run(ft, nf, kf, *n1), run(b0, nb, kb, *n1), run(b0, nb, kb, *n2)
dv = lambda x: x - x.mean(1, keepdims=True)
f, a = dv(F1), dv(B1); r = (f * a).sum((0, 1)) / np.sqrt((f ** 2).sum((0, 1)) * (a ** 2).sum((0, 1)))
bands = [(0, 1), (1, 5), (5, 11), (11, 14), (14, 18.1)]
print("rows", R, "years", yr[rows].min(), yr[rows].max(), "| same-noise member corr ft vs base, bands km", bands)
for i, v in enumerate(PV): print(f" {v:3s}", " ".join(f"{r[i][(H >= 1e3 * x) & (H < 1e3 * y)].mean():.2f}" for x, y in bands), "| spread ratio ft/base", " ".join(f"{np.sqrt((f**2).mean((0,1))/(a**2).mean((0,1)))[i][(H >= 1e3 * x) & (H < 1e3 * y)].mean():.2f}" for x, y in bands))
w = np.clip((H - 11000) / 4500, 0, 1); lo, hi = (H >= 5000) & (H <= 10000), (H >= 12500) & (H <= 17000)
mix = lambda L, U: (1 - w) * L + w * U
def rep(tag, x):
    out = []
    for v in ("T", "u", "v"):
        z = dv(x[:, :, PV.index(v)]); p, q = z[..., lo].mean(-1), z[..., hi].mean(-1)
        row = (p * q).sum(1) / np.sqrt((p ** 2).sum(1) * (q ** 2).sum(1)); g = rng.integers(0, R, (200, R)); P, A, Q = (p * q).sum(1), (p ** 2).sum(1), (q ** 2).sum(1)
        bs = P[g].sum(1) / np.sqrt(A[g].sum(1) * Q[g].sum(1)); out.append(f"{v} dipole {P.sum() / np.sqrt(A.sum() * Q.sum()):+.3f} (se {bs.std():.3f}) colvar {(z.mean(-1) ** 2).sum() / (R * (K - 1)):6.2f}")
    print(f" {tag:34s}", " | ".join(out))
rep("base", B1); rep("fine-tuned", F1); rep("base low + independent base high", mix(B1, B2)); rep("base low + same-noise base high", mix(B1, B1))
rep("ft low + independent base high", mix(F1, B2)); rep("ft low + same-noise base high", mix(F1, B1))
