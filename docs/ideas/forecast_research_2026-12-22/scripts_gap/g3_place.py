"""B4: fixed place offsets left after the served net (ERA5 truth). Fit 2021, look at 2022.
Offset = 2021 mean of z = r / sd per point and column, over a lead group, minus the zone-wide mean, shrunk by w = split-half covariance / variance
of the mean (alternate valid times in 2021, per cell). P = per point, H = per point and valid hour class (00/12 v 06/18 and all four), S = per point and half-year.
Also the raw forecast stand-in (err with one sd per column) as the reference for the 12-30 % seen elsewhere.
Kill rule (before the run): worth having where the 2022 CRPS change is <= -1 % with a 95 % interval below 0."""
import numpy as np
from gap import *
A, B = load(2021), load(2022); LG = {"d1": [0], "d2-3": [1, 2], "d4-6": [3, 4, 5], "d7-10": [6, 7, 8, 9]}
hr = lambda S: S["valid"].astype("datetime64[h]").astype(int) % 24 // 6
hy = lambda S: (S["valid"].astype("datetime64[M]").astype(int) % 12 // 6)
GR = {"P": lambda S: hr(S) * 0, "H2": lambda S: hr(S) % 2, "H4": hr, "S": hy}


def offset(za, ga, zb, gb):
    """za (case, point, col) already averaged over the lead group -> offsets for each case of B, mean shrinkage per cell"""
    out = np.zeros_like(zb); ws = []
    for q in np.unique(ga):
        i = np.flatnonzero(ga == q); m = np.nanmean(za[i], 0); m0 = np.nanmean(m, 0); d = np.nan_to_num(m - m0)
        h = [np.nan_to_num(np.nanmean(za[i[s::2]], 0)) for s in (0, 1)]; w = np.zeros(176)
        for j in CO.values():
            a, b = h[0][:, j] - h[0][:, j].mean(0), h[1][:, j] - h[1][:, j].mean(0)
            w[j] = np.clip((a * b).mean() / (d[:, j] ** 2).mean(), 0, 1)
        out[gb == q] = d * w + m0; ws.append(w)
    return out, np.mean(ws, 0)


for kind in ("served", "raw"):
    for ln, ls in LG.items():
        if kind == "served":
            ra, rb = (S["err"][:, ls] + S["mu"][:, ls] for S in (A, B)); sa, sb = A["sd"][:, ls], B["sd"][:, ls]
        else:
            ra, rb = A["err"][:, ls], B["err"][:, ls]; s = np.sqrt(np.nanmean(ra ** 2, (0, 2), keepdims=True)); sa, sb = np.broadcast_to(s, ra.shape), np.broadcast_to(s, rb.shape)
        za = np.nanmean(ra / sa, 1); zb = np.nanmean(rb / sb, 1); c0 = crps(rb, sb)
        for gn, gf in GR.items():
            if kind == "raw" and gn in ("S", "H2"): continue
            o, w = offset(za, gf(A), zb, gf(B)); k = 1.0
            c1 = crps(rb - o[:, None] * sb, sb)
            print(f"{kind:6s} {ln:6s} {gn:2s} | " + " | ".join(f"{c} {g(boot(c1[..., j], c0[..., j]))} w {w[j].mean():.2f}" for c, j in CO.items()))
