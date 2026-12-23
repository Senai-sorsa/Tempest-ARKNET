"""Check of y1: which sites and levels are really there, and how many levels the last night could correct."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
for a, b in ((2000, 2021), (2022, 2023)):
    d = load("lidar", a, b); print(a, b, {k: np.shape(v) for k, v in d.items()})
    la, lo = np.asarray(d["lat"], float), np.asarray(d["lon"], float); print(" lat nan", np.isnan(la).sum(), "lon nan", np.isnan(lo).sum())
    for k in ("site", "station", "src"):
        if k in d: print(" ", k, np.unique(d[k], return_counts=True))
    s = np.stack([la, lo], 1); u, n = np.unique(np.round(s, 1), axis=0, return_counts=True); print(" places", [(tuple(x), int(c)) for x, c in zip(u, n)][:12])
    y = np.where((d["y"] > 150) & (d["y"] < 330), d["y"], np.nan)
    for p, c in zip(u, n):
        k = (np.round(s, 1) == p).all(1) if np.isfinite(p).all() else np.isnan(s).any(1)
        day = np.asarray(d["day"])[k]; print("  ", p, "profiles", int(k.sum()), "separate days", len(np.unique(day.astype(int))), "years", len(np.unique(day.astype(int) // 365)), "share finite 36-76 step 8", np.isfinite(y[k]).mean(0)[::4].round(2))
