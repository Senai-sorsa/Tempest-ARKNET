"""Lidar nights (cache2 of scripts_upper_34_80, |lat| >= 44, winter half) in the file form of p1_rows, so that p2_feat can add the same features. Usage: p7a_lidar_rows.py WP WPL"""
import sys, os, numpy as np
WP, WL = map(os.path.abspath, sys.argv[1:3]); os.makedirs(WL, exist_ok=True); C2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80", "cache2")
for y in range(2018, 2024):
    with np.load(f"{WP}/wp_{y}.npz") as z: f = {k: z[k] for k in ("fkey", "field", "flat")}
    if y >= 2019:
        with np.load(f"{C2}/lidar_{y}.npz") as z: d = {k: z[k] for k in ("X", "lat", "lon", "month", "doy", "hour", "year", "T")}
        i = np.flatnonzero((d["lat"] >= 44) & (np.cos(2 * np.pi * (d["doy"] - 10) / 365.25) > 0)); d = {k: v[i] for k, v in d.items()}; d["T"] = d["T"][:, 1:22]; d["kind"] = np.ones(len(i), int)
        d["day"] = (np.datetime64(f"{y}-01-01") - np.datetime64("1970-01-01")).astype(int) + d["doy"].astype(int); f.update(d); print(y, len(i), "nights", len(np.unique(d["day"])), "sites", np.unique(d["lat"].round(1)), "doy", d["doy"].min(), d["doy"].max())
    np.savez(f"{WL}/wp_{y}.npz", **f)
