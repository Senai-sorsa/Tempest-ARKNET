"""Kill test for the report-density input (cross_domain.md idea A): are winds at 1-11 km smoother in station-years with sparse reports, at the same station,
month and hour? Quality of a row = mean straight-line share (u, v above 1 km) of the OTHER rows of its station-year, so no row scores itself.
Dense = lowest third, sparse = highest third WITHIN a station-month-hour cell. Rows 1991-2021, fine-tune table. Station bootstrap. CPU, prints only."""
import sys, pathlib, re, numpy as np
sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_cross_domain")
from common import *
yr, rp, rt = (np.asarray(mm(BASE, k)) for k in ("year", "row_point", "row_time")); T = mm(BASE, "target"); rng = np.random.default_rng(0)
u, i = np.unique(rp, return_inverse=True); n = np.bincount(i); keep = np.isin(i, np.flatnonzero(n >= 500)); assert keep.any()
r = np.sort(rng.choice(np.flatnonzero(keep), min(250000, keep.sum()), replace=False))
B = {"1-5": (8, 17), "5-11": (17, 29), "11-15.5": (29, 38), "15.5-18": (38, 43)}
a = np.concatenate([np.asarray(T[r[k:k + 20000], :88], np.float32) for k in range(0, len(r), 20000)]).reshape(-1, 2, 44)
d = a[..., 1:]; ok = np.isfinite(a).all((1, 2)); d, r, a = d[ok], r[ok], a[ok]
q = (np.abs(np.diff(d[:, :, 8:], axis=-1)) < .05).mean((1, 2))
t = rt[r].astype("datetime64[h]"); mon = t.astype("datetime64[M]").astype(int) % 12; hr = t.astype(int) % 24; st = i[r]
_, sy = np.unique(st * 10000 + yr[r], return_inverse=True); c = np.bincount(sy); s = np.bincount(sy, q); good = c[sy] >= 8; Q = (s[sy] - q) / np.maximum(c[sy] - 1, 1)
_, cell = np.unique(st * 288 + mon * 24 + hr, return_inverse=True); o = np.lexsort((rng.random(len(Q)), np.where(good, Q, 9), cell)); g_n = np.bincount(cell, good)
pos = np.empty(len(o)); start = np.searchsorted(cell[o], np.arange(cell.max() + 1)); pos[o] = np.arange(len(o)) - start[cell[o]]; f = pos / np.maximum(g_n[cell], 1)
use = good & (g_n[cell] >= 9); lo, hi = use & (f < 1 / 3), use & (f > 2 / 3)
L = a.cumsum(-1); C = np.stack([[np.bincount(cell[use], L[use, v, z]) for z in range(44)] for v in range(2)]) / np.maximum(np.bincount(cell[use]), 1)
an = np.where(use[:, None, None], L - np.moveaxis(C, -1, 0)[np.minimum(cell, C.shape[-1] - 1)], np.nan)
print("rows", len(r), "used", use.sum(), "stations", len(np.unique(st[use])), "| straight share dense %.3f sparse %.3f | mean year dense %.0f sparse %.0f" % (Q[lo].mean(), Q[hi].mean(), yr[r][lo].mean(), yr[r][hi].mean()))
us, si = np.unique(st, return_inverse=True); W = np.random.default_rng(1).integers(0, len(us), (1000, len(us)))
def ratio(x):   # mean square, sparse / dense
    A, B_, na, nb = (np.bincount(si[m], w[m], len(us)) for m, w in ((hi, x), (lo, x), (hi, np.ones(len(x))), (lo, np.ones(len(x))))); z = (A[W].sum(1) / na[W].sum(1)) / (B_[W].sum(1) / nb[W].sum(1))
    return "%.2f [%.2f, %.2f]" % (A.sum() / na.sum() / (B_.sum() / nb.sum()), *np.percentile(z, [2.5, 97.5]))
for v, w in enumerate("uv"):
    for b, (j, k) in B.items(): print(f"{w} {b:8s} sparse/dense: step variance", ratio((d[:, v, j:k] ** 2).mean(1)), " level anomaly variance", ratio((an[:, v, j + 1:k + 1] ** 2).mean(1)))
