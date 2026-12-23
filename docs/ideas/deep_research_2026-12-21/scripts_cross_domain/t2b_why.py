"""Why can a classifier tell truth from member by its vertical steps? Compare step size, by layer, truth vs members."""
from common import *
np.set_printoptions(linewidth=220, precision=2, suppress=True)
ct, y0 = bench("dev_truth"); o = {k: i for i, k in enumerate(ct)}
print("H", H.astype(int))
for name in ("lr4nf4k_msw3a", "gxs_lr4nf4k_s100"):
    c, x = bench(name); ix = np.array([o[k] for k in c]); print("==", name, x["u"].shape)
    for v in "uvT":
        y = y0[v][ix]; ok = np.isfinite(y).all(1); X, Y = x[v][ok], y[ok]
        dX, dY = np.diff(X, axis=-1), np.diff(Y, axis=-1)
        a = dX - dX.mean(1, keepdims=True); b = dY - dX.mean(1)
        print(v, len(Y), "step rms err/spread ", np.sqrt((b**2).mean(0) / (a**2).mean((0, 1)) / 1.01))
        q = np.median(np.abs(b), 0) / np.median(np.abs(a), (0, 1)); print("   median |step dev| ratio", q)
        print("   rank-hist outer 2% ", ((dY[:, None] > dX).mean(1) < .01).mean(0) + ((dY[:, None] > dX).mean(1) > .99).mean(0))
        c2 = lambda d: (d[..., 1:] * d[..., :-1]).mean(tuple(range(d.ndim - 1))) / np.sqrt((d[..., 1:]**2).mean(tuple(range(d.ndim - 1))) * (d[..., :-1]**2).mean(tuple(range(d.ndim - 1))))
        print("   adj-step corr truth ", c2(b)); print("   adj-step corr member", c2(a))
        r = lambda d: np.log((d**2).mean(-1)); R = r(b)[:, None]; A_ = r(a); print("   roughness (log mean sq step): truth rank mean %.3f  sd of log-roughness truth %.2f member %.2f within-case" % ((R > A_).mean(), (R[:, 0] - A_.mean(1)).std(), (A_ - A_.mean(1, keepdims=True)).std()))
