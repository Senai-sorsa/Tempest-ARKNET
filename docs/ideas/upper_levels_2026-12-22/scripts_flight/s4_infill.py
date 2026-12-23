"""Data repair for straight-line rows: keep the reported ends (10 m and 300 m wind), and draw the bend between them (departure from the straight line at 50-200 m) from a MEASURED balloon of the same station,
hour within 3 h, nearest in the 10 -> 300 m wind difference (turned to its direction; sizes / 1 m/s) and T difference (/ 1 K). Test on measured rows 2015-21 whose 50-200 m winds are hidden; donors never within 3 days.
Rules, set before the run: (1) mean and sd of the 10 -> 100 m gain within 10 % of the real ones (the line's shown beside); (2) CRPS of 20 draws of u and v at 50 and 100 m at least 20 % below the line's absolute error;
(3) mean speed at 50, 100, 200 m within 2 %. 150 stations with most rows of 300 drawn (seed 0). One form."""
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
q = np.load("data/train/balloon_pairs.npz", allow_pickle=True); t = pd.DatetimeIndex(q["time"]); pt = q["point"]; o = q["obs"][:, :3, :6].astype("f8"); H = np.array([10, 50, 100, 150, 200, 300.]); f = (H - 10) / 290
w = o[:, 0] + 1j * o[:, 1]; T = o[:, 2]; s = abs(w); g = np.isfinite(o).all((1, 2)) & (s[:, 0] < 40) & ~((s[:, 0] > 25) & (s[:, 0] > 2.5 * s[:, 2])); ln = w[:, :1] + (w[:, -1:] - w[:, :1]) * f; d = w - ln
m = g & ~(np.maximum(abs(d.real), abs(d.imag)).max(1) < .16); day = t.values.astype("datetime64[D]").astype(int); hr = t.hour.values; rng = np.random.default_rng(0); R, D, L = [], [], []; un, n = np.unique(pt[m & (t.year >= 2005)], return_counts=True)
un = un[n > 600]; un = un[rng.permutation(len(un))[:150]]
for p in un:
    k = np.where(m & (pt == p) & (t.year >= 2005))[0]; test = k[t.year[k] >= 2015]
    if len(test) < 50: continue
    for i in rng.choice(test, min(60, len(test)), False):
        dh = abs(hr[k] - hr[i]); c = k[(np.minimum(dh, 24 - dh) <= 3) & (abs(day[k] - day[i]) > 3)]
        if len(c) < 200: continue
        A = w[c, -1] - w[c, 0]; a = w[i, -1] - w[i, 0]; j = c[np.argsort((abs(A) - abs(a)) ** 2 + (T[c, -1] - T[c, 0] - T[i, -1] + T[i, 0]) ** 2 + ((s[c, 0] - s[i, 0]) / 2) ** 2)[:20]]
        turn = np.exp(1j * (np.angle(a) - np.angle(w[j, -1] - w[j, 0]))) if abs(a) > .3 else np.ones(20); R.append(w[i]); D.append(ln[i] + d[j] * turn[:, None]); L.append(ln[i])
R, D, L = map(np.array, (R, D, L)); print("stations", len(un), "rows", len(R)); ga = lambda x: abs(x[..., 2]) - abs(x[..., 0])
print("gain 10-100: real mean %.2f sd %.2f | drawn %.2f %.2f | line %.2f %.2f" % (ga(R).mean(), ga(R).std(), ga(D).mean(), ga(D).std(), ga(L).mean(), ga(L).std()))
for j, h in ((1, 50), (2, 100), (4, 200)):
    for nm, part in (("u", np.real), ("v", np.imag)): x = np.sort(part(D[:, :, j]), 1); y = part(R[:, j]); e = abs(x - y[:, None]).mean(1) - ((2 * np.arange(1, 21) - 21) * x).sum(1) / (20 * 19); b = abs(part(L[:, j]) - y); print(f"  {nm} {h} m: draws against line {100 * (e.mean() / b.mean() - 1):+.1f} %", end="")
    print(f" | mean speed {h} m real {abs(R[:, j]).mean():.2f} drawn {abs(D[:, :, j]).mean():.2f} line {abs(L[:, j]).mean():.2f}")
