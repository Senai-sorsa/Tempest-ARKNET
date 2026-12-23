"""Hohenpeissenberg files carry no latitude/longitude, so cache2/lidar_*.npz held no usable row of that site. Same builder, position filled as in
scripts/global/e12a_upper_T_lidar.py (47.80 N, 11.02 E), written to cache3/ (cache2 kept). Usage: fix_cache.py <year>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
import common, build_cache as B
import numpy as np
B.CD = common.CD = os.path.join(common.HERE, "cache3"); os.makedirs(B.CD, exist_ok=True)
with np.load("data/raw/ndacc_lidar_T.npz") as q: L = {k: q[k] for k in q.files}
m = (L["site"] == "hohenpeissenberg") & ~(np.isfinite(L["lat"]) & np.isfinite(L["lon"])); L["lat"][m], L["lon"][m] = 47.80, 11.02
y = int(sys.argv[1]); assert y <= 2023; B.lidar(y, L)
with np.load(os.path.join(B.CD, f"lidar_{y}.npz")) as a, np.load(os.path.join(common.HERE, "cache2", f"lidar_{y}.npz")) as b:
    k = a["lat"] < 45; o = b["lat"] < 45; print(y, "rows", len(a["lat"]), "old", len(b["lat"]), "OHP rows same", np.array_equal(a["T"][k], b["T"][o], equal_nan=True) and np.array_equal(a["X"][k], b["X"][o], equal_nan=True), "Hohenpeissenberg", int((~k).sum()), "inputs finite", np.isfinite(a["X"][~k][:, :, common.uf.IN_K]).all())
