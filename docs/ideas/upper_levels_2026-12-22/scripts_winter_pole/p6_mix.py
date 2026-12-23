"""T5 (ideas 8, 19), mode C, no live data at all: members inside OR outside the vortex instead of one wide bell.
Written before the run. States = two groups of the season's T, u errors at 36-76 km (k-means on the 4 leading shapes, fit winters only, per hemisphere, winter pole rows). Chance of a state from the member's OWN 18-34 km column + season (logistic).
Draw = mixture over the two states (each its own mean and spread per level, own corrector shared). Against: the same corrector with one bell, spread per latitude third.
Scores: CRPS per level (T: MLS and SABER; u: MERRA-2 on all rows and balance wind on MLS rows) and the joint score of the pair (T at 40 km, T at 70 km) and (u 40, u 60) as energy score by 60 draws.
PASS: CRPS >= 2 % better at 36-70 km on T of both satellites, or joint score >= 5 % better on one pair, winter interval below 0. KILL: < 1 % on all. Usage: p6_mix.py WP
First run (p6_mix_void.log) was void: MERRA-2 u is empty at 74-76 km for most rows, so 1 % of the rows were left; now the 72 km error of u stands in at 74 and 76 km. Rule unchanged."""
from p3_ceiling import *
from math import pi
from scipy.special import ndtr
def A_(m, s): z = m / s; return m * (2 * ndtr(z) - 1) + 2 * s * np.exp(-z * z / 2) / (2 * pi) ** .5
def crps_mix(y, m, s, p):
    """two bells: y (n, k); m, s (2, n, k); p (n,) chance of state 1"""
    w = np.stack([1 - p, p])[:, :, None]; a = sum(w[i] * A_(y - m[i], s[i]) for i in (0, 1)); b = sum(w[i] * w[j] * A_(m[i] - m[j], np.sqrt(s[i] ** 2 + s[j] ** 2)) for i in (0, 1) for j in (0, 1)); return a - .5 * b
def logit(F, y, l=3.0):
    b = np.zeros(F.shape[1])
    for _ in range(12):
        p = 1 / (1 + np.exp(-F @ b)); W = p * (1 - p) + 1e-4; b = b + np.linalg.solve(F.T @ (F * W[:, None]) + l * np.eye(len(b)), F.T @ (y - p) - l * b)
    return b
X0 = np.c_[M["own"], M["sea"]]; R = np.random.default_rng(5)
for kd, sat in ((0, "MLS"), (1, "SABER")):
    Y = np.c_[M["eT"], M["mu_u"]]; Y[:, 40:] = Y[:, 39:40]; ok = (M["kind"] == kd) & np.isfinite(Y).all(1); q = ok & pole; P, _ = fitpred(X0, np.where(np.isfinite(Y), Y, 0), ok); E_ = Y - P; cg = np.full(Y.shape, np.nan); cm = cg.copy(); es = np.full((len(Y), 2, 2), np.nan); sep = []
    for h in (False, True):
        fit = q & ~dev & (S == h); m0, s0 = X0[fit].mean(0), X0[fit].std(0) + 1e-6; F = np.c_[np.ones(len(X0)), (X0 - m0) / s0]
        for w in list(np.unique(win[fit])) + ["dev"]:
            tr = np.flatnonzero(fit & (win != w)) if w != "dev" else np.flatnonzero(fit); te = np.flatnonzero(q & (S == h) & (win == w)) if w != "dev" else np.flatnonzero(q & dev & (S == h))
            if not len(te): continue
            sc = E_[tr].std(0); U = np.linalg.svd(E_[tr][::3] / sc, full_matrices=False)[2][:4]; a = E_[tr] / sc @ U.T; c = a[a[:, 0].argsort()[[len(a) // 4, 3 * len(a) // 4]]]
            for _ in range(30): g = ((a[:, None] - c[None]) ** 2).sum(-1).argmin(1); c = np.stack([a[g == i].mean(0) for i in (0, 1)])
            b = logit(F[tr], g.astype(float)); ptr, p = 1 / (1 + np.exp(-F[tr] @ b)), 1 / (1 + np.exp(-F[te] @ b)); sep.append(np.std(p) / max(np.sqrt(p.mean() * (1 - p.mean())), 1e-3))
            mm = np.stack([E_[tr][g == i].mean(0) for i in (0, 1)]); ss = np.stack([E_[tr][g == i].std(0) for i in (0, 1)]); s1 = E_[tr].std(0); e = E_[te]
            cg[te] = crps_g(e, 0, s1); cm[te] = crps_mix(e, np.repeat(mm[:, None], len(te), 1), np.repeat(ss[:, None], len(te), 1), p)
            C1 = np.cov(E_[tr].T); C2 = [np.cov(E_[tr][g == i].T) for i in (0, 1)]
            for r, ij in enumerate(((2, 17), (23, 33))):
                ij = list(ij); sc2 = s1[ij]; N = 60; ch = lambda C: np.linalg.cholesky(C[np.ix_(ij, ij)]); z = R.standard_normal((len(te), N, 2)); d1 = z @ ch(C1).T; st = R.random((len(te), N)) < p[:, None]
                d2 = np.where(st[..., None], mm[1][ij] + z @ ch(C2[1]).T, mm[0][ij] + z @ ch(C2[0]).T)
                for v, dd in enumerate((d1, d2)): x = dd / sc2; t = e[:, ij] / sc2; es[te, r, v] = np.linalg.norm(x - t[:, None], axis=-1).mean(1) - .5 * np.linalg.norm(x - np.roll(x, 1, 1), axis=-1).mean(1)
    f = q & ~dev; print(f"\n{sat}: rows {f.sum()} winters {len(np.unique(win[f]))}; how well the own column tells the state (0 none, 1 perfect): {np.mean(sep):.2f}")
    for nm, o in (("T", 0), ("u (MERRA-2)", 21)):
        K0 = np.flatnonzero(Q) + o; print(f"  {nm}: two bells vs one, 36-70 km %+.2f [%.2f, %.2f]" % boot(cm[f][:, K0].mean(1), cg[f][:, K0].mean(1), win[f]), "| bands", " ".join("%+.1f" % (100 * (cm[f][:, np.flatnonzero(K) + o].mean() / cg[f][:, np.flatnonzero(K) + o].mean() - 1)) for K in B), "| DEV %+.2f" % (100 * (cm[q & dev][:, K0].mean() / cg[q & dev][:, K0].mean() - 1)))
    for r, nm in enumerate(("T 40 + T 70 km", "u 40 + u 60 km")): print(f"  joint {nm}: %+.2f [%.2f, %.2f]" % boot(es[f, r, 1], es[f, r, 0], win[f]))
