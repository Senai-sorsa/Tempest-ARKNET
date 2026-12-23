"""CPU diagnostic, rows <= 2021 only. (1) signal gradient of the main CRPS on the shared trunk per variable x band, at the init and
at the fine-tuned model; (2) same-noise member coupling between the two. Targets above 11 km for u/v/T = init draws (as the anchor does,
linear taper 11-15.5 km). Not emulated: departure noise, the other loss terms, Adam scaling, balance_groups."""
import sys, numpy as np, torch
from tempest.generator import train as tr
from tempest.generator.model import make_generator, afcrps
from tempest.profiles.to_heights import HEIGHTS   # fixed import (was tempest.generator.features)
torch.manual_seed(0); rng = np.random.default_rng(0)
NAME = sys.argv[1]; MB = int(sys.argv[2]) if len(sys.argv) > 2 else 0
d = tr._load("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz")
yr = np.asarray(d["year"]); assert yr.max() <= 2023
ok = np.flatnonzero(yr <= 2021); NB, B = 12, 768
rows = np.sort(rng.choice(ok, NB * B, replace=False)); perm = rng.permutation(NB * B)
C = np.asarray(d["cond"][rows], np.float32)[perm]; Y = np.asarray(d["target"][rows], np.float32)[perm]
print("rows", len(rows), "years", yr[rows].min(), yr[rows].max(), "finite", np.isfinite(C).all(), np.isfinite(Y).all())


def build(path, widen=None):
    mb = torch.load(path, map_location="cpu", weights_only=False)["members"][MB]
    c, ref = mb["cfg"], widen or mb
    mdl = make_generator("mlp", ref["n_cond"], mb["n_out"], c["noise_dim"], c["width"], c["depth"], linear_cols=ref["linear_cols"], **ref["model_kw"])
    st = mb["state"]
    if widen:
        st = tr.widen_state(st, mdl.state_dict(), mb["n_cond"] - len(mb["linear_cols"]))
    mdl.load_state_dict(st)
    return mdl.eval(), mb


ft, mf = build(f"models/rebuild/{NAME}.pt")
base0, mi = build("models/rebuild/i5e_base.pt")
wide, _ = build("models/rebuild/i5e_base.pt", widen=mf)
nc = mi["n_cond"]
assert list(mf["cond_names"][:nc]) == list(mi["cond_names"])
ten = lambda nrm: {k: torch.as_tensor(np.asarray(v), dtype=torch.float32) for k, v in nrm.items()}
n, ni = ten(mf["norm"]), ten(mi["norm"])
print("target norm equal:", torch.allclose(n["tm"], ni["tm"]), torch.allclose(n["ts"], ni["ts"]))
X = (torch.tensor(C) - n["cm"]) / n["cs"]
Xi = (torch.tensor(C[:, :nc]) - ni["cm"]) / ni["cs"]
H = np.asarray(HEIGHTS, float); nh = len(H); PV = list(tr.PROFILE); NP = len(PV) * nh


def phys(r):
    return torch.cat([r[..., :NP].reshape(*r.shape[:-1], len(PV), nh).cumsum(-1).flatten(-2), r[..., NP:]], -1)


T = phys(torch.tensor(Y)); pm, ps = T.mean(0), T.std(0).clamp_min(1e-6); D_ = T.shape[1]
w = torch.tensor(np.clip((H - 11000) / 4500, 0, 1), dtype=torch.float32)
wc = torch.cat([w if v != "RH" else 0 * w for v in PV] + [torch.zeros(D_ - NP)])
bands = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]
G = {f"{v} {a // 1000}-{b // 1000}": [i * nh + j for j in range(nh) if a <= H[j] < b] for i, v in enumerate(PV) for a, b in bands}
G["sfc"] = list(range(NP, D_)); names = list(G); var = [k.split()[0] for k in names]
with torch.no_grad():
    anc = torch.cat([phys(base0(Xi[i:i + 2048], 1)[:, 0] * ni["ts"] + ni["tm"]) for i in range(0, len(Xi), 2048)])
    e, c_ = torch.randn(128, 32), torch.distributions.Chi2(4.).sample((128, 8))
    print("widened init minus init, max abs:", float((wide(X[:64], 2, eps=e, chi=c_) - base0(Xi[:64], 2, eps=e, chi=c_)).abs().max()))
tgt = ((1 - wc) * T + wc * anc - pm) / ps


def gradtab(mdl):
    P = [p for k, p in mdl.named_parameters() if k.split(".")[0] in ("embed", "inp", "blocks")]
    K = len(names); S = torch.zeros(K, sum(p.numel() for p in P)); W = torch.zeros(K, K); L = np.zeros(K)
    for b in range(NB):
        s = (phys(mdl(X[b * B:(b + 1) * B], 4) * n["ts"] + n["tm"]) - pm) / ps; y = tgt[b * B:(b + 1) * B]
        g = []
        for i, k in enumerate(names):
            l = afcrps(s[..., G[k]], y[:, G[k]], 1.0) * len(G[k]) / D_; L[i] += l.item() / NB
            g.append(torch.cat([q.flatten() for q in torch.autograd.grad(l, P, retain_graph=True)]))
        g = torch.stack(g); S += g; W += g @ g.T
    return L, ((S @ S.T - W) / (NB * (NB - 1))).double().numpy()   # cross-batch inner products: unbiased for the signal


for tag, mdl in (("init", wide), (NAME, ft)):
    L, M = gradtab(mdl); tot = M.sum(); sd = np.sqrt(np.clip(np.diag(M), 1e-20, None))
    print(f"\n== {tag}: |signal grad|^2 {tot:.3e}\n group      ncol loss_share |g|/|gtot| g.gtot/|gtot|^2")
    for i, k in enumerate(names):
        print(f" {k:10s} {len(G[k]):3d}   {L[i] / L.sum():.3f}     {sd[i] / np.sqrt(abs(tot)):.2f}      {M[i].sum() / tot:+.3f}")
    vs = [*PV, "sfc"]; ix = {v: [i for i, x in enumerate(var) if x == v] for v in vs}
    A = np.array([[M[np.ix_(ix[a], ix[b])].sum() for b in vs] for a in vs]); q = np.sqrt(np.clip(np.diag(A), 1e-20, None))
    print("variable cosine", vs); print(np.round(A / q / q[:, None], 2)); print("|g_var|/|gtot|", np.round(q / np.sqrt(abs(tot)), 2))
    qr = np.sqrt(max(M[np.ix_(ix["RH"], ix["RH"])].sum(), 1e-20))
    print("cosine of RH gradient with:", {names[i]: round(float(M[i, ix["RH"]].sum() / sd[i] / qr), 2) for i in range(len(names)) if var[i] in "uvT"})
del T, tgt, anc
K, R = 16, 1024
chi = lambda: torch.distributions.Chi2(4.).sample((R * K, 8))
with torch.no_grad():
    f = lambda m, ee, cc: phys(m(X[:R], K, eps=ee, chi=cc) * n["ts"] + n["tm"])
    e, c_ = torch.randn(R * K, 32), chi()
    a, b, b2 = f(wide, e, c_), f(ft, e, c_), f(ft, torch.randn(R * K, 32), chi())
dv = lambda x: x - x.mean(1, keepdim=True)
sdv = lambda x: (dv(x).pow(2).mean((0, 1)) * K / (K - 1)).sqrt()
da, db = dv(a), dv(b)
rho = (da * db).mean((0, 1)) / (da.pow(2).mean((0, 1)) * db.pow(2).mean((0, 1))).sqrt()
print("\nsame-noise member correlation | ensemble-mean shift / init spread | spread ratio ft/init | 50/50 blend spread / mean spread: same noise, unrelated")
for k in names:
    i = G[k]; m = (sdv(a) + sdv(b)) / 2
    print(f" {k:10s} r {rho[i].mean():.2f}  shift {((a.mean(1) - b.mean(1)).pow(2).mean(0).sqrt() / sdv(a))[i].mean():.2f}  "
          f"ratio {(sdv(b) / sdv(a))[i].mean():.2f}  blend {(sdv((a + b) / 2) / m)[i].mean():.2f}, {(sdv((a + b2) / 2) / m)[i].mean():.2f}")
