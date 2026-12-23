"""Cross-check of the tropical low-level spread: |lat| < 23.5 against 23.5-30 (b5 recipe seed 100), T member variance and mse."""
from common import *
c = frame("b5"); hs = [10, 100, 300, 500, 750, 1000, 1500]; ix = [int(np.flatnonzero(H == h)[0]) for h in hs]; x, y = (load("b5", b, lev=ix).astype(float) for b in ("b5_gxs_lr4nf4k_s100", "b5_truth")); a = c.lat.abs().to_numpy(); st = c.station.to_numpy(); print("heights", hs)
for n, k in (("<23.5", a < 23.5), ("23.5-30", (a >= 23.5) & (a < 30)), ("30-60", (a >= 30) & (a < 60)), (">60", a >= 60)):
    m = x[k].mean(1); V, E = x[k].var(1, ddof=1).mean(0), np.nanmean((y[k] - m) ** 2, 0); print(f"{n:8s} cases {k.sum():4d} stations {len(set(st[k]))} | member var {V.round(2)} mse {E.round(2)} ratio {np.sqrt(1.01 * V / E).round(2)}")
    f = lambda r: fair(m[:, None] + (x[k] - m[:, None]) * r, y[k]); F0 = f(1.)
    print("         spread x0.95 / x0.9 / x0.8, 10-1000 m:", *(ch(cm(f(r), slice(0, 6)), cm(F0, slice(0, 6)), st[k]) for r in (.95, .9, .8)))
