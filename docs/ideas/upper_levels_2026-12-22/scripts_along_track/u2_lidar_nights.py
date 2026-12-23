"""How long does the T noise above 34 km last? F1a residual (MERRA-2 input) at one lidar site, pairs of nights 1-10 days apart, 2019-21, winter half (Nov-Mar) and the rest. For the hours kernel of the corridor. Usage: u2_lidar_nights.py"""
import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80")); import common as cm
d = cm.load("lidar", 2019, 2021); mu, sd = map(np.asarray, cm.predict(d)[:2]); m, s = mu[:, 0], sd[:, 0];  # second axis = T, u, v
e = (d["y"] - m) / s; win = np.isin(d["month"].astype(int), (10, 11, 0, 1, 2)); site = np.round(d["lat"].astype(float), 1); k0 = {(a, int(t)): i for i, (a, t) in enumerate(zip(site, d["day"]))}
print("nights", len(m), {float(a): int((site == a).sum()) for a in np.unique(site)}, "months coded", d["month"].min(), d["month"].max())
for nm, sel in (("Nov-Mar", win), ("rest", ~win)):
    E = e - np.array([np.nanmean(e[(site == a) & sel], 0) if ((site == a) & sel).any() else np.zeros(21) for a in site])  # site mean out: a fixed offset is not noise
    for l in (1, 2, 3, 5, 10):
        pr = np.array([(i, k0[(a, t + l)]) for (a, t), i in k0.items() if (a, t + l) in k0 and sel[i] and sel[k0[(a, t + l)]]]).reshape(-1, 2)
        def c(M, k): x, y = M[pr[:, 0], k], M[pr[:, 1], k]; g = np.isfinite(x * y); return round(float((x[g] * y[g]).sum() / np.sqrt((x[g]**2).sum() * (y[g]**2).sum())), 2)
        if len(pr) > 20: print(f"  {nm} {24*l:3d} h pairs {len(pr)} link 40/50/60/70 km", [c(e, k) for k in (2, 7, 12, 17)], "site mean out", [c(E, k) for k in (2, 7, 12, 17)])
