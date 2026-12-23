"""T above 34 km, SABER 2020-21 (curve and spread factor were fitted on earlier years, see curve.py): size of z and share beyond 98 / 99.8 %, with the served spread and with the s1.177 curve + spread factor; by belt x winter / summer.   (cwd = repo root)"""
import os, sys, numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(P, "scripts_upper_34_80")); import common as C
cf = np.load(os.path.join(P, "scripts_wind_referee", "curve_fit.npz")); print("factor", cf["sdk"].round(2)); D = C.load("saber", 2020, 2021); _, mu, sd = C.predict(D); y = np.where((D["y"] > 150) & (D["y"] < 330), D["y"], np.nan)
la = D["lat"]; al = np.abs(la); m = D["month"].astype(int); w = np.where(la > 0, np.isin(m, (10, 11, 0, 1, 2)), np.isin(m, (4, 5, 6, 7, 8))); kk = [int(np.argmin(np.abs(C.ZO - h * 1e3))) for h in (36, 40, 46, 50, 56, 60, 66, 70, 76)]; print("heights", (C.ZO[kk] / 1e3).round(1), "mean served sd", sd[:, 0].mean(0)[kk].round(1))
for n, z in (("served", (y - mu[:, 0]) / sd[:, 0]), ("curve+factor", (y - mu[:, 0] - cf["curve"]) / sd[:, 0] / cf["sdk"])):
    for b, a, c in (("<25", 0, 25), ("25-50", 25, 50), (">50", 50, 91)):
        for q, o in (("winter", w), ("other", ~w)):
            x = z[(al >= a) & (al < c) & o][:, kk]; print(f"{n:13s}{b:6s}{q:7s} n {len(x):5d} size", np.nanstd(x, 0).round(2), "mean", np.nanmean(x, 0).round(2), "beyond 98", (100 * np.nanmean(np.abs(x) > 2.326, 0)).round(1), "99.8", (100 * np.nanmean(np.abs(x) > 3.09, 0)).round(1))
