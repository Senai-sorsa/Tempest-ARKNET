"""P3. Kill check of P1 on places and normals that P1 did not use, plus the dull rival that P1 lacked for the CRPS.
Base places: the eligible ones that were NOT base places in P1. The distance law is fitted on 2021 pairs that contain no place of the scored groups. New random numbers, 200 members.
Arms: same (identical normals), ind, joint (distance law), const (DULL: one correlation per lead bin for every pair, mean 2021 z correlation of the group pairs), all with the served mean, sd, height copula.
Scores 2022: CRPS of the strongest wind 0-12 km at the worst and the best of 3 sites, and energy score of the three winds together; also the difference (worst - best), which marginal faults touch less.
RULE (before the run): P1's finding stands if at d7+10 the best-of-3 CRPS of joint falls >= 3 % against BOTH same and ind with CI < 0. It is a breakthrough only at >= 5 % v same with the CI upper end below -4.
The distance law is worth its place only if joint beats const by >= 1 % (CI < 0) in one of the scores at d5 or d7+10; else one number per lead bin is enough.
One variant."""
import numpy as np
from scipy.optimize import curve_fit
from fclib import load, HEIGHTS
H = np.asarray(HEIGHTS, float); k12 = np.flatnonzero(H <= 12000); nk = len(k12); col = np.r_[k12, 44 + k12]; mid = np.flatnonzero((H >= 3000) & (H <= 12000))[::4]; zc = np.r_[mid, 44 + mid]
N, LD, BN = 200, [0, 2, 4, 6, 9], np.array([1, 1, 1, 2, 2, 2, 3, 3, 3, 3]); ARM = ("same", "ind", "joint", "const")
C = np.load("models/global/modeF_v2_full/tables.npz")["C"].astype(float); CH = {b: np.linalg.cholesky(C[b][np.ix_(col, col)] + 1e-5 * np.eye(2 * nk)).astype("f4") for b in (1, 2, 3)}
c = load(2021, [1]); ok = np.isfinite(c["mu"]).all((0, 1, 3)); la, lo = np.radians(c["lat"]), np.radians(c["lon"])
D = 2 * 6371 * np.arcsin(np.sqrt(np.clip(np.sin((la[:, None] - la) / 2) ** 2 + np.cos(la)[:, None] * np.cos(la) * np.sin((lo[:, None] - lo) / 2) ** 2, 0, 1))); D[~ok] = 9e9; D[:, ~ok] = 9e9; D[range(400), range(400)] = 0
nb = np.argsort(D, 1)[:, :5]; el = np.flatnonzero(ok & (np.take_along_axis(D, nb, 1)[:, -1] < 1500)); used = el[np.linspace(0, len(el) - 1, min(120, len(el))).astype(int)]
new = np.setdiff1d(el, used); new = new[np.linspace(0, len(new) - 1, min(80, len(new))).astype(int)]; G = nb[new, :3]; ing = np.isin(np.arange(400), G)
print("eligible", len(el), "new base places", len(new), "places in groups", ing.sum())
i, j = np.triu_indices(400, 1); q = (D[i, j] < 3000) & ~(ing[i] | ing[j]); i, j = i[q], j[q]; dd = D[i, j]; bi = np.digitize(dd, [150, 300, 450, 600, 800, 1000, 1300, 1600, 2000, 2500]); print("pairs for the law", len(i), np.bincount(bi))
gp = [(G[:, a], G[:, b]) for a, b in ((0, 1), (0, 2), (1, 2))]; S = {b: np.zeros((2, 11)) for b in (1, 2, 3)}; K0 = {b: np.zeros(2) for b in (1, 2, 3)}
for m in range(1, 13):
    d = load(2021, [m]); z = (d["err"][..., zc] + d["mu"][..., zc]) / d["sd"][..., zc]
    for l in range(10):
        x, y = z[:, l][:, i], z[:, l][:, j]; f = lambda v: np.bincount(bi, np.nan_to_num(v).sum((0, 2)), 11); S[BN[l]] += [f(x * y), f((x * x + y * y) / 2)]
        for a, b in gp: x, y = z[:, l][:, a], z[:, l][:, b]; K0[BN[l]] += [np.nansum(x * y), np.nansum(x * x + y * y) / 2]
law = lambda d, c, a, p: c * np.exp(-(d / a) ** p); L = {}
for b in (1, 2, 3):
    g = S[b][1] > 0; x = np.array([dd[bi == t].mean() if g[t] else 0 for t in range(11)])[g]; p, _ = curve_fit(law, x, (S[b][0][g] / S[b][1][g]), p0=(.9, 500, 1), bounds=([.1, 50, .5], [1, 5000, 2])); r0 = K0[b][0] / K0[b][1]
    M = law(D[G[:, :, None], G[:, None]], *p); M[:, range(3), range(3)] = 1; w, v = np.linalg.eigh(M); A = v * np.sqrt(np.clip(w, 1e-4, None))[:, None]; A /= np.sqrt((A ** 2).sum(-1, keepdims=True))
    L[b] = {"joint": A.astype("f4"), "const": np.broadcast_to(np.linalg.cholesky(np.full((3, 3), r0) + (1 - r0) * np.eye(3)), A.shape).astype("f4")}; print("bin", b, "law c a p", p.round(2), "one number", round(r0, 3))
def crps(x, y): s = np.sort(x, -1); return np.abs(x - y[..., None]).mean(-1) - (s * (2 * np.arange(1, N + 1) - N - 1)).sum(-1) / (N * (N - 1))
def energy(x, y): return np.sqrt(((x - y[..., None]) ** 2).sum(1)).mean(-1) - .5 * np.sqrt(((x - np.roll(x, 1, -1)) ** 2).sum(1)).mean(-1)
F = {"worst": lambda x: x.max(1), "best": lambda x: x.min(1), "worst-best": lambda x: x.max(1) - x.min(1)}; Z = {}
for m in range(1, 13):
    d = load(2022, [m]); rng = np.random.default_rng(777 + m)
    for l in LD:
        b = BN[l]
        for t in range(len(d["valid"])):
            o = d["obs"][t][G][..., col]; mean = o + (d["err"][t, l] + d["mu"][t, l])[G][..., col]; sd = d["sd"][t, l][G][..., col]; g = np.isfinite(mean + sd).all((1, 2)); tr = np.hypot(o[..., :nk], o[..., nk:]).max(-1)
            e = rng.standard_normal((len(G), 3, N, 2 * nk), dtype="f4") @ CH[b].T
            for a in ARM:
                z = np.repeat(e[:, :1], 3, 1) if a == "same" else e if a == "ind" else np.einsum("gij,gjnk->gink", L[b][a], e, optimize=True)
                x = mean[:, :, None] + sd[:, :, None] * z; x = np.hypot(x[..., :nk], x[..., nk:]).max(-1)
                for k, f in F.items(): Z.setdefault((l, k, a), []).append((crps(f(x), f(tr))[g].sum(), g.sum()))
                Z.setdefault((l, "energy", a), []).append((energy(x, tr)[g].sum(), g.sum()))
J = np.random.default_rng(1)
for gn, ls in (("d1", [0]), ("d3", [2]), ("d5", [4]), ("d7+10", [6, 9])):
    for k in (*F, "energy"):
        T = {a: sum(np.array(Z[l, k, a])[:, 0] for l in ls) for a in ARM}; n = sum(np.array(Z[l, k, "ind"])[:, 1] for l in ls); jj = J.integers(0, len(n), (1000, len(n))); s = f"{gn:6s}{k:11s} joint {T['joint'].sum() / n.sum():.3f}"
        for a in ("same", "ind", "const"): s += " | v %s %+.1f [%+.1f, %+.1f]" % (a, 100 * (T["joint"].sum() / T[a].sum() - 1), *np.quantile(100 * (T["joint"][jj].sum(1) / T[a][jj].sum(1) - 1), [.025, .975]))
        print(s + " | const v same %+.1f" % (100 * (T["const"].sum() / T["same"].sum() - 1)))
