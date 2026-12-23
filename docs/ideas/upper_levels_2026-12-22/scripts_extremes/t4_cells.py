"""t3 follow-up, diagnosis: which cells keep leaving the 99.8 % range after a + tau, and what do they have in common (mean shift, size by year, few stations)? And T above 34 km with the s1.177 spread factor.   (cwd = repo root)"""
import os, sys, numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = open(os.path.join(P, "scripts_extremes", "t3_stormy.py"), encoding="utf8").read(); s = s[:s.index("for nm, R in ((")].replace("os.path.abspath(__file__)", f"r'{os.path.join(P, 'scripts_extremes', 'x.py')}'"); exec(compile(s, "t3", "exec"))
for nm, R in (("FIT", FT), ("TEST", TE), ("DEV", DV)):
    y = (1970 + R["h"] / 24 / 365.2425).astype(int)
    for b, g in enumerate(belts(R)):
        for i in range(3):
            t = []
            for h in HK:
                j = i * ne + int(np.flatnonzero(E == h * 1000)[0]); z = R["z"][:, j].copy(); z[np.abs(z) > 12] = np.nan; e = np.abs(z) / A[b, j] > cut(.002, TA[b, j]); e = e & g; st = np.bincount(np.unique(R["st"], return_inverse=True)[1][e]) if e.any() else np.array([0]); t.append(f"{h}: {100*e.sum()/g.sum():.2f}% mean {np.nanmean(z[g]):+.2f} size {np.nanstd(z[g])/A[b,j]:.2f} top5 st {100*np.sort(st)[-5:].sum()/max(e.sum(),1):.0f}%")
            print(nm, BE[b][0], "uvT"[i], g.sum(), " | ".join(t))
