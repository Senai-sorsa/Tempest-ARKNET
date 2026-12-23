"""D4: sampling-time noise swaps in the tail head, scored on balloon rows 2019-21 (inside the training span: a diagnostic, not a gate).
Same draws for every variant except the part that is swapped. All 4 nets, CPU."""
import re, struct, sys, zipfile
import numpy as np, torch
from scipy.fft import dct, idct
from tempest.generator.sample import Sampler
src = open(__file__.replace("d4_swap", "d3_paths"), encoding="utf-8").read()
exec(re.search(r"def mm\(.*?(?=\nC = )", src, re.S).group(0))
ck = sys.argv[1]; NC, M = int(sys.argv[2]) if len(sys.argv) > 2 else 1000, 100
rng = np.random.default_rng(1); torch.manual_seed(1)
base_f = "data/train/rebuild_balloon_ft_uvrhT1kdb.npz"
C = mm("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz", "cond"); Y = mm(base_f, "target"); yr = np.asarray(mm(base_f, "year"))
cand = np.sort(rng.choice(np.flatnonzero((yr >= 2019) & (yr <= 2021)), 6 * NC, replace=False))
t = np.asarray(Y[cand], np.float32); good = np.flatnonzero(np.isfinite(t[:, :132]).all(1)); print("rows with full u,v,T:", len(good), "of", len(t))
good = np.sort(rng.permutation(good)[:NC]); ix, t = cand[good], t[good]; NC = len(ix)
lev = lambda a: np.cumsum(a[..., :132].reshape(*a.shape[:-1], 3, 44), -1)
tr = lev(t); c = torch.tensor(np.asarray(C[ix], np.float32))
S = Sampler(ck, device="cpu"); per = M // 4
V = ["trained", "gauss_all", "gauss_head", "varsplit_hi", "bandsplit_hi", "both_hi", "both_hi_gauss"]
out = {k: [] for k in V}


def swap(P, e, e2, cut=8):
    """P (n, per, 4, 3, 44) level-space tail profiles; e (n, per, 4) shared noise; e2 (n, per, 3 var, 2 bands, 4) noise for modes >= cut."""
    f = dct(P, norm="ortho", axis=-1); g = np.einsum("nmk,nmkvz->nmvz", e, f)
    g[..., cut:16] = np.einsum("nmvk,nmkvz->nmvz", e2[:, :, :, 0], f[..., cut:16]); g[..., 16:] = np.einsum("nmvk,nmkvz->nmvz", e2[:, :, :, 1], f[..., 16:])
    return idct(g, norm="ortho", axis=-1)


def tdraw(*s):
    return np.clip(rng.standard_normal(s) / np.sqrt(rng.chisquare(4, s) / 4) * np.sqrt(.5), -8, 8).astype(np.float32)


with torch.inference_mode():
    for model, n in S.members:
        hold = {}; model.head[0].register_forward_hook(lambda mod, i, o: hold.__setitem__("hn", o))
        x = (c - n["cm"]) / n["cs"]; eps = torch.randn(NC * per, 32); chi = torch.distributions.Chi2(4.).sample((NC * per, 8))
        ts, tm = n["ts"], n["tm"]
        e = (eps[:, :4] / torch.sqrt(chi[:, :4] / 4) * .5**.5).clamp(-8, 8).reshape(NC, per, 4).numpy(); eg = eps[:, :4].reshape(NC, per, 4).numpy()

        def go(chi):
            y = model(x, per, eps=eps, chi=chi) * ts + tm
            P = (model.tail(hold["hn"]).view(NC, per, 4, 179) * ts)[..., :132].reshape(NC, per, 4, 3, 44).cumsum(-1).numpy()
            return lev(y.numpy()), P
        Lv, P = go(chi); Lg, _ = go(torch.full_like(chi, 2.))
        body = Lv - np.einsum("nmk,nmkvz->nmvz", e, P)
        assert np.allclose(body + swap(P, e, np.broadcast_to(e[:, :, None, None], (NC, per, 3, 2, 4))), Lv, atol=2e-2)
        out["trained"].append(Lv); out["gauss_all"].append(Lg); out["gauss_head"].append(body + np.einsum("nmk,nmkvz->nmvz", eg, P))
        a = np.repeat(tdraw(NC, per, 3, 1, 4), 2, 3); out["varsplit_hi"].append(body + swap(P, e, a))
        b = np.repeat(tdraw(NC, per, 1, 2, 4), 3, 2); out["bandsplit_hi"].append(body + swap(P, e, b))
        out["both_hi"].append(body + swap(P, e, tdraw(NC, per, 3, 2, 4)))
        out["both_hi_gauss"].append(body + swap(P, eg, rng.standard_normal((NC, per, 3, 2, 4)).astype(np.float32)))
H = np.array([10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000] + list(range(2500, 18001, 500)))
bands = {"0-1": H <= 1000, "1-5": (H > 1000) & (H <= 5000), "5-12": (H > 5000) & (H <= 12000), "12-18": H > 12000}


def crps(X, y):                              # fair CRPS, X (n, M, ...)
    s = np.sort(X, 1); w = (2 * np.arange(1, M + 1) - M - 1).reshape(1, M, *([1] * (X.ndim - 2)))
    return np.abs(X - y[:, None]).mean(1) - (w * s).sum(1) / (M * (M - 1))


def scores(X):
    r = {}; dz = np.diff(H)
    sh = lambda a: np.hypot(np.diff(a[..., 0, :]), np.diff(a[..., 1, :])) / dz * 1000
    sX, sy = sh(X), sh(tr); q = np.quantile(sy, .95, 0)
    for i, v in enumerate("uvT"):
        cr = crps(X[:, :, i], tr[:, i]); st = crps(np.diff(X[:, :, i]), np.diff(tr[:, i]))
        lo, hi = np.quantile(tr[:, i], [.05, .95], 0)
        tw = crps(np.minimum(X[:, :, i], lo), np.minimum(tr[:, i], lo)) + crps(np.maximum(X[:, :, i], hi), np.maximum(tr[:, i], hi))
        for b, k in bands.items():
            r[f"crps {v} {b}"] = cr[:, k].mean(1); r[f"tw90 {v} {b}"] = tw[:, k].mean(1); r[f"step {v} {b}"] = st[:, k[1:]].mean(1)
    cs, ct = crps(sX, sy), crps(np.maximum(sX, q), np.maximum(sy, q))
    for b, k in bands.items():
        r[f"shear {b}"] = cs[:, k[1:]].mean(1); r[f"twshear {b}"] = ct[:, k[1:]].mean(1)
    for lag in (1, 3):                       # variogram p = .5 on level pairs
        d = lambda a: np.sqrt(np.abs(a[..., lag:] - a[..., :-lag]))
        vg = (d(tr) - d(X).mean(1))**2
        for i, v in enumerate("uvT"):
            r[f"vario{lag} {v}"] = vg[:, i].mean(1)
    dy = np.diff(tr); s = dy.std(0); dd = (np.diff(X) / s).reshape(NC, M, -1); dy = (dy / s).reshape(NC, -1)
    r["energy score of steps"] = np.sqrt(((dd - dy[:, None])**2).sum(-1)).mean(1) - .5 * np.mean([np.sqrt(((dd - np.roll(dd, k, 1))**2).sum(-1)).mean(1) for k in range(1, 100, 6)], 0)
    r["p999 shear ratio memb/truth"] = np.quantile(sX, .999) / np.quantile(sy, .999)
    return r


R = {k: scores(np.concatenate(out[k], 1)) for k in V}
day = np.asarray(mm(base_f, "row_time")[ix]).astype("datetime64[D]")
u, g = np.unique(day, return_inverse=True); W = rng.multinomial(len(u), np.ones(len(u)) / len(u), 1000)[:, g].astype(np.float32)
print("cases", NC, "days", len(u), "| % change from trained, * = 95 % day-bootstrap CI excludes 0 (negative = better)"); print(f"{'':28s}", *[f"{k:>14s}" for k in V[1:]])
for s in R["trained"]:
    a = R["trained"][s]
    if np.ndim(a) == 0:
        print(f"{s:28s}", *[f"{R[k][s]:13.3f} " for k in V[1:]], f"trained {a:.3f}"); continue
    row = []
    for k in V[1:]:
        b = R[k][s]; l, h = np.quantile((W @ b) / (W @ a) - 1, [.025, .975]); row.append(f"{100 * (b.mean() / a.mean() - 1):+13.2f}{'*' if l * h > 0 else ' '}")
    print(f"{s:28s}", *row)
