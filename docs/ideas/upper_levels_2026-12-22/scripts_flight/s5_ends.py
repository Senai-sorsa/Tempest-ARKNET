"""Are the ends (10 m, 300 m) of the straight-line rows truly reported? (1) How far up does the same line go on (level where the wind first leaves the line through 10 and 200 m by > .3 m/s)?
(2) Is the 10 -> 300 m gain of straight rows like that of measured rows of the same station and 3 h hour bin? (3) Refill real straight rows as in s4: gain 10 -> 100 m against measured rows of the same station and hour.
Rule, set before the run: the refill arm stands only if (1) at most 25 % of straight rows run on past 500 m and (3) the refilled gain is within 15 % of the matched measured gain."""
import numpy as np, pandas as pd
q = np.load("data/train/balloon_pairs.npz", allow_pickle=True); t = pd.DatetimeIndex(q["time"]); pt = q["point"]; o = q["obs"][:, :3, :10].astype("f8"); H = np.array([10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250.]); f = (H - 10) / 290
w = o[:, 0] + 1j * o[:, 1]; T = o[:, 2]; s = abs(w); g = np.isfinite(o).all((1, 2)) & (s[:, 0] < 40) & ~((s[:, 0] > 25) & (s[:, 0] > 2.5 * s[:, 2]))
d = w - (w[:, :1] + (w[:, 5:6] - w[:, :1]) * f); st = np.maximum(abs(d.real), abs(d.imag))[:, :6].max(1) < .16; e = w - (w[:, :1] + (w[:, 4:5] - w[:, :1]) * (H - 10) / 190); off = (abs(e) > .3) & (H > 200)
top = np.where(off.any(1), off.argmax(1), 10); yr = t.year.values; hb = t.hour.values // 3
for a, b in ((1991, 2000), (2001, 2010), (2011, 2014), (2015, 2021)):
    k = g & st & (yr >= a) & (yr <= b); n = g & ~st & (yr >= a) & (yr <= b); print(a, b, "straight rows: line ends before 300 / 500 / 750 / 1000 m / later: " + " ".join("%.2f" % x for x in [(top[k] == j).mean() for j in (5, 6, 7, 8)] + [(top[k] > 8).mean()]), "| wind speed 10 m %.2f (others %.2f)" % (s[k, 0].mean(), s[n, 0].mean()), "calm at 10 m %.3f (%.3f)" % ((s[k, 0] < .3).mean(), (s[n, 0] < .3).mean()))
rng = np.random.default_rng(0); ok = g & (yr >= 2005); un, n = np.unique(pt[ok & ~st], return_counts=True); un = un[n > 600]; un = un[rng.permutation(len(un))[:200]]; rows = []
for p in un:
    k = np.where(ok & (pt == p))[0]; S = k[st[k]]; M = k[~st[k]]
    for i in rng.choice(S, min(60, len(S)), False):
        c = M[hb[M] == hb[i]]
        if len(c) < 200: continue
        A = w[c, 5] - w[c, 0]; a = w[i, 5] - w[i, 0]; j = c[np.argsort((abs(A) - abs(a)) ** 2 + (T[c, 5] - T[c, 0] - T[i, 5] + T[i, 0]) ** 2 + ((s[c, 0] - s[i, 0]) / 2) ** 2)[:20]]
        turn = np.exp(1j * (np.angle(a) - np.angle(w[j, 5] - w[j, 0]))) if abs(a) > .3 else np.ones(20); z = w[i, 2] - d[i, 2] + d[j, 2] * turn
        rows.append((s[i, 5] - s[i, 0], (s[c, 5] - s[c, 0]).mean(), s[i, 2] - s[i, 0], (abs(z) - s[i, 0]).mean(), (s[c, 2] - s[c, 0]).mean(), s[i, 0], s[c, 0].mean()))
r = np.array(rows); print("stations", len(un), "straight rows", len(r)); print("gain 10-300 m: straight %.2f, measured same station and hour %.2f" % tuple(r[:, :2].mean(0))); print("gain 10-100 m: straight %.2f, refilled %.2f, measured %.2f | 10 m speed straight %.2f measured %.2f" % tuple(r[:, 2:].mean(0)))
