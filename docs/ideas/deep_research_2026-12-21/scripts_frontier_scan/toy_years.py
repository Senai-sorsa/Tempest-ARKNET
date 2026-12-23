"""Synthetic toy (no project data): few independent years, 7 year-level drivers entering as straight lines, energy-type generator.
Which 2025-26 trick repairs the spread on UNSEEN years? Arms share data and init per seed.
    CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 PYTHONPATH=. nice .venv/Scripts/python.exe -W ignore -u <this file>
"""
import math, sys, time
import torch, torch.nn as nn
torch.set_num_threads(4)
P, H, NZ, NP, STEPS = 7, 6, 8, 4, 1200          # drivers, outputs, noise dims, place inputs, steps
SHARE = 0.4                                      # year-level share of the variance the drivers do not explain


class Gen(nn.Module):
    def __init__(s, ddm=False, noisy=False):
        super().__init__()
        s.inp, s.a, s.b, s.out = nn.Linear(NP + NZ, 96), nn.Linear(96, 96), nn.Linear(96, 96), nn.Linear(96, H)
        s.slope = nn.Sequential(nn.Linear(NP, 32), nn.SiLU(), nn.Linear(32, H * P))
        nn.init.zeros_(s.slope[-1].weight); nn.init.zeros_(s.slope[-1].bias)
        s.dd = nn.Linear(H + 1, 96) if ddm else None
        s.ns = nn.Parameter(torch.full((H, P), -3.0)) if noisy else None
    def forward(s, x, d, m, xs=None, drive=True):
        B = len(x); e = torch.randn(B, m, NZ)
        h = s.inp(torch.cat([x[:, None].expand(-1, m, -1), e], -1))
        if s.dd is not None:
            if xs is None: xs = torch.cat([torch.randn(B, m, H), torch.ones(B, m, 1)], -1)
            h = h + s.dd(xs)
        h = torch.nn.functional.silu(h); h = h + torch.nn.functional.silu(s.a(h)); h = h + torch.nn.functional.silu(s.b(h))
        y = s.out(h)
        if drive:
            k = s.slope(x).view(B, 1, H, P)
            if s.ns is not None: k = k + s.ns.exp() * torch.randn(B, m, H, P)
            y = y + (k * d[:, None, None]).sum(-1)
        return y


def crps(s, y):
    m = s.shape[1]
    return (s - y[:, None]).abs().mean(1) - (s[:, :, None] - s[:, None]).abs().sum((1, 2)) / (2 * m * (m - 1))


def world(seed, ny):
    g = torch.Generator().manual_seed(seed); A = torch.randn(NP, H * P, generator=g) * .12; C = torch.randn(NP, H, generator=g) * .5
    B = torch.randn(NP, H, generator=g) * .5
    def draw(n, yrs, gg):
        D = torch.randn(yrs, P, generator=gg); E = torch.randn(yrs, 2, H, generator=gg)
        yr = torch.randint(yrs, (n,), generator=gg); x = torch.randn(n, NP, generator=gg)
        yv = E[yr, 0] + .6 * E[yr, 1] * torch.tanh(x @ B)                       # unobserved year effect, smooth in place
        yv = yv / (1 + .36 * .2) ** .5
        y = torch.sin(x @ C) + ((x @ A).tanh().view(n, H, P) * D[yr][:, None]).sum(-1) + math.sqrt(SHARE) * yv + math.sqrt(1 - SHARE) * torch.randn(n, H, generator=gg)
        return x, D[yr], y, yr
    gg = torch.Generator().manual_seed(seed + 1000)
    return draw(60000, ny, gg), draw(40000, 400, gg)


def train(tr, seed, ddm=0., noisy=False, ssr=0., mse_t=None, fixed=None, steps=STEPS):
    torch.manual_seed(seed); x, d, y, _ = tr; net = Gen(ddm > 0, noisy)
    ps = [p for n, p in net.named_parameters() if fixed is None or not n.startswith("slope")]
    op = torch.optim.AdamW(ps, 3e-3, weight_decay=1e-4); sch = torch.optim.lr_scheduler.CosineAnnealingLR(op, steps)
    for _ in range(steps):
        i = torch.randint(len(x), (1024,)); xs = None
        if ddm:
            t = torch.where(torch.rand(1024, 1, 1) < ddm, torch.rand(1024, 1, 1), torch.ones(1024, 1, 1)).expand(-1, 4, 1)
            xs = torch.cat([(1 - t) * y[i][:, None] + t * torch.randn(1024, 4, H), t], -1)
        s = net(x[i], d[i], 4, xs, drive=fixed is None); l = crps(s, y[i]).mean()
        if ssr:
            r = s if xs is None else s[xs[:, 0, -1] == 1]; yy = y[i] if xs is None else y[i][xs[:, 0, -1] == 1]
            tgt = (r.mean(1) - yy).pow(2).mean(0).detach() if mse_t is None else mse_t
            l = l + ssr * (torch.log(r.var(1).mean(0) * 1.25) - torch.log(tgt)).pow(2).mean()
        op.zero_grad(); l.backward(); op.step(); sch.step()
    return net


def slopefit(x, d, y, seed, steps=600):
    """mean model: place net + straight-line drivers, squared error"""
    torch.manual_seed(seed); f = nn.Sequential(nn.Linear(NP, 64), nn.SiLU(), nn.Linear(64, H)); k = nn.Sequential(nn.Linear(NP, 32), nn.SiLU(), nn.Linear(32, H * P))
    op = torch.optim.AdamW([*f.parameters(), *k.parameters()], 3e-3, weight_decay=1e-4); sch = torch.optim.lr_scheduler.CosineAnnealingLR(op, steps)
    for _ in range(steps):
        i = torch.randint(len(x), (1024,)); l = (f(x[i]) + (k(x[i]).view(-1, H, P) * d[i][:, None]).sum(-1) - y[i]).pow(2).mean()
        op.zero_grad(); l.backward(); op.step(); sch.step()
    dr = lambda x, d: (k(x).view(-1, H, P) * d[:, None]).sum(-1).detach()
    return (lambda x, d: f(x).detach() + dr(x, d)), dr


@torch.no_grad()
def evaluate(net, te, dr=None):
    x, d, y, _ = te; s = net(x, d, 32, drive=dr is None)
    if dr is not None: s = s + dr(x, d)[:, None]
    e = y - s.mean(1); v = s.var(1) * (1 + 1 / 32)
    return crps(s, y).mean().item(), (e.pow(2).mean() / v.mean()).sqrt().item(), ((y < s.min(1)[0]) | (y > s.max(1)[0])).float().mean().item() / (2 / 33)


if __name__ == "__main__":
    for ny in (30, 60):
        R = {}
        for seed in range(4):
            t0 = time.time(); tr, te = world(seed, ny); x, d, y, yr = tr; K = 6
            full, drf = slopefit(x, d, y, seed); oof = torch.zeros_like(y); dro = torch.zeros_like(y)
            for k in range(K):
                v = (yr * K // ny) == k; m_, dr_ = slopefit(x[~v], d[~v], y[~v], seed + 10 + k); oof[v] = m_(x[v], d[v]); dro[v] = dr_(x[v], d[v])
            mse_o = (y - oof).pow(2).mean(0); res = (x, d, y - dro, yr); ins = (x, d, y - drf(x, d), yr)
            arms = {"plain": (dict(), tr, None), "ssr in-sample": (dict(ssr=.1), tr, None), "ssr out-of-fold": (dict(ssr=.1, mse_t=mse_o), tr, None),
                    "ddm .5": (dict(ddm=.5), tr, None), "ddm 1-ish .9": (dict(ddm=.9), tr, None), "noisy slopes": (dict(noisy=True), tr, None),
                    "frozen slope, in-fold resid": (dict(fixed=1), ins, drf), "frozen slope, OOF resid": (dict(fixed=1), res, drf)}
            for n, (kw, data, dr) in arms.items(): R.setdefault(n, []).append(evaluate(train(data, seed, **kw), te, dr))
            print(f"years {ny} seed {seed} {time.time() - t0:.0f} s", flush=True)
        b = torch.tensor(R["plain"])
        for n, r in R.items():
            r = torch.tensor(r); dc = 100 * (r[:, 0] / b[:, 0] - 1)
            print(f"years {ny} {n:28s} crps {r[:, 0].mean():.4f}  vs plain {dc.mean():+.2f} % (sd {dc.std():.2f})  err/spread {r[:, 1].mean():.3f}  outside-32 ratio {r[:, 2].mean():.2f}", flush=True)
