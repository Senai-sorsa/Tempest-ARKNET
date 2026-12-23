"""GX10 v5 probe: tail capture of candidate shear03 proxies (share of the top-0.1 % shear03 draws in the proxy's top 1 / 5 %).
Proxies are cheap profile metrics that are not the target: mean wind 0-3 km (M9 v1), wind sd over 0-3 km levels, speed range 0-3 km,
coarse shear (every 3rd level, 0-3 km)."""
import sys, numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "data/kit/rebuild")
import gx10_is as G
lo = G.lo3
def sd03(x):
    u, v = x[:, :G.NH][:, lo], x[:, G.NH:2 * G.NH][:, lo]
    return np.sqrt(u.var(1) + v.var(1))
def range03(x):
    s = np.hypot(x[:, :G.NH], x[:, G.NH:2 * G.NH])[:, lo]
    return s.max(1) - s.min(1)
def coarse03(x):
    j = np.flatnonzero(lo)[::3]; u, v = x[:, :G.NH][:, j], x[:, G.NH:2 * G.NH][:, j]
    return (np.hypot(np.diff(u, 1), np.diff(v, 1)) / np.diff(G.H[j])).max(1)
PROX = dict(mean_wind03=G.mean_wind03, sd03=sd03, range03=range03, coarse03=coarse03)
if __name__ == "__main__":
    rng = np.random.default_rng(21); xs = [G.gen(rng.standard_normal((100_000, G.ga.noise_dim)), rng) for _ in range(4)]
    x = np.concatenate(xs); f = G.shear03(x); top = f > np.quantile(f, 0.999)
    assert top.sum() >= 300
    for k, m in PROX.items():
        z = m(x); print(f"{k:12s} capture top1% {(top & (z > np.quantile(z, .99))).sum() / top.sum():.2f}  top5% {(top & (z > np.quantile(z, .95))).sum() / top.sum():.2f}", flush=True)
