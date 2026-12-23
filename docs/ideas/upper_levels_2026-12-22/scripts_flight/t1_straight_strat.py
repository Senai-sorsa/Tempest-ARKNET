"""Same fault at 18-34 km? Old balloons may report only at 70, 50, 30, 20, 10 hPa. A level counts as FILLED when u and v and T all lie on the straight line between their neighbours 1 km below and above (|second difference| <= .2 in the stored
units of m/s and K, i.e. rounding), 19-29 km. By chance all three together happen in well under 1 % of levels. Shares by period, by level; and the same for strat_rows use (fit years to 2021). Rows after 2023 and locked places left out. Look, no rule."""
import numpy as np
z = np.load("data/train/strat_rows.npz"); H = z["heights"]; yr = z["time"].astype("datetime64[Y]").astype(int) + 1970
from tempest.geo.holdout import locked_mask
keep = np.where((yr <= 2023) & ~locked_mask(z["lat"], z["lon"]))[0]; rng = np.random.default_rng(0); k = np.sort(rng.choice(keep, 900000, False)); yr = yr[k]; X = []
for n in "uvT": a = z[n][k].astype("f4"); a[a < -9000] = np.nan; X.append(a / 10); print(n, end=" ", flush=True)
j = [int(np.where(H == h)[0][0]) for h in range(18000, 31000, 1000)]; hk = H[j] / 1000; D = [a[:, j][:, 2:] - 2 * a[:, j][:, 1:-1] + a[:, j][:, :-2] for a in X]; fin = np.isfinite(D[0] + D[1] + D[2])
fw = fin & (abs(D[0]) <= .21) & (abs(D[1]) <= .21); ft = fin & (abs(D[2]) <= .21); f3 = fw & ft
print("\nlevels", *("%d" % h for h in hk[1:-1])); P = [(1991, 1996), (1997, 2002), (2003, 2008), (2009, 2014), (2015, 2018), (2019, 2021), (2022, 2023)]
for a, b in P:
    m = (yr >= a) & (yr <= b); n = fin[m].sum(0); q = lambda x: " ".join("%.2f" % v for v in x[m].sum(0) / n)
    print(a, b, "rows with 30 km %7d | wind line %.3f, T line %.3f, all three %.3f | wind line by level: %s" % (n[-1], fw[m].sum() / n.sum(), ft[m].sum() / n.sum(), f3[m].sum() / n.sum(), q(fw)))
print("rms second difference (1 km), wind and T, in levels not filled / all:"); 
for a, b in P:
    m = (yr >= a) & (yr <= b); g = fin[m]; w2 = (D[0][m] ** 2 + D[1][m] ** 2) / 2; o = g & ~fw[m]; ot = g & ~ft[m]
    print(a, b, "wind %.2f / %.2f   T %.2f / %.2f" % (np.sqrt(w2[o].mean()), np.sqrt(w2[g].mean()), np.sqrt((D[2][m][ot] ** 2).mean()), np.sqrt((D[2][m][g] ** 2).mean())))
