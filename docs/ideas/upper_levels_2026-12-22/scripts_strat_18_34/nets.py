"""Small CPU copies of the strat_ext net (same inputs, same Gaussian CRPS loss) trained with whole years left out.
Usage: nets.py <variant> <fold 0-5 | 6>. Fold k < 6: train on grp 0 without 5 years, predict grp 2 (stations AND years unseen) in those years. Fold 6: train on all of grp 0 (<= 2020), predict 2021 at grp 1 + grp 2.
Variants: base (as shipped), noqbo, jit (QBO + N(0, 5 m/s) while training, true value at test), trop (QBO x exp(-(lat/18)^2)), bagJ (J = 0..4, base net without every 5th block of 2 years), small (64 wide, 2 deep, base inputs)
Writes <cache>/p_<variant>_<fold>.npz: mu, sd (n, 42), row index."""
from lib import *
import torch, time
torch.set_num_threads(2)
FO = [(1991, 1995), (1996, 2000), (2001, 2005), (2006, 2010), (2011, 2015), (2016, 2020)]
def split(f):
    g, y = M["grp"], M["yr"]
    if f == 6: return np.flatnonzero(g == 0), np.flatnonzero((y == 2021) & ((g == 1) | (g == 2)))
    a, b = FO[f]; m = (y >= a) & (y <= b); return np.flatnonzero((g == 0) & ~m), np.flatnonzero((g == 2) & m)
def crps_t(mu, ls, y):
    s = torch.exp(ls); z = (y - mu) / s; n = torch.distributions.Normal(0.0, 1.0); return s * (z * (2 * n.cdf(z) - 1) + 2 * torch.exp(n.log_prob(z)) - 0.5641896)
def fit(X, Y, width=256, depth=3, epochs=20, bs=4096, lr=2e-3, seed=0, jit=0.0, wd=1e-4):
    torch.manual_seed(seed); xm, xs = X.mean(0), np.maximum(X.std(0), 1e-3); rm, rs = np.nanmean(Y, 0), np.nanstd(Y, 0); k = Y.shape[1]
    A = torch.tensor((X - xm) / xs); B = torch.tensor(np.nan_to_num((Y - rm) / rs)); W = torch.tensor(np.isfinite(Y)); L, n = [], X.shape[1]
    for _ in range(depth): L += [torch.nn.Linear(n, width), torch.nn.SiLU()]; n = width
    net = torch.nn.Sequential(*L, torch.nn.Linear(n, 2 * k)); opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=wd); S = epochs * (len(A) // bs); sch = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=S)
    js = torch.tensor(np.r_[np.zeros(X.shape[1] - 2), jit / xs[-2:]].astype("f4"))
    for ep in range(epochs):
        p = torch.randperm(len(A))
        for j in range(len(A) // bs):
            b = p[j * bs:(j + 1) * bs]; x = A[b]; x = x + torch.randn_like(x) * js if jit else x
            opt.zero_grad(); o = net(x); c = crps_t(o[:, :k], o[:, k:].clamp(-6, 3), B[b]); ((c * W[b]).sum() / W[b].sum()).backward(); opt.step(); sch.step()
    def pred(X2):
        with torch.no_grad(): o = torch.cat([net(torch.tensor((X2[i:i + 20000] - xm) / xs)) for i in range(0, len(X2), 20000)]).numpy()
        return (o[:, :k] * rs + rm).astype("f4"), (np.exp(np.clip(o[:, k:], -6, 3)) * rs).astype("f4")
    return pred
def prep(X, i, var):
    X = X.copy()
    if var == "noqbo": X[:, -2:] = 0
    if var == "trop": X[:, -2:] *= np.exp(-(M["lat"][i] / 18) ** 2)[:, None].astype("f4")
    return X
if __name__ == "__main__":
    var, f = sys.argv[1], int(sys.argv[2]); t0 = time.time(); out = os.path.join(os.environ["S34"], f"p_{var}_{f}.npz"); tr, te = split(f)
    if var.startswith("bag"): tr = tr[((M["yr"][tr] - 1991) // 2) % 5 != int(var[3])]
    X, Y = xy(tr); kw = dict(width=64, depth=2) if var == "small" else dict(jit=5.0) if var == "jit" else {}
    p = fit(prep(X, tr, var), Y, **kw); X2, Y2 = xy(te); mu, sd = p(prep(X2, te, var)); np.savez(out, i=te, mu=mu, sd=sd)
    c = crps_g(Y2, mu, sd); print(var, f, len(tr), len(te), "crps", " ".join(f"{v}{b} {np.nanmean(c[:, cols(v, b)]):.3f}" for v in VARS for b in BAND), f"{time.time()-t0:.0f}s", flush=True)
