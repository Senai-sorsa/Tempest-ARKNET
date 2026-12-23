"""Small conditional-MEAN screen of input / network structures on ERA5 base rows (years <= 2021), held-out years = every 4th.
Not the generator: width 192, 2 blocks, MSE on standardised u, v, T levels. Ranks structures; the irreducible part of the MSE
is large, so read differences against the 5-seed ensemble gain (what removing all fit noise is worth)."""
import sys, time, runpy, io, contextlib, numpy as np, torch, torch.nn as nn
D = __file__.rsplit("mean_arch.py", 1)[0]
src = open(D + "driver_spread.py", encoding="utf8").read().split('DR = [')[0]      # same loader
sys.argv = ["x", "160000"]; exec(src)
torch.set_num_threads(4)
prof = np.concatenate([np.cumsum(t[:, [i for i, n in enumerate(tn) if n.startswith(v + "_")]], 1) for v in ("u", "v", "T")], 1)
te = (yr.astype(int) % 4) == 1; tr = ~te
LIN = [ix[n] for n in ("year", "oni", "wwv", "qbo30", "qbo50", "vf50", "eesc")]
keep = [i for i, n in enumerate(names) if i not in LIN and n not in ("lat", "lon")]
z = lambda M: (M - M[tr].mean(0)) / np.maximum(M[tr].std(0), 1e-6)
Xk, Xl, Y = z(c[:, keep]).clip(-8, 8), z(c[:, LIN]), z(prof)
kn = [names[i] for i in keep]
def ple(x, nb=8):
    e = np.unique(np.quantile(x[tr], np.linspace(0, 1, nb + 1)));
    return np.stack([np.clip((x - a) / (b - a), 0, 1) for a, b in zip(e[:-1], e[1:])], 1)
cl = [i for i, n in enumerate(kn) if n.startswith("clim_")]
Pc = np.concatenate([ple(Xk[:, i]) for i in cl], 1); Pc = (Pc - Pc[tr].mean(0)) * 2
s1, c1 = c[:, ix["doy_sin"]], c[:, ix["doy_cos"]]; h1, k1 = c[:, ix["hour_sin"]], c[:, ix["hour_cos"]]
w, hh = np.arctan2(s1, c1), np.arctan2(h1, k1)
Per = np.stack([f(k * a) for a in (w, hh) for k in (2, 3) for f in (np.sin, np.cos)], 1) * 1.4
A = np.concatenate([np.ones((len(Xk), 1)), Xk, Xl], 1); Wr = np.linalg.solve(A[tr].T @ A[tr] + 1e-3 * tr.sum() * np.eye(A.shape[1]), A[tr].T @ Y[tr]); RID = A @ Wr
T_ = lambda a: torch.tensor(a, dtype=torch.float32)
class Net(nn.Module):
    def __init__(s, ni, nl, no, W=192, L=2, ln=True, k=1, ctx=0, rank=0):
        super().__init__(); s.k, s.ctx = k, ctx
        if k > 1: s.r = nn.Parameter(torch.randint(0, 2, (k, ni)).float() * 2 - 1)
        s.inp = nn.Linear(ni, W); s.nm = nn.ModuleList([nn.LayerNorm(W) if ln else nn.Identity() for _ in range(L + 1)])
        s.ff = nn.ModuleList([nn.Sequential(nn.Linear(W, W), nn.SiLU(), nn.Linear(W, W)) for _ in range(L)])
        s.head = nn.Sequential(nn.Linear(W, rank, bias=False), nn.Linear(rank, no)) if rank else (nn.Linear(W, no) if k == 1 else None)
        if k > 1: s.hw = nn.Parameter(torch.randn(k, W, no) / W ** .5); s.hb = nn.Parameter(torch.zeros(k, 1, no))
        s.sl = nn.Sequential(nn.Linear(ni, 64), nn.SiLU(), nn.Linear(64, no * nl)); nn.init.zeros_(s.sl[2].weight); nn.init.zeros_(s.sl[2].bias); s.nl = nl
        if ctx: s.cx = nn.Sequential(nn.Linear(ni, 64), nn.SiLU(), nn.Linear(64, 2 * W * L)); nn.init.zeros_(s.cx[2].weight); nn.init.zeros_(s.cx[2].bias)
    def forward(s, x, l):
        lin = torch.einsum("bk,bkd->bd", l, s.sl(x).view(len(x), s.nl, -1))
        h = s.inp(x if s.k == 1 else x[None] * s.r[:, None]); f = s.cx(x).chunk(2 * len(s.ff), -1) if s.ctx else None
        for i, b in enumerate(s.ff):
            q = s.nm[i](h); h = h + b(q if f is None else q * (1 + f[2 * i]) + f[2 * i + 1])
        h = s.nm[-1](h)
        return (s.head(h) if s.k == 1 else torch.baddbmm(s.hb, h, s.hw)) + lin
def fit(seed, extra=None, b2=0.999, lr=2e-3, skip=False, steps=1500, bs=2048, **kw):
    torch.manual_seed(seed); X = Xk if extra is None else np.concatenate([Xk, extra], 1)
    X, L, y = T_(X), T_(Xl), T_(Y - RID if skip else Y); it = torch.tensor(np.flatnonzero(tr)); g = torch.Generator().manual_seed(seed)
    n = Net(X.shape[1], L.shape[1], y.shape[1], **kw); o = torch.optim.AdamW(n.parameters(), lr, betas=(.9, b2), weight_decay=1e-4)
    sch = torch.optim.lr_scheduler.CosineAnnealingLR(o, steps)
    for _ in range(steps):
        j = it[torch.randint(len(it), (bs,), generator=g)]; p = n(X[j], L[j]); loss = ((p - (y[j] if n.k == 1 else y[j][None])) ** 2).mean()
        o.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(n.parameters(), 1.); o.step(); sch.step()
    with torch.no_grad():
        q = torch.cat([(lambda r: r if n.k == 1 else r.mean(0))(n(a, b)) for a, b in zip(X[te].split(8192), L[te].split(8192))]).numpy()
    return q + (RID[te] if skip else 0)
Yt = Y[te]; mse = lambda p: np.array([((p - Yt)[:, i * 44:(i + 1) * 44] ** 2).mean() for i in range(3)])
print("ridge  u,v,T mse", mse(RID[te]).round(4), "train/test rows", tr.sum(), te.sum())
ARMS = dict(base={}, ple_clim=dict(extra=Pc), harmonics=dict(extra=Per), b2_95=dict(b2=.95), noLN=dict(ln=False), ctxFiLM=dict(ctx=1), ridge_skip=dict(skip=True), rank24=dict(rank=24), wide384=dict(W=384), tabm8=dict(k=8))
base = None
for a, kw in ARMS.items():
    t0 = time.time(); P_ = [fit(s, **kw) for s in range(3)]; M = np.array([mse(p) for p in P_]); E = mse(np.mean(P_, 0))
    if base is None: base = M
    d = 100 * (M / base - 1)
    print(f"{a:10s} d% vs base (u v T) {d.mean(0).round(2)} seed sd {d.std(0, ddof=1).round(2)} | 3-seed mean {(100*(E/base.mean(0)-1)).round(2)} | mse {M.mean(0).round(4)} {time.time()-t0:.0f}s", flush=True)
