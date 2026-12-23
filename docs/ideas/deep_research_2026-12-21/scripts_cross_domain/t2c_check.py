"""Are the T2b step statistics real? Compare member files directly, robustly, and per seed."""
from common import *
np.set_printoptions(linewidth=230, precision=2, suppress=True)
ref = "lr4nf4k_msw3a"; c0, a = bench(ref); ct, y0 = bench("dev_truth"); o = {k: i for i, k in enumerate(ct)}; Y = {v: y0[v][np.array([o[k] for k in c0])] for v in "uvT"}
sel = [0, 5, 10, 20, 25, 28, 30, 33, 36, 38, 39, 40, 41, 43]; print("levels", H[sel].astype(int))
for n in ("gxs_lr4nf4k_s100", "gxs_lr4nf4k_s200", "gxs_lr4nf4k_s300"):
    c, b = bench(n); assert (c == c0).all()
    for v in "uvT":
        d = a[v] - b[v]; print(n, v, "same-slot rms diff / member sd", (np.sqrt((d**2).mean((0, 1))) / a[v].std(1).mean(0))[sel], " exact equal %.3f" % (d == 0).mean(),
              " sorted diff", (np.sqrt(((np.sort(a[v], 1) - np.sort(b[v], 1))**2).mean((0, 1))) / a[v].std(1).mean(0))[sel])
        s = np.diff(b[v], axis=-1); s = s - s.mean(1, keepdims=True); print("     step kurt", ((s**4).mean((0, 1)) / (s**2).mean((0, 1))**2)[[0, 5, 10, 20, 28, 33, 36, 37, 38, 39, 40, 42]],
              " per-case sd of step (median over cases)", np.median(s.std(1), 0)[[0, 5, 10, 20, 28, 33, 36, 37, 38, 39, 40, 42]])
for v in "uvT":
    y = Y[v]; ok = np.isfinite(y).all(1); e = np.diff(y[ok], axis=-1); e = e - np.diff(a[v][ok], axis=-1).mean(1); print("truth step", v, "kurt", ((e**4).mean(0) / (e**2).mean(0)**2)[[0, 5, 10, 20, 28, 33, 36, 37, 38, 39, 40, 42]])
