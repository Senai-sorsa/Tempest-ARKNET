"""T1: is the served net's residual a displacement of the forecast's own gradients, and does that give a better joint distribution?
Residual z = (err + mu - m) / (s sd) for u, v, T at every 2nd height (66 numbers); m, s fitted on 2021 per height x lead.
(a) share of z'z explained by one east + north displacement per profile (and one per band); placebo = gradients of the same place at the next valid time.
(b) correlation matrix: R0 = 2021 residual correlation per lead (A), per lead x 5 zones (B). Flow: R = corr(R0 + lam * (gx gx' + gy gy') * exp(-|dz| / H)),
g = gradient / sd, lam and H per lead fitted by likelihood on 2021. Marginals never change. Scored on 2022: NLL and CRPS of 14 linear outcomes."""
import os
import numpy as np
from fclib import load, crps, boot
from tempest.profiles.to_heights import HEIGHTS
S = os.environ["ATMO"]; K = np.arange(0, 44, 2); H = np.asarray(HEIGHTS, float)[K]; cols = np.concatenate([K, K + 44, K + 88]); hh = np.tile(H, 3); n = len(cols)
LE = [0, 2, 4, 6, 9]


def get(y):
    Z, SD, G = [], [], []
    for m in range(1, 13):
        c = load(y, [m]); r = (c["err"] + c["mu"])[..., cols][:, LE]; sd = c["sd"][..., cols][:, LE]
        with np.load(f"{S}/feat_{y}{m:02d}.npz") as f:
            g = f["G"]
        g = g.reshape(-1, 10, *g.shape[1:])[:, LE][:, :, :, K]                       # case, lead, point, 22, 28
        g = np.stack([np.concatenate([g[..., 4 * a + v] for v in range(3)], -1) for a in (0, 1)], -1).astype(np.float32)
        Z.append(r); SD.append(sd); G.append(g / sd[..., None])
    lat = c["lat"]; zone = np.digitize(lat, [-60, -23.5, 23.5, 60])
    return np.concatenate(Z), np.concatenate(SD), np.concatenate(G), zone


def corr(C): d = np.sqrt(np.einsum("...ii->...i", C)); return C / d[..., None] / d[..., None, :]


def nll(R, z):
    L = np.linalg.cholesky(R); w = np.linalg.solve(L, z[..., None])[..., 0]
    return .5 * (w ** 2).sum(-1) + np.log(np.einsum("...ii->...i", L)).sum(-1)


r1, s1, g1, zone = get(2021); r2, s2, g2, _ = get(2022)
band = lambda lo, hi: ((hh[:22] >= lo) & (hh[:22] <= hi)) / max(1, ((H >= lo) & (H <= hi)).sum())
near = lambda z: (np.arange(22) == np.abs(H - z).argmin()).astype(float)
O = []; names = []
for v in range(3):
    for nm, a in (("mean 0-5", band(0, 5000)), ("mean 5-12", band(5000, 12000)), ("diff 1-5", near(5000) - near(1000)), ("diff 5-10", near(10000) - near(5000)), ("diff 10-16", near(16000) - near(10000))):
        q = np.zeros(n); q[22 * v:22 * v + 22] = a; O.append(q); names.append("uvT"[v] + " " + nm)
for nm, a in (("u+v mean 5-12", band(5000, 12000)), ("u+v mean 0-5", band(0, 5000))):
    q = np.zeros(n); q[:22] = a; q[22:44] = a; O.append(q); names.append(nm)
O = np.array(O)
dz = np.abs(hh[:, None] - hh[None])
for k, li in enumerate(LE):
    a1, a2 = r1[:, k], r2[:, k]; ok1, ok2 = [np.isfinite(a).all(-1) & np.isfinite(g[:, k]).all((-1, -2)) for a, g in ((a1, g1), (a2, g2))]
    m = np.nanmean(a1, (0, 1)); s = np.sqrt(np.nanmean(((a1 - m) / s1[:, k]) ** 2, (0, 1)))
    z1, z2 = (a1 - m) / s1[:, k] / s, (a2 - m) / s2[:, k] / s
    G1, G2 = g1[:, k] / s[:, None], g2[:, k] / s[:, None]
    # (a)
    def share(z, G, sl=slice(None)):
        G, z = G[..., sl, :], z[..., sl]; M = np.einsum("...ia,...ib->...ab", G, G) + 1e-6 * np.eye(2); b = np.einsum("...ia,...i->...a", G, z)
        return (b * np.linalg.solve(M, b[..., None])[..., 0]).sum(-1)
    okp = ok2 & np.roll(ok2, 1, 0); P2 = np.roll(G2, 1, 0); tot = (z2 ** 2).sum(-1)[okp].sum()
    one = [share(z2, G)[okp].sum() / tot for G in (G2, P2)]
    bs = [np.flatnonzero((hh >= lo) & (hh < hi)) for lo, hi in ((0, 2000), (2000, 8000), (8000, 13000), (13000, 19000))]
    four = [sum(share(z2, G, b)[okp].sum() for b in bs) / tot for G in (G2, P2)]
    print(f"\nlead {24 * (li + 1)} h  (a) share explained, one displacement {one[0]:.3f} placebo {one[1]:.3f} | four layers {four[0]:.3f} placebo {four[1]:.3f}")
    # (b)
    RA = np.corrcoef(z1[ok1].T) * .995 + .005 * np.eye(n)
    RB = np.stack([np.corrcoef(z1[:, zone == q][ok1[:, zone == q]].T) for q in range(5)]) * .95 + .05 * RA
    rng = np.random.default_rng(0); I = np.argwhere(ok1); I = I[rng.choice(len(I), 3000, replace=False)]
    zz, gg, zo = z1[I[:, 0], I[:, 1]], G1[I[:, 0], I[:, 1]], zone[I[:, 1]]

    def flow(R0, G, lam, L): return corr(R0 + lam * np.einsum("nia,nja->nij", G, G) * np.exp(-dz / L))
    best = min((nll(flow(RB[zo], gg, lam, L), zz).mean(), lam, L) for lam in (0, .01, .03, .1, .3) for L in (3e3, 1e4, 1e6))
    print("   fit 2021: NLL gain per profile", round(float(nll(RB[zo], zz).mean() - best[0]), 3), "lam", best[1], "H", best[2])
    N = {q: np.full(ok2.shape, np.nan) for q in "ABFP"}; C = {q: np.full((*ok2.shape, len(O)), np.nan) for q in "ABFP"}
    sd2 = s2[:, k] * s
    for t in range(len(z2)):
        i = np.flatnonzero(ok2[t] & ok2[t - 1]); zt = z2[t, i]; D = O[None] * sd2[t, i][:, None]; e = (D * zt[:, None]).sum(-1)
        for q, R in (("A", np.broadcast_to(RA, (len(i), n, n))), ("B", RB[zone[i]]), ("F", flow(RB[zone[i]], G2[t, i], *best[1:])), ("P", flow(RB[zone[i]], G2[t - 1, i], *best[1:]))):
            N[q][t, i] = nll(R, zt); C[q][t, i] = crps(e, np.sqrt(np.einsum("poi,pij,poj->po", D, R, D)))
    f = lambda x: f"{100 * (x[0] - 1):+.2f} [{100 * (x[1] - 1):+.2f}, {100 * (x[2] - 1):+.2f}]"
    print("   2022 NLL per profile: B-A %.3f, F-B %.3f, placebo-B %.3f" % tuple(np.nanmean(N[a] - N[b]) for a, b in (("B", "A"), ("F", "B"), ("P", "B"))))
    for o, nm in enumerate(names):
        print(f"   {nm:14s} CRPS % zone vs fixed {f(boot(C['B'][..., o], C['A'][..., o]))}  flow vs zone {f(boot(C['F'][..., o], C['B'][..., o]))}")
    print("   all outcomes: zone vs fixed", f(boot((C["B"] / np.nanmean(C["A"], (0, 1))), (C["A"] / np.nanmean(C["A"], (0, 1))))), " flow vs zone", f(boot((C["F"] / np.nanmean(C["A"], (0, 1))), (C["B"] / np.nanmean(C["A"], (0, 1))))), flush=True)
