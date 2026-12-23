"""T3: does choosing the init draw that best matches the data below the seam restore cross-seam coupling, and at what marginal drift?
Rows <= 2021, dense reports only for the wind reference. All statistics are of deviations from the init model's own mean over K draws."""
import sys; sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_cross_domain")
from common import *
import zipfile
CND = "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz"   # first 86 inputs = the init model inputs; same row order as BASE
import torch
from tempest.generator import s25_models as S
from tempest.generator.model import make_generator
torch.set_num_threads(4); torch.manual_seed(0); np.set_printoptions(precision=2, suppress=True)
SEAM = int(np.searchsorted(H, 11000)); LO, HI = slice(int(np.searchsorted(H, 5000)), SEAM), slice(int(np.searchsorted(H, 12000)), 44)
ck = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=True); mb = ck.get("members", [ck])[0]; nm = {k: torch.as_tensor(v).float() for k, v in mb["norm"].items() if k in ("cm", "cs", "tm", "ts")}; f = S.load_teacher("models/rebuild/i5e_base.pt", mb["norm"], "cpu")
yr = np.array(mm(BASE, "year")); rng = np.random.default_rng(0); r = np.sort(rng.choice(np.flatnonzero((yr >= 2005) & (yr <= 2021)), 3000, replace=False)); C, T = mm(CND, "cond"), mm(BASE, "target")
assert len(C) == len(T) and np.allclose(np.asarray(C[r[:200]][:, np.r_[:20, 21:70]]), np.asarray(mm(BASE, "cond")[r[:200]][:, np.r_[:20, 21:70]]), equal_nan=True)
with np.load(CND, allow_pickle=False) as z_: assert [str(q) for q in z_["cond_names"][:mb["n_cond"]]] == [str(q) for q in ck.get("members", [ck])[0]["cond_names"]]
nc = mb["n_cond"]; print("init n_cond", nc, "file cond", C.shape[1]); C = np.asarray(C[r])[:, :nc]
c = (torch.tensor(C, dtype=torch.float32) - nm["cm"]) / nm["cs"]; K = 64
lev = lambda z: z[..., :132].reshape(*z.shape[:-1], 3, 44).cumsum(-1)
with torch.no_grad(): X = torch.cat([lev(f(q, K).float() * nm["ts"] + nm["tm"]) for q in c.split(100)]).numpy()          # (n, K, 3, 44)
Y = np.cumsum(np.asarray(T[r], np.float32)[:, :132].reshape(-1, 3, 44), -1); mu, sd = X.mean(1), X.std(1) + 1e-3; zX, zY = (X - mu[:, None]) / sd[:, None], (Y - mu) / sd
def corr(z):                                         # mean over level pairs of corr(z_lo, z_hi)
    o = []
    for v in range(3):
        a, b = z[:, v, LO], z[:, v, HI]; a, b = a - a.mean(0), b - b.mean(0); o.append((a.T @ b / len(a) / np.outer(a.std(0), b.std(0))).mean())
    return np.array(o)
w = np.array([1.0, 1.0, 1.0])[None, None, :, None]; d2 = ((zX[..., LO] - zY[:, None][..., LO])**2 * w).mean((2, 3))
def splice(pick): z = zY.copy(); z[..., SEAM:] = zX[np.arange(len(r)), pick][..., SEAM:]; return z
print("cross-seam corr u v T: data", corr(zY), " init's own draws", corr(zX[:, 0]))
for lab, pick in [("random (now)", rng.integers(0, K, len(r)))] + [(f"nearest of {k}", d2[:, :k].argmin(1)) for k in (8, 16, 64)] + [(f"softmax temp {t}", (-d2 / t + rng.gumbel(size=d2.shape)).argmax(1)) for t in (.25, .1)]:
    z = splice(pick); h = zX[np.arange(len(r)), pick][..., HI]; g = zX[:, 0][..., HI]
    # information check: error of the chosen upper part against the real sounding (lower is better), relative to a random draw
    e = np.sqrt(((h - zY[..., HI])**2).mean((0, 2))) / np.sqrt(((g - zY[..., HI])**2).mean((0, 2)))
    q = np.abs(z[..., SEAM] - z[..., SEAM - 1]).mean(0) / np.abs(zY[..., SEAM] - zY[..., SEAM - 1]).mean(0)
    print(f"  {lab:18s} corr {corr(z)}  aloft mean drift {h.mean((0, 2))}  sd ratio {h.std((0, 2)) / g.std((0, 2))}  seam jump/data {q}  rmse aloft vs real {e}", flush=True)
print("DEV members: cross-seam corr of deviations, truth against model"); ct, y0 = bench("dev_truth"); o = {k: i for i, k in enumerate(ct)}
for n in ("gxs_lr4nf4k_s100", "lr4nf4k_msw3a_lqm70s50_sshigh_uv", "i5e_base"):
    cc, x = bench(n); y = {v: y0[v][np.array([o[k] for k in cc])] for v in "uvT"}; ok = np.all([np.isfinite(y[v]).all(1) for v in "uvT"], 0)
    M = np.stack([x[v][ok] for v in "uvT"], 2); m, s = M.mean(1), M.std(1); R = (np.stack([y[v][ok] for v in "uvT"], 1) - m) / s; P = (M - m[:, None]) / s[:, None]; st = np.array([a.split("|")[0] for a in cc[ok]]); u = np.unique(st)
    b = np.array([corr(R[np.concatenate([np.flatnonzero(st == q) for q in np.random.default_rng(i).choice(u, len(u))])]) for i in range(200)]); print(f"  {n:36s} truth {corr(R)} CI {np.quantile(b, [.025, .975], 0).round(2).tolist()}  member {np.mean([corr(P[:, j]) for j in range(0, 100, 5)], 0)}", flush=True)
