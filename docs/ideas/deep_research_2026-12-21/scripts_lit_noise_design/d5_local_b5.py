"""D5: are large steps local in height (truth) or profile-wide (members)? Steps standardised by the case's own member mean and sd. b5, CPU."""
import sys
import numpy as np
R = "data/kit/rebuild/"; nm = sys.argv[1]; t, m = np.load(R + "b5_truth.npz"), np.load(R + nm + ".npz")
rng = np.random.default_rng(0); N, M = 1538, 100
Z = {}
for v in "uvT":
    X = np.diff(m[v][:, :, :39].astype(np.float32)); y = np.diff(t[v][:, :39].astype(np.float32)); s, q = X.sum(1), (X**2).sum(1)
    def z(x, d=None):
        o = 0 if d is None else X[np.arange(N), d]; k = M - (d is not None)
        mu = (s - o) / k; return (x - mu) / np.sqrt(((q - o**2) / k - mu**2) * k / (k - 1))
    Z[v] = [z(y)] + [z(X[np.arange(N), d], d) for d in (rng.integers(0, M, N) for _ in range(20))]
ok = np.all([np.isfinite(a).all(1) for v in Z for a in Z[v]], 0); print(nm, "cases", ok.sum())
f = lambda g: (lambda a: f"truth {a[0]:6.3f} memb {np.median(a[1:]):6.3f} [{min(a[1:]):.3f},{max(a[1:]):.3f}]")([g(k) for k in range(21)])
C = lambda a, b: np.mean([np.corrcoef(a[:, i], b[:, i])[0, 1] for i in range(a.shape[1])])
for v in "uvT":
    g = [a[ok] for a in Z[v]]
    print(v, "step var        ", f(lambda k: g[k].var(0).mean())); print(v, "step ex.kurt    ", f(lambda k: np.median((g[k]**4).mean(0) / (g[k]**2).mean(0)**2 - 3)))
    r = [np.minimum(np.abs(a), 4) for a in g]
    for L in (1, 2, 4, 8, 16):
        print(v, f"lag {L:2d} corr z   ", f(lambda k: C(g[k][:, L:], g[k][:, :-L])), "| corr |z|", f(lambda k: C(r[k][:, L:], r[k][:, :-L])))
    big = [np.abs(a) > 2.5 for a in g]; print(v, "P(|z|>2.5)", f(lambda k: big[k].mean()), "| mean no. of other big steps given one:", f(lambda k: (big[k].sum(1)**2).sum() / big[k].sum() - 1))
for a, b in ("uv", "uT", "vT"):
    print(a + b, "same-step corr |z|", f(lambda k: C(np.minimum(np.abs(Z[a][k][ok]), 4), np.minimum(np.abs(Z[b][k][ok]), 4))))
