"""Compare the t3 arms on 2022-23 with station bootstrap (1000)."""
import sys, numpy as np
D = lambda n: dict(np.load(f"{sys.argv[1]}/t3_{n}.npz")); s = sys.argv[2]; A = D("A" + s); rng = np.random.default_rng(0); u, si = np.unique(A["st"], return_inverse=True); la = abs(A["lat"]); r = rng.integers(0, len(u), (1000, len(u)))
def cmp(x, y, m):
    ok = np.isfinite(x) & np.isfinite(y) & m[:, None]; sc = np.nansum(np.where(ok, y, 0), 0) / ok.sum(0); p = np.bincount(si, (np.where(ok, x, 0) / sc).sum(1), len(u)); q = np.bincount(si, (np.where(ok, y, 0) / sc).sum(1), len(u)); g = p[r].sum(1) / q[r].sum(1); return "%+.2f [%+.2f, %+.2f]" % tuple(100 * (np.r_[p.sum() / q.sum(), np.quantile(g, (.025, .975))] - 1))
for n in sys.argv[3:]:
    B = D(n + s)
    for nm, m in (("all stations", la >= 0), ("near test sites, unseen", ~A["far"]), ("<25", la < 25), ("25-50", (la >= 25) & (la < 50)), (">50", la >= 50)):
        print(n + s, f"{nm:24s} u,v levels", cmp(B["a"][:, :28], A["a"][:, :28], m), "| T levels", cmp(B["a"][:, 28:], A["a"][:, 28:], m), "| wind steps", cmp(B["b"][:, :22], A["b"][:, :22], m), "| T steps", cmp(B["b"][:, 22:], A["b"][:, 22:], m))
