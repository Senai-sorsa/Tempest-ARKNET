"""I3 synthetic twin for observation-operator training (INNOVATIVE_IDEAS F1, MASTER_PLAN §4.5). No real data.

Known truth x(c) on L levels = smooth signal + large-scale noise + small-scale noise. Two sources see it:
  A ("ERA5", 70 % of rows): vertically smoothed truth (Gaussian, width W_TRUE levels): the small scales are missing.
  B ("sonde", 30 %):       truth + a daytime warm bias aloft b(z)·day + white noise SIG_B.
A conditional generator G(c, eps) (MLP, m = 4, fair CRPS) is trained four ways and scored against the hidden truth:
  naive   - every row's target as given (what the fine-tune effectively does)
  b_only  - only the B rows, as given
  op      - A rows scored after a learnable smoothing S_w(samples); B rows after samples + b_phi(z)·day + sigma·N(0, 1);
            b_phi structurally 0 below level Z0 (the anchor), operators dropped at inference
  op_free - op without the structural zero (b_phi free at every level): the identifiability check
  op_fix  - op with sigma fixed at the known instrument error SIG_B (run 1: a learned sigma absorbed the real small-scale signal)
  op_nosig- op with no noise term on B rows
--vario W adds W x a variogram score (p = 0.5, adjacent levels) to every arm (run 2: marginal CRPS alone left the
level-to-level structure free, stepvar 2-3 under the operators).
Go / no-go for the real I7: op must beat naive and b_only on truth CRPS and recover W, b and sigma.
  python scripts/global/innov_twin.py [--steps 3000] [--seeds 3]"""
import argparse
import numpy as np
import torch

L, W_TRUE, SIG_B, Z0 = 24, 2.0, 0.3, 8
torch.set_num_threads(2)


def smooth_mat(w, L=L):
    i = torch.arange(L, dtype=torch.float32)
    k = torch.exp(-0.5 * ((i[:, None] - i[None]) / w) ** 2)
    return k / k.sum(1, keepdim=True)


def truth_bias():
    z = np.arange(L)
    return np.where(z >= 12, 0.8 * (z - 12) / (L - 12), 0.0).astype(np.float32)   # warm daytime bias growing aloft


def make(n, rng):
    z = np.linspace(0, 1, L)
    c = rng.normal(size=(n, 2)).astype(np.float32)
    mean = c[:, :1] * np.sin(np.pi * z) + c[:, 1:] * z
    big = rng.normal(size=(n, 1)) * 0.6 * np.cos(np.pi * z)                                  # large-scale noise
    small = rng.normal(size=(n, L)) @ smooth_mat(0.8).numpy().T * 1.2                        # small-scale noise (what A loses)
    x = (mean + big + small).astype(np.float32)
    day = (rng.random(n) < 0.5).astype(np.float32)
    isB = rng.random(n) < 0.3
    yA = x @ smooth_mat(W_TRUE).numpy().T
    yB = x + truth_bias()[None] * day[:, None] + rng.normal(size=(n, L)).astype(np.float32) * SIG_B
    y = np.where(isB[:, None], yB, yA).astype(np.float32)
    return c, x, y, day, isB


def crps_ens(s, y):   # fair CRPS, s (B, m, L), y (B, L)
    m = s.shape[1]
    fit = (s - y[:, None]).abs().mean(1)
    spr = (s[:, :, None] - s[:, None]).abs().sum((1, 2)) / (2 * m * (m - 1))
    return (fit - spr).mean()


class G(torch.nn.Module):
    def __init__(self, nz=8, w=128):
        super().__init__()
        self.nz = nz
        self.f = torch.nn.Sequential(torch.nn.Linear(2 + nz, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, L))

    def forward(self, c, m):
        e = torch.randn(c.shape[0], m, self.nz)
        return self.f(torch.cat([c[:, None].expand(-1, m, -1), e], -1))


def vario(s, y, p=0.5):   # adjacent-level variogram score, s (B, m, L), y (B, L)
    return ((((y[:, 1:] - y[:, :-1]) ** 2 + 1e-6) ** (p / 2) - (((s[..., 1:] - s[..., :-1]) ** 2 + 1e-6) ** (p / 2)).mean(1)) ** 2).mean()   # +1e-6: |d|^0.5 has an infinite gradient at 0 (run I3c went NaN)


def fit(arm, data, steps, seed, vw=0.0):
    torch.manual_seed(seed)
    c, x, y, day, isB = (torch.tensor(a) for a in data)
    if arm == "b_only":
        c, y, day, isB = c[isB], y[isB], day[isB], isB[isB]
    g = G()
    logw = torch.nn.Parameter(torch.tensor(0.0))                     # smoothing width (levels), learned
    b = torch.nn.Parameter(torch.zeros(L))
    logs = torch.nn.Parameter(torch.tensor(float(np.log(SIG_B)) if arm == "op_fix" else -1.0), requires_grad=arm != "op_fix")
    sig = (lambda: 0.0) if arm == "op_nosig" else (lambda: torch.exp(logs))
    mask = torch.ones(L) if arm == "op_free" else (torch.arange(L) >= Z0).float()
    ps = list(g.parameters()) + ([logw, b] + ([logs] if arm in ("op", "op_free") else []) if arm.startswith("op") else [])
    opt = torch.optim.Adam(ps, 2e-3)
    for it in range(steps):
        k = torch.randint(0, len(c), (512,))
        s = g(c[k], 4)
        if arm.startswith("op"):
            sA = s @ smooth_mat(torch.exp(logw) + 0.05).T
            sB = s + (b * mask)[None, None] * day[k, None, None] + sig() * torch.randn_like(s)
            s = torch.where(isB[k, None, None], sB, sA)
        loss = crps_ens(s, y[k]) + (vw * vario(s, y[k]) if vw else 0.0)
        opt.zero_grad(); loss.backward(); opt.step()
    return g, float(torch.exp(logw) + 0.05), (b * mask).detach().numpy(), float(sig())


def evaluate(g, rng):
    c, x, *_ = make(4000, rng)
    with torch.no_grad():
        s = g(torch.tensor(c), 32)
    xt = torch.tensor(x)
    crps = float(crps_ens(s, xt))
    err = (s.mean(1) - xt)
    sd = s.std(1)
    ssr = float(sd.pow(2).mean().sqrt() / err.pow(2).mean().sqrt())
    small = lambda a: (a[..., 1:] - a[..., :-1])                       # level-to-level steps: small-scale structure
    pr = float(small(s).var() / small(xt).var())
    return crps, ssr, pr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--arms", default="naive,b_only,op,op_free")
    ap.add_argument("--vario", type=float, default=0.0)
    a = ap.parse_args()
    print(f"I3 twin: vario weight {a.vario}, L={L}, A smoothing width {W_TRUE} levels, B noise {SIG_B}, day bias max 0.8 above level 12, anchor below {Z0}")
    print("cols: truth CRPS (lower better) | spread/skill (1 = calibrated) | step variance ratio (1 = right small-scale power) | recovered W, sigma, bias rmse")
    res = {}
    for arm in a.arms.split(","):
        for sd in range(a.seeds):
            rng = np.random.default_rng(100 + sd)
            g, w, b, sg = fit(arm, make(40000, rng), a.steps, sd, a.vario)
            cr, ssr, pr = evaluate(g, np.random.default_rng(999))
            brm = float(np.sqrt(np.mean((b - truth_bias()) ** 2))) if arm.startswith("op") else np.nan
            res.setdefault(arm, []).append(cr)
            print(f"  {arm:8s} seed {sd}: CRPS {cr:.4f}  ssr {ssr:.3f}  stepvar {pr:.3f}" + (f"  W {w:.2f} (true {W_TRUE})  sigma {sg:.3f} (true {SIG_B})  bias rmse {brm:.3f}" if arm.startswith("op") else ""), flush=True)
    base = np.mean(res["naive"])
    for k, v in res.items():
        print(f"{k:8s} mean CRPS {np.mean(v):.4f} ({100 * (np.mean(v) / base - 1):+.1f} % vs naive), seed sd {np.std(v):.4f}")


def _selftest():
    m = smooth_mat(2.0)
    assert torch.allclose(m.sum(1), torch.ones(L)) and float(m[5, 5]) < 1
    s = torch.zeros(2, 4, L); y = torch.zeros(2, L)
    assert float(crps_ens(s, y)) == 0.0 and float(vario(s, y)) == 0.0


if __name__ == "__main__":
    _selftest()
    main()
