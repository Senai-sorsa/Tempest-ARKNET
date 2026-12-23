"""Lapse limit drawn from real balloons instead of one hard 9.8 K/km. The hard cap piles members up at the limit (w3). For a member with lapse g and an own limit L, share(min(g,L) > x) = Pm(x) PL(x); so PL(x) = Pb(x) / Pm(x) (at most 1) gives the balloons' tail Pb by construction.
Third argument kN: N passes (k = 5; N chosen on 2019-21).
Ending f: one more fit without hand-back at the end.
One random number per member for all heights; tables per belt (0-23.5, 23.5-50, 50-90) and height band, balloons from the bank (2010 up to the limit year), member tails from the members alone. Then the recipe's own order-keeping fit with these limits (above 1 km; below as it is).
Usage: <b5|dev> <bank>. b5 (2019-21) first; dev (2022-23) once, only if b5 passes.
Rule set before the first run: (1) share of layers steeper than 9.0 and 9.5 K/km in 2-4, 4-8, 8-12, 12-18 km: the summed |log ratio| to the balloons at least halved, and no single one worse; (2) T by height band, 1 km T steps, ln p 2-5 and 10-18 km, density 5-15 km, T energy, u-v-T energy: none worse by > .1 % with range above 0.
First b5 run: (1) passes, (2) fails (T 12-18 km +.30 %, single heights get narrower). One repair, third argument k: after each fit every height gets its old values back in the new rank order, fit and hand-back repeated 5 times, ending with the hand-back (single heights unchanged by construction)."""
import sys, os; F_ = os.path.dirname(os.path.abspath(__file__)); arg = sys.argv[1:3]; A3 = (sys.argv[3:] or ["k0"])[0]; FIN = A3.endswith("f"); KEEP = int(A3[1:].rstrip("f") or 5); sys.argv = [sys.argv[0], *arg, "e8c"]
src = open(os.path.join(F_, "w2_layer_links.py"), encoding="utf8").read()
a, b = src.split("C = {}\n"); b = "sq = lambda" + b.split("sq = lambda", 1)[1]; exec(a + b.split("for a in arms.split")[0])
from scipy.optimize import isotonic_regression
bnd = [(1000, 2000), (2000, 4000), (4000, 8000), (8000, 12000), (12000, 18000)]; lo = H[:-1]; gr = np.arange(6., 9.81, .1); rng = np.random.default_rng(11); U = rng.random(X.shape[:2]); Z = X.copy(); G = -g(X[:, :, 2].astype(float))
bk = (B["year"] >= 2010) & (B["year"] <= lim)
L = np.full((*X.shape[:2], 43), 9.8); L[..., lo < 1000] = 10.5
for l, h in BL:
    m = np.flatnonzero((al >= l) & (al < h)); q = bk & (abs(B["lat"]) >= l) & (abs(B["lat"]) < h); Gb = -g(B["obs"][q][:, 2].astype(float))
    for p, r in bnd:
        k = np.flatnonzero((lo >= p) & (lo < r)); Pm = np.array([(G[m][..., k] > v).mean() for v in gr]); Pb = np.array([(Gb[:, k] > v).mean() for v in gr]); PL = np.minimum.accumulate(np.minimum(1, Pb / np.maximum(Pm, 1e-6))); PL[-1] = 0
        v = np.interp(U[m], PL[::-1] + np.arange(len(gr)) * 1e-9, gr[::-1]); L[np.ix_(m, np.arange(X.shape[1]), k)] = v[..., None]
        print(f"belt {l}-{h} {p}-{r} m: share of members kept below 8 / 9 / 9.5 K/km", np.round([1 - np.interp(t, gr, PL) for t in (8, 9, 9.5)], 2).tolist())
j = H >= 300; zz = H[j]; ww = np.gradient(zz); cl = np.concatenate([np.zeros((*X.shape[:2], 1)), np.cumsum(L[..., lo >= 300] * 1e-3 * np.diff(zz), -1)], -1); T2 = X[:, :, 2].astype(float); lev = np.arange(44)
for rep in range((KEEP or 1) + FIN):
    S = T2[..., j] + cl; n = 0
    for i, m in zip(*np.where((np.diff(S, axis=-1) < -1e-9).any(-1))): S[i, m] = isotonic_regression(S[i, m], weights=ww).x; n += 1
    T2 = T2.copy(); T2[..., j] = S - cl
    if rep < KEEP: T2 = np.stack([SS.shuffle(X[i, :, 2], T2[i].astype(np.float32), lev) for i in range(len(X))]).astype(float)
Z[:, :, 2] = T2; d = Z[:, :, 2] - X[:, :, 2]; print(f"members touched {n / d.shape[0] / d.shape[1]:.2f}, mean |change| {abs(d).mean():.3f} K, 99 % {np.quantile(abs(d), .99):.2f} K")
s0 = s1 = 0; worse = []
for p, r in bnd[1:]:
    k = (lo >= p) & (lo < r)
    for t in (9., 9.5): o, w, y_ = (1e3 * (-g(Q)[..., k] > t).mean() for Q in (X[:, :, 2].astype(float), Z[:, :, 2].astype(float), Y[:, 2])); A, D = abs(np.log(o / y_)), abs(np.log(w / y_)); s0 += A; s1 += D; worse += [(p, t)] * int(D > A); print(f"  {p}-{r} m steeper than {t}: before {o:.1f} after {w:.1f} balloons {y_:.1f} per 1000")
print(f"rule 1: summed |log ratio| {s0:.2f} -> {s1:.2f}, worse cells {worse}"); show("before", X); show("after", Z); r1 = score(Z)
for k in r1: P, Q = (np.array([v[k][st == s_].sum() for s_ in us]) for v in (r1, b0)); w = 100 * (P[bt].sum(1) / Q[bt].sum(1) - 1); print(f"   {k:26s}{100 * (P.sum() / Q.sum() - 1):+6.2f} % [{np.quantile(w, .025):+.2f},{np.quantile(w, .975):+.2f}]")
