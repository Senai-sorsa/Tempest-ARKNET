"""Read-only CPU: which loss term, if any, wants narrower T / u aloft? Scale ft (and base) anomalies above 14 km by f, score each term against spliced targets."""
import os, sys
sys.path.insert(0, os.getcwd())
import numpy as np, torch
from tempest.generator import train as T, s25_models, s25_losses as L
from tempest.generator.model import afcrps, energy_score
from tempest.profiles.to_heights import HEIGHTS, PROFILE
torch.manual_seed(1); rng = np.random.default_rng(1)
FT = "models/rebuild/gxs_lr4nf4k_s100.pt"; BASE = "models/rebuild/i5e_base.pt"
ck = torch.load(FT, map_location="cpu", weights_only=True); mb = ck.get("members", [ck])[0]; cfg = mb["cfg"]; norm = {k: v.float() for k, v in mb["norm"].items()}
bm = torch.load(BASE, map_location="cpu", weights_only=True)["members"]; na = bm[0]["n_cond"]
D = T._load(sys.argv[1]); yr = np.asarray(D["year"]); N, M = 4000, 16
ix = np.sort(rng.choice(np.flatnonzero(yr <= 2021), N, replace=False)); c = (torch.from_numpy(np.asarray(D["cond"][ix], np.float32)) - norm["cm"]) / norm["cs"]; t = (torch.from_numpy(np.asarray(D["target"][ix], np.float32)) - norm["tm"]) / norm["ts"]
tea = s25_models.load_teacher(BASE, {k: (v[:na] if k in ("cm", "cs") else v) for k, v in norm.items()}, "cpu"); stu = s25_models.load_teacher(FT, norm, "cpu")
nh, nv = len(HEIGHTS), len(PROFILE); H = np.asarray(HEIGHTS, float); np_ = nh * nv; tm, ts = norm["tm"][:np_], norm["ts"][:np_]
def lev(y): return (y[..., :np_] * ts + tm).reshape(*y.shape[:-1], nv, nh).cumsum(-1)
def dif(p): return ((torch.cat([p[..., :1], p[..., 1:] - p[..., :-1]], -1)).flatten(-2) - tm) / ts
with torch.inference_mode():
    A = torch.cat([torch.stack([m(c[j:j+500, :na], M) for m in tea.models], 1) for j in range(0, N, 500)]).float()   # (N, 4 members, M, D)
    S = torch.cat([torch.stack([m(c[j:j+500], M) for m in stu.models], 1) for j in range(0, N, 500)]).float()
s0 = int(np.searchsorted(H, cfg["ft_anchor_zmin"])); hz = torch.as_tensor(H); w = (1 - (hz - hz[s0]) / cfg["ft_anchor_taper"]).clamp(0, 1).float()
k = torch.randint(0, A.shape[1], (N,)); q = torch.randint(0, M, (N,)); sp = T.anchor_splice(t, A[torch.arange(N), k, q], s0, tm.new_tensor(norm["tm"]), norm["ts"], nv, nh, None, w)
LA, LS, Y = lev(A), lev(S), lev(sp); sdl = Y.std(0).clamp_min(1e-6)
print("single-member spread aloft (within member) | ensemble-of-4 total | target residual rms (fair) | Gini mean diff x .886")
for v in "uvT":
    i = PROFILE.index(v)
    for z in (9000, 12000, 14000, 16000, 17000, 18000):
        j = int(np.argmin(abs(H - z))); o = []
        for X in (LA[..., i, j], LS[..., i, j]):
            wi = X.var(2).mean().sqrt(); f = X.flatten(1); tot = f.var(1).mean().sqrt(); r = ((Y[:, i, j] - f.mean(1)) ** 2).mean() - f.var(1).mean() / f.shape[1]
            g = (X[:, :, :8] - X[:, :, 8:]).abs().mean() * .886; o.append(f"within {wi:.2f} total {tot:.2f} resid {r.sqrt():.2f} gini {g:.2f} mb-sd {X.mean(2).var(1).mean().sqrt():.2f}")
        print(f"{v} {H[j]:5.0f} base: {o[0]} | ft: {o[1]}")
up = torch.as_tensor(H >= 14000)
der = torch.as_tensor((H >= 5000) & (H <= 18000))
def terms(P, vi):       # P (N, m, nv, nh) levels
    s, y = (P / sdl).flatten(-2), (Y / sdl).flatten(-2); a, b = dif(P), dif(Y); iT = PROFILE.index("T"); Q = torch.as_tensor(np.cos(np.pi * (np.arange(nh) + .5) * np.arange(nh)[:, None] / nh) * np.sqrt(2 / nh), dtype=torch.float32)
    f = lambda x: (x.reshape(*x.shape[:-1], nv, nh) @ Q.T); sc = f(y).std(0).clamp_min(1e-6)
    tn = lambda x: x[..., iT, :][..., der].amin(-1, keepdim=True)
    sh = [vi * nh + n for n in range(nh)]
    return dict(crps=afcrps(s, y, 1.), es=.1 * energy_score(s, y) / np.sqrt(np_), step=.5 * afcrps(a, b, 1.), spec=.1 * afcrps((f(s) / sc).flatten(-2), (f(y) / sc).flatten(-2), 1.), der=.15 * afcrps(tn(P), tn(Y), 1.) / tn(Y).std(), ssr=.1 * L.ssr_loss(s, y), )
print("\nloss change x1e4 vs f = 1 when anomalies above 14 km are scaled by f (members of one model, m = 4, 4 draws of 4)")
for nm, X in (("base", LA), ("ft", LS)):
    for v in "uT":
        i = PROFILE.index(v); R = {}
        for f in (.9, 1., 1.05, 1.1, 1.2):
            tot = {}
            for mi in range(X.shape[1]):
                for g in range(4):
                    P = X[:, mi, 4*g:4*g+4].clone(); mu = X[:, mi, :, i].mean(1, keepdim=True)
                    P[:, :, i] = torch.where(up, mu + f * (P[:, :, i] - mu), P[:, :, i])
                    for a, b in terms(P, i).items(): tot[a] = tot.get(a, 0) + float(b) / (4 * X.shape[1])
            R[f] = tot
        for f in R: print(nm, v, f, " ".join(f"{a} {1e4*(R[f][a]-R[1.][a]):+.2f}" for a in R[f]), f"sum {1e4*(sum(R[f].values())-sum(R[1.].values())):+.2f}", f"level {sum(R[1.].values()):.3f}")
