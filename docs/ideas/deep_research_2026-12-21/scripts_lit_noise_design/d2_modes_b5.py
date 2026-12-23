"""D2: standardised deviation z by vertical DCT mode (index space) per variable, truth against pseudo-truth members. b5 set, CPU.
Also: common amplitude across variables, and tail co-exceedance between bands."""
import sys
import numpy as np
from scipy.fft import dct
R = "data/kit/rebuild/"
nm = sys.argv[1] if len(sys.argv) > 1 else "b5_gxs_lr4nf4k_s100"
t, m = np.load(R + "b5_truth.npz"), np.load(R + nm + ".npz")
rng = np.random.default_rng(0)
Xs, ys = [], []
top = 38                                   # keep levels under the common top so that no case is lost to a burst balloon
for v in "uvT":
    Xs.append(m[v][:, :, :top].astype(np.float32)); ys.append(t[v][:, :top].astype(np.float32))
ok = np.all([np.isfinite(y).all(1) for y in ys], 0) & np.all([np.isfinite(x).all((1, 2)) for x in Xs], 0)
print(nm, "cases", ok.sum(), "top level idx", top)
n, M = len(ok), 100


def dev(x, X, d):
    keep = X.sum(1) - X[np.arange(n), d]; mu = keep / (M - 1)
    var = ((X**2).sum(1) - X[np.arange(n), d]**2) / (M - 1) - mu**2
    return ((x - mu) / np.sqrt(var * (M - 1) / (M - 2)))[ok]


draws = [rng.integers(0, M, n) for _ in range(30)]
kur = lambda a: ((a - a.mean(0))**4).mean(0) / a.var(0)**2 - 3
amp_t, amp_m = [], []
bins = [(0, 1), (1, 2), (2, 4), (4, 8), (8, 16), (16, 38)]
for vi, v in enumerate("uvT"):
    ct = dct(dev(ys[vi], Xs[vi], draws[0]), norm="ortho", axis=1)
    cm = [dct(dev(Xs[vi][np.arange(n), d], Xs[vi], d), norm="ortho", axis=1) for d in draws]
    for a, b in bins:
        r = (ct[:, a:b]**2).mean() / np.mean([(c[:, a:b]**2).mean() for c in cm])
        se = (ct[:, a:b]**2).mean(1).std() / np.sqrt(ok.sum()) / np.mean([(c[:, a:b]**2).mean() for c in cm])
        lt = np.log((ct[:, a:b]**2).mean(1)).std(); lm = [np.log((c[:, a:b]**2).mean(1)).std() for c in cm]
        print(f"{v} modes {a:2d}-{b-1:2d}: var truth/member {r:5.2f} +-{1.96*se:4.2f} | ex.kurt truth {kur(ct[:, a:b]).mean():5.2f} memb {np.median([kur(c[:, a:b]).mean() for c in cm]):5.2f} | sd log amp truth {lt:4.2f} memb {np.median(lm):4.2f} [{min(lm):4.2f},{max(lm):4.2f}]")
    amp_t.append(np.log((ct**2).mean(1))); amp_m.append([np.log((c**2).mean(1)) for c in cm])
for i, j in ((0, 1), (0, 2), (1, 2)):
    print("corr of log amplitude", "uvT"[i] + "uvT"[j], f"truth {np.corrcoef(amp_t[i], amp_t[j])[0,1]:.2f} memb {np.median([np.corrcoef(amp_m[i][k], amp_m[j][k])[0,1] for k in range(30)]):.2f}")
