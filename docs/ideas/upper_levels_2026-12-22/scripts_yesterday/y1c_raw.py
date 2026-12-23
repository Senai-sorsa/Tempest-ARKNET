"""Lidar profiles without coordinates: what F1a says there, and what the earlier 'site' split does with them."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
d = load("lidar", 2016, 2023); n = np.isnan(d["lat"]); _, m, sd = predict(d); print("X finite", np.isfinite(d["X"][n]).all(), "F1a finite with no place", np.isfinite(m[n]).all(), "with place", np.isfinite(m[~n]).all())
for y in range(2016, 2024):
    k = d["year"] == y; print(y, "all", int(k.sum()), "no place", int((k & n).sum()), "hours", np.unique(d["hour"][k & n]).round(1)[:8], "X T34 mean", d["X"][k & n][:, 0].mean(0)[-1:].round(1))
