"""Toy: expected loss vs model spread x and model decorrelation, truth = correlated Gaussian. A fair loss has its minimum at 1.0 / rho 0.8."""
import math, torch
from tempest.generator.model import afcrps, energy_score
from tempest.generator import s25_losses as L
torch.manual_seed(1); B, n, m = 4096, 16, 4; z = torch.arange(n).float()
def draw(k, rho, sc, mean):
    C = rho ** (z[:, None] - z[None]).abs(); return mean[:, None] + sc * torch.randn(B, k, n) @ torch.linalg.cholesky(C).T
ci, cj = torch.meshgrid(torch.arange(0, 6), torch.arange(10, 16), indexing="ij"); ci, cj = ci.flatten(), cj.flatten()
T = {"afcrps": lambda s, y: afcrps(s, y, 1.0), "es": lambda s, y: energy_score(s, y) / math.sqrt(n), "ssr": L.ssr_loss, "xcorr": lambda s, y: L.cross_corr_loss(s, y, ci, cj)}
def run(tag, rho, sc, err=0.0, R=40):
    acc = {k: [] for k in T}
    for _ in range(R):
        mu = torch.randn(B, n); y = draw(1, .9, 1., mu)[:, 0]; s = draw(m, rho, sc, mu + err * torch.randn(B, 1))   # err: conditional-mean error shared by all heights
        for k, f in T.items(): acc[k].append(float(f(s, y).mean()))
    print(f"{tag:26s}", "  ".join(f"{k} {sum(v)/R:.5f}" for k, v in acc.items()))
for sc in (.8, .9, 1., 1.1, 1.2): run(f"spread {sc}", .9, sc)
for r in (.7, .8, .85, .9, .95, .98): run(f"rho {r}", r, 1.)
for r in (.85, .9, .95): run(f"mean err .5, rho {r}", r, 1., .5)
