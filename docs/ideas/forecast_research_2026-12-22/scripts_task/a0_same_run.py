"""A0. Is there a local archive with NEIGHBOURING leads of the same run? data/modeF_ens (West Texas) and data/modeF_ens_denver, 2016-2022: HRES + ERA5 at 44 heights.
Structure check only, no score."""
import numpy as np
for reg in ("modeF_ens", "modeF_ens_denver"):
    for y in (2016, 2021, 2022):
        a = np.load(f"data/{reg}/{y}.npz"); v = a["valid"].astype("datetime64[h]"); L = a["lead_hours"]; s = v - L.astype("timedelta64[h]")
        print("rows after 2022 (masked)", (v >= np.datetime64("2023-01-01")).sum())
        key = {}
        for i in range(len(v)): key.setdefault((s[i], float(a["lat"][i]), float(a["lon"][i])), []).append(int(L[i]))
        us = np.unique(s); n = np.array([len(k) for k in key.values()])
        print(reg, y, "rows", len(v), "starts", len(us), "start hours", np.unique(us.astype("datetime64[h]").astype(int) % 24), "leads", np.unique(L),
              "| run-point series", len(key), "leads per series", np.bincount(n), "| gap between starts h", np.unique(np.diff(us).astype(int))[:6])
        same = [k for k in key.values() if len(k) > 1][:2]; print("   e.g.", same)
        e = a["hres"] - a["obs"]; print("   finite", np.isfinite(e).mean().round(3), "rmse day1", [np.sqrt(np.nanmean(e[L == 24, k] ** 2)).round(2) for k in range(4)], "day7", [np.sqrt(np.nanmean(e[L == 168, k] ** 2)).round(2) for k in range(4)])
