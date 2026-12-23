"""Do wind and T profiles at 18-30 km get rougher from the 1990s to now in the RECORDS? Same stations (each period >= 60 rows), equal weight per station and season half, medians and 90 % points instead of rms (outliers).
Measures: |1 km step| and |second difference| of the wind vector and T, 19-24 and 24-29 km. Ratio to 2019-21. Look; if the ratio of 1991-2002 is under .9 a recent-years refit or a rescaling is worth a row."""
import numpy as np
from tempest.geo.holdout import locked_mask
z = np.load("data/train/strat_rows.npz"); H = z["heights"]; yr = z["time"].astype("datetime64[Y]").astype(int) + 1970; mo = z["time"].astype("datetime64[M]").astype(int) % 12; st = z["st"]
k = np.where((yr <= 2023) & ~locked_mask(z["lat"], z["lon"]))[0]; j = [int(np.where(H == h)[0][0]) for h in range(18000, 31000, 1000)]; X = []
for n in "uvT": a = z[n][:, j]; a = a[k].astype("f4"); a[a < -9000] = np.nan; X.append(a / 10)
yr, mo, st, la = yr[k], mo[k], st[k], abs(z["lat"][k]); W = X[0] + 1j * X[1]; M = dict(w1=abs(np.diff(W)), w2=abs(np.diff(W, 2)), t1=abs(np.diff(X[2])), t2=abs(np.diff(X[2], 2)))
P = [(1991, 1996), (1997, 2002), (2003, 2008), (2009, 2014), (2015, 2018), (2019, 2021), (2022, 2023)]; half = (mo >= 4) & (mo <= 9)
for nm, a in M.items():
    for lo, hi in ((0, 5), (6, 11)):
        v = np.nanmean(a[:, lo:hi], 1) if 0 else a[:, (lo + hi) // 2]; f = np.isfinite(v); R = np.full((st.max() + 1, 2, len(P), 2), np.nan)
        for p, (y0, y1) in enumerate(P):
            for h in (0, 1):
                m = np.where(f & (yr >= y0) & (yr <= y1) & (half == h))[0]; m = m[np.argsort(st[m], kind="stable")]; s, i, c = np.unique(st[m], return_index=True, return_counts=True)
                for q, b, n in zip(s, i, c):
                    if n >= 60: R[q, h, p] = np.percentile(v[m[b:b + n]], (50, 90))
        ok = np.isfinite(R).all((2, 3)); G = R[ok]; g = np.log(G / G[:, 5:6]).mean(0); print(nm, "%2d km, station halves %d" % (18 + (lo + hi) // 2, ok.sum()), "| middle", " ".join("%.2f" % x for x in np.exp(g[:, 0])), "| 90 %", " ".join("%.2f" % x for x in np.exp(g[:, 1])), "| 2019-21 values %.2f %.2f" % tuple(np.median(G[:, 5], 0)), flush=True)
