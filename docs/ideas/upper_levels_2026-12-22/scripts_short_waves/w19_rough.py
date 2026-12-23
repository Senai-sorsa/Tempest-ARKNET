"""Roughness, 1 km extremes and the join of the served form of s1.192 against the rockets. Usage: w19_rough.py <drawn arrays npz>"""
import sys, numpy as np
d = dict(np.load(sys.argv[1])); x, y, hi = d["joint"], d["yh"], d["hi"]; b2 = lambda a: np.abs(a[..., 2:] - 2 * a[..., 1:-1] + a[..., :-2])
r = lambda a, q=None: np.nanmedian(a, tuple(range(a.ndim - 1)))
for c, n in enumerate("uv"): v = r(b2(x[:, c])) / r(b2(y[:, c])); print(n, "roughness drawn / seen", {int(h): round(float(v[h - 37]), 2) for h in (38, 44, 50, 56, 62, 64, 66, 68, 70, 74)})
s, t = np.hypot(*np.moveaxis(np.diff(x, axis=-1), 1, 0)), np.hypot(*np.moveaxis(np.diff(y, axis=-1), 1, 0)); m = np.isfinite(t[:, :28]).all(1); q = np.quantile(s[m][:, :, :28].max(-1), [.05, .95, .99], 1); p = t[m][:, :28].max(1); print("largest 1 km step 36-64 km: inside 5-95 %", ((p >= q[0]) & (p <= q[1])).mean().round(3), "beyond 99 %", (p > q[2]).mean().round(3), "n", m.sum())
e = y[:, 1] - d["mu"][:, 1]; print("v miss of the mean by local 6 h, 44-60 km", [round(float(np.nanmean(e[(d["lst"] // 6) == k][:, 8:25])), 2) for k in range(4)], "n", [int((d["lst"] // 6 == k).sum()) for k in range(4)])
