"""Mean u at tropical rocket stations by month and height: seen minus the served mean (w18 arrays), and how much of the score a mean shift learned at the OTHER tropical stations would win.
Usage: w22_tropic_u.py <drawn arrays npz>"""
import sys, numpy as np
d = dict(np.load(sys.argv[1])); hi, st, la, mon = d["hi"], d["st"], d["la"], d["mon"]; e = (d["yh"] - d["mu"])[:, 0]; hs = [38, 42, 46, 50, 54, 58, 62, 66]; ix = [int(h - 36) for h in hs]
for s in [s for s in np.unique(st) if la[st == s][0] < 25]:
    m = st == s; print(s, "abs lat", la[m][0].round(1), "n", m.sum(), "| mean miss at", hs, np.nanmean(e[m][:, ix], 0).round(1)); 
    for q in range(12):
        k = m & (mon == q)
        if k.sum() > 8: print("    month", q + 1, k.sum(), np.nanmean(e[k][:, ix], 0).round(0).astype(int), "real mean", np.nanmean(d["yh"][k][:, 0][:, ix], 0).round(0).astype(int))
T = la < 25; j = d["joint"][:, 0]; n = j.shape[1]
def crps(x, y): x = np.sort(x, 1); w = 2 * np.arange(1, n + 1) - n - 1; return np.abs(x - y[:, None]).mean(1) - (x * w[None, :, None]).sum(1) / (n * (n - 1))
F = lambda t: np.stack([np.ones(len(t)), *[g(2 * np.pi * h * (t + .5) / 12) for h in (1, 2) for g in (np.cos, np.sin)]], 1)
sh = np.zeros_like(e)
for s in np.unique(st[T]):
    tr = T & (st != s); te = st == s
    for k in range(e.shape[1]):
        g = tr & np.isfinite(e[:, k]); X = F(mon[g]); wt = 1 / np.bincount(np.unique(st[g], return_inverse=True)[1])[np.unique(st[g], return_inverse=True)[1]]; sh[te, k] = F(mon[te]) @ np.linalg.solve((X.T * wt) @ X + .05 * np.eye(5), (X.T * wt) @ e[g, k])
a, b = crps(j[T], d["yh"][T][:, 0]), crps(j[T] + sh[T][:, None], d["yh"][T][:, 0])
for z0, z1 in ((36, 44), (44, 52), (52, 60), (60, 70)):
    g = (hi >= z0) & (hi < z1); print(f"{z0}-{z1} km u CRPS change with the shift from the other stations, %:", {s: round(100 * float(np.nansum(b[st[T] == s][:, g]) / np.nansum(a[st[T] == s][:, g]) - 1), 1) for s in np.unique(st[T])}, "all", round(100 * float(np.nansum(b[:, g]) / np.nansum(a[:, g]) - 1), 1))
