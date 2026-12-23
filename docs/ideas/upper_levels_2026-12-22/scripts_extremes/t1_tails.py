"""How often does the real air leave the drawn 98 % and 99.8 % range? 19-34 km (balloons 2020-21, true 16-18 km given) and 36-76 km T (SABER 2018-21, F1a mean and spread, per-height bias of the same rows removed).
A perfect Gaussian member set gives 2.0 % and .2 %. Printed: observed shares (both sides together), kurtosis, size of z; by belt. Diagnosis only, no rule.   (cwd = repo root)"""
import os, sys, numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(P, "scripts_upper_34_80"))
s = open(os.path.join(P, "scripts_along_track", "c2_balloon_pairs.py"), encoding="utf8").read(); s = s[:s.index("A = rows(2016")].replace('"models/global/strat_v2_fit2021"', '"models/global/strat_v2_fit2021_sd3"').replace(".clip(-8, 8)", ""); exec(compile(s, "c2", "exec"))
def show(n, z, la):
    for b, g in (("<25", la < 25), ("25-50", (la >= 25) & (la < 50)), (">50", la >= 50)):
        x = z[g]; x = x[np.isfinite(x)]
        if len(x) > 500: x = x[np.abs(x) < 12]; print(f"{n:9s} {b:5s} n {len(x):6d} size {x.std():.2f} | beyond 98 % range {100*np.mean(np.abs(x) > 2.326):.2f} % | beyond 99.8 % {100*np.mean(np.abs(x) > 3.090):.2f} % | same, size-corrected {100*np.mean(np.abs(x-x.mean()) > 3.090*x.std()):.2f} % | kurtosis {((x-x.mean())**4).mean()/x.var()**2:.2f}")
R = rows(2020, 2021, 9)
for i, v in enumerate("uvT"):
    for h in (20, 24, 28, 30, 34): j = i * ne + int(np.flatnonzero(E == h * 1000)[0]); show(f"{v} {h} km", R["z"][:, j], np.abs(R["lat"]))
import common as C
D = C.load("saber", 2018, 2021); mu, sd = C.predict(D)[1:]; r = (D["y"] - mu[:, 0]) / sd[:, 0]; la = np.abs(D["lat"]); r = r - np.nanmean(r, 0)
for h in (36, 40, 50, 60, 70, 76): show(f"T {h} km", r[:, int(np.argmin(np.abs(C.ZO - h * 1000)))], la)
