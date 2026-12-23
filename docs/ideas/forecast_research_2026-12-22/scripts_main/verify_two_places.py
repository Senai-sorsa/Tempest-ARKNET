"""Independent check of F1 in task_design.md: does a distance-dependent tie between places beat one shared seed and two separate seeds?
No random members: the difference between two places is Gaussian, sd^2 = si^2 + sj^2 - 2 rho si sj, scored with the exact CRPS. Outcomes: 0-12 km mean of u, v, T
(layer sd from the served copula of the lead bin) and the single heights 0-12 km. rho per lead x distance fitted on 2021 (correlation of the standardised layer error);
rivals: same seed (rho 1), separate seeds (rho 0), and one rho for every lead and distance ('fixed').
The interval resamples valid times AND places (a pair counts by the product of its two places' weights), which the first report did not.
RULE (before the run): confirmed when at 150-300 km, on days 5 and 10, the tie beats BOTH seeds by >= 5 % with the interval below 0 for at least 2 of the layer means u, v, T.
'fixed' is report only: if it is within 1 % of the tie, the simpler version is enough."""
import numpy as np
import fclib as F
from tempest.output.global_forecast import GlobalForecast
C = np.asarray(GlobalForecast("models/global/modeF_v2_full").C); H = np.asarray(F.HEIGHTS); low = np.flatnonzero(H <= 12000)
LI = {0: 1, 4: 2, 9: 3}; EDGE = [0, 150, 300, 600]; V = ("u", "v", "T"); w = np.gradient(H.astype(float))[low]; w /= w.sum()
S = {}
for y in (2021, 2022):
    P = []
    for m in range(1, 13):
        d = F.load(y, [m]); lat, lon = np.radians(d["lat"]), np.radians(d["lon"])
        P.append([np.stack([(d["err"] + d["mu"])[:, l][..., :132] for l in LI], 1), np.stack([d["sd"][:, l][..., :132] for l in LI], 1)])
    S[y] = [np.concatenate(c) for c in zip(*P)]
x = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1); g = 6371 * np.arccos(np.clip(x @ x.T, -1, 1))
I, J = np.triu_indices(len(lat), 1); q = g[I, J] < 600; I, J = I[q], J[q]; B = np.digitize(g[I, J], EDGE) - 1


def layer(y, k, bn):
    r, s = S[y][0][:, k], S[y][1][:, k]; R, D = [], []
    for v in V:
        j = np.arange(176)[F.VAR[v]][low]; K = C[bn][np.ix_(j, j)]; a = s[..., j] * w
        R.append((r[..., j] * w).sum(-1)); D.append(np.sqrt(np.einsum("tpi,ij,tpj->tp", a, K, a)))
    return np.stack(R, -1), np.stack(D, -1)


L = {(y, k): layer(y, k, bn) for y in S for k, bn in enumerate(LI.values())}
rho = np.zeros((3, 3, 3)); n0, d0 = 0, 0
for k in range(3):
    z = L[2021, k][0] / L[2021, k][1]
    for b in range(3):
        a, c = z[:, I[B == b]], z[:, J[B == b]]; ok = np.isfinite(a) & np.isfinite(c); a, c = np.where(ok, a, 0), np.where(ok, c, 0)
        nu, de = (a * c).sum((0, 1)), .5 * (a ** 2 + c ** 2).sum((0, 1)); rho[k, b] = nu / de; n0 += nu.sum(); d0 += de.sum()
fixed = n0 / d0; print("tie from 2021 (lead x distance, mean over u v T)\n", rho.mean(-1).round(2), "\nfixed", round(fixed, 2))
rng = np.random.default_rng(0); nt = len(S[2022][0]); WT = rng.multinomial(nt, np.full(nt, 1 / nt), 400).astype(float); WP = rng.multinomial(400, np.full(400, 1 / 400), 400).astype(float)


def rows(r, s, k, b):
    """CRPS sums per (time, pair) for the four ties"""
    p = B == b; i, j = I[p], J[p]; e = r[:, j] - r[:, i]; si, sj = s[:, i], s[:, j]
    rh = rho[k, b] if r.shape[-1] == 3 else np.repeat(rho[k, b], len(low)); out = {}
    for n, h in (("tie", rh), ("same", .9999), ("separate", 0.), ("fixed", fixed)):
        out[n] = F.crps(e, np.sqrt(np.maximum(si ** 2 + sj ** 2 - 2 * h * si * sj, 1e-8)))
    return out, i, j


def ratio(a, c, i, j):
    ok = np.isfinite(a) & np.isfinite(c); a, c = np.where(ok, a, 0), np.where(ok, c, 0); pw = WP[:, i] * WP[:, j]
    f = lambda m: np.einsum("bt,tp,bp->b", WT, m, pw, optimize=True)
    return "{:+6.1f} [{:+.1f},{:+.1f}]".format(100 * a.sum() / c.sum() - 100, *(100 * np.quantile(f(a) / f(c), [.025, .975]) - 100))


for k, l in enumerate(LI):
    for b in range(3):
        o, i, j = rows(*L[2022, k], k, b); print(f"\nday {l + 1} {EDGE[b]}-{EDGE[b + 1]} km, {len(i)} pairs, {len(np.unique(np.r_[i, j]))} places")
        for v in range(3): print(f"  layer mean {V[v]}  tie against", " | ".join(f"{n} {ratio(o['tie'][..., v], o[n][..., v], i, j)}" for n in ("same", "separate", "fixed")), flush=True)
        jj = np.r_[low, 44 + low, 88 + low]; o, i, j = rows(S[2022][0][:, k][..., jj], S[2022][1][:, k][..., jj], k, b); m = len(low)
        for v in range(3): print(f"  each height {V[v]} tie against", " | ".join(f"{n} {ratio(np.nansum(o['tie'][..., v*m:(v+1)*m], -1), np.nansum(o[n][..., v*m:(v+1)*m], -1), i, j)}" for n in ("same", "separate", "fixed")), flush=True)
