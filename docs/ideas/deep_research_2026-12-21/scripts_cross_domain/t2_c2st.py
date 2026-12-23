"""T2: classifier two-sample test, real sounding against generated member, fit on b5 cases (2019-21), read on DEV 2022-23 (diagnostic).
50 members give the case mean / sd; candidates come from the other 50, so a member and the truth are exchangeable if the model is right."""
from common import *
import sys, torch
torch.set_num_threads(4)
def A(l, p):                                  # AUC by ranks (continuous scores, ties negligible)
    r = np.empty(len(p)); r[np.argsort(p)] = np.arange(1, len(p) + 1); n = l.sum(); return (r[l == 1].sum() - n * (n + 1) / 2) / (n * (len(p) - n))
def fit(a, st, seed):                         # a (cases, 51, d): column 0 = truth. Station-grouped early stopping on the fit period only
    torch.manual_seed(seed); a = torch.tensor(np.clip(a, -8, 8), dtype=torch.float32); u = np.unique(st); hold = np.isin(st, np.random.default_rng(seed).permutation(u)[:len(u) // 5])
    net = torch.nn.Sequential(torch.nn.Linear(a.shape[-1], 64), torch.nn.SiLU(), torch.nn.Dropout(.3), torch.nn.Linear(64, 32), torch.nn.SiLU(), torch.nn.Linear(32, 1)); opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=3e-2)
    sp = torch.nn.functional.softplus; L = lambda b: .5 * sp(-net(b[:, 0])).mean() + .5 * sp(net(b[:, 1:])).mean()
    tr, va = a[~hold], a[hold]; best, keep, bad = 9, None, 0
    for ep in range(60):
        net.train()
        for i in torch.randperm(len(tr)).split(64):
            b = tr[i][:, torch.cat([torch.zeros(1, dtype=torch.long), 1 + torch.randperm(50)[:12]])]; opt.zero_grad(); L(b).backward(); opt.step()
        net.eval()
        with torch.no_grad(): q = L(va).item()
        if q < best: best, keep, bad = q, {k: v.clone() for k, v in net.state_dict().items()}, 0
        else: bad += 1
        if bad > 7: break
    net.load_state_dict(keep); return net, best
def feats(name, truth):
    c, x = bench(name); ct, y = bench(truth); o = {k: i for i, k in enumerate(ct)}; ix = np.array([o[k] for k in c]); y = {v: y[v][ix] for v in "uvT"}
    ok = np.all([np.isfinite(y[v]).all(1) for v in "uvT"], 0); c = c[ok]
    F = {}
    for v in "uvT":
        X = np.concatenate([y[v][ok][:, None], x[v][ok]], 1); R, C = X[:, 51:], X[:, :51]          # C[:, 0] = truth, 1..50 candidate members
        z = lambda f: (f(C) - f(R).mean(1, keepdims=True)) / (f(R).std(1, keepdims=True) + 1e-3)
        F["lev " + v] = z(lambda a: a); F["step " + v] = z(lambda a: np.diff(a, axis=-1)); F["curv " + v] = np.abs(z(lambda a: np.diff(a, 2, axis=-1)))
    return c, F, {v: x[v][ok] for v in "uvT"}, {v: y[v][ok] for v in "uvT"}
DEVN = sys.argv[1] if len(sys.argv) > 1 else "lr4nf4k_msw3a"
cb, Fb, _, _ = feats("b5_lr4nf4k_msw3a", "b5_truth"); cd, Fd, xd, yd = feats(DEVN, "dev_truth")
print("fit cases", len(cb), "DEV cases", len(cd)); st = np.array([a.split("|")[0] for a in cd])
rng = np.random.default_rng(0)
def run(keys):
    f = lambda F: np.concatenate([F[k] for k in keys], -1); a, b = f(Fb), f(Fd); sb = np.array([q.split("|")[0] for q in cb]); z = 0; vl = []
    for sd in range(3):
        n, q = fit(a, sb, sd); vl.append(q)
        with torch.no_grad(): z = z + n(torch.tensor(np.clip(b, -8, 8), dtype=torch.float32))[..., 0].numpy() / 3
    print(f"  held-station loss {np.mean(vl):.4f} (chance {np.log(2):.4f})", end=" "); p = 1 / (1 + np.exp(-z))
    return p, A(np.r_[np.ones(len(b)), np.zeros(50 * len(b))], np.r_[p[:, 0], p[:, 1:].ravel()])
S = {"levels u": ["lev u"], "levels v": ["lev v"], "levels T": ["lev T"], "steps u": ["step u"], "steps v": ["step v"], "steps T": ["step T"], "curv u": ["curv u"], "curv v": ["curv v"], "curv T": ["curv T"],
     "all levels": ["lev u", "lev v", "lev T"], "all": list(Fb)}
for k, ks in S.items():
    p, a = run(ks); u = np.array([(p[i, 0] > p[i, 1:]).mean() for i in range(len(p))]); l, h = boot(u, st); print(f"  AUC {k:11s} pooled {a:.3f}   within-case {u.mean():.3f} [{l:.3f},{h:.3f}]", flush=True)
w = p[:, 1:] / (1 - p[:, 1:]); w = np.clip(w / w.mean(1, keepdims=True), .1, 5); w /= w.sum(1, keepdims=True); print(f"  effective members {np.mean(1/(w**2).sum(1)):.0f} of 50")
def wcr(x, y, w):
    o = np.argsort(x, 1); xs = np.take_along_axis(x, o, 1); ws = np.take_along_axis(np.broadcast_to(w[..., None], x.shape), o, 1); cw = np.cumsum(ws, 1) - ws
    g = (ws * xs * (2 * cw + ws - 1)).sum(1) * 2; return (w[..., None] * np.abs(x - y[:, None])).sum(1) - g / 2 / (1 - (w**2).sum(1))[:, None]
e = np.full_like(w, 1 / 50); iu = np.triu_indices(NH, 1); sep = 1 / (iu[1] - iu[0])
for v in "uvT":
    X, Y = xd[v][:, :50], yd[v]; d = wcr(X, Y, w) - wcr(X, Y, e); g = wcr(X, Y, e)
    s = "  ".join("%s %+.2f%% [%+.2f,%+.2f]" % ((b, 100 * d[:, j].mean() / g[:, j].mean()) + tuple(100 * q / g[:, j].mean() for q in boot(d[:, j].mean(1), st))) for b, j in BJ.items())
    P = np.abs(X[..., iu[0]] - X[..., iu[1]])**.5; O = np.abs(Y[:, iu[0]] - Y[:, iu[1]])**.5
    vs = lambda q: ((((q[..., None] * P).sum(1) - O)**2) * sep).sum(-1) / sep.sum()
    dv = vs(w) - vs(e); print(f"  reweight crps {v}: {s}   vario {100*dv.mean()/vs(e).mean():+.2f}% {np.round(100*boot(dv, st)/vs(e).mean(), 2)}", flush=True)
