"""T score of the month slide with the ozone input read as the tool reads it (climatology table), many profiles instead of the judge's 300.
Arms: base = month tables as steps; c = F1a table slid (keep-mean), ozone stepping (= s1.188 abc); co = both slid; o = only ozone slid.
RULE, before the run: co not worse than base by over .5 % on SABER, MLS or lidar, 36-76 km, in 2016-21 and in 2022-23.
Usage: b7_ozone_T.py <saber|mls|lidar>"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.abspath("docs/ideas/upper_levels_2026-12-22/scripts_upper_34_80"), "."]
import numpy as np, common as cm
from tempest.output import upper_f1a as uf
B = uf.load()
from tempest.output import month_slide as ms
kind = sys.argv[1]; la, lo = B["o3_lat"], B["o3_lon"]; O = B["o3"].astype(float)
for y0, y1 in ((2016, 2018), (2019, 2021), (2022, 2023)):
    try: d = cm.load(kind, y0, y1)
    except Exception as e: print(kind, y0, "none", type(e).__name__); continue
    if len(d["lat"]) > 40000: s = np.random.default_rng(1).permutation(len(d["lat"]))[:40000]; d = {k: v[s] for k, v in d.items()}
    n = len(d["lat"]); i = np.abs(la[None] - d["lat"][:, None]).argmin(1); j = np.abs((lo[None] - d["lon"][:, None] + 180) % 360 - 180).argmin(1); c = i * lo.size + j
    h = d["hour"].astype(float); mo = d["month"].astype(int); t = np.floor(d["doy"].astype(float)) + h / 24; hi = ((h % 24 >= 6) & (h % 24 < 18)).astype(int); W = ms.weights(t, keep=True); w = .5 + .5 * np.cos(2 * np.pi * h / 24)
    step = O[mo, hi, :, c]; A = O[:, :, :, c]                      # A (12, 2, 9, n)
    G = np.einsum("nm,mhkn->hnk", W, A); slid = w[:, None] * G[0] + (1 - w)[:, None] * G[1]
    def arm(o3, how):
        X = d["X"].copy(); X[:, 3, :9] = o3; q = {k: d[k] for k in ("lat", "lon", "doy")}; q.update(X=X, month=mo, hour=h, **({"clim_w": W} if how == "keep" else {})); m, s = map(np.concatenate, zip(*[uf.predict(B, {k: v[a:a + 4000] for k, v in q.items()})[1:] for a in range(0, n, 4000)])); return cm.crps_g(d["y"], m[:, 0], s[:, 0])
    r = dict(base=arm(step, "hard"), c=arm(step, "keep"), co=arm(slid, "keep"), o=arm(slid, "hard")); dist = np.abs(t[:, None] - np.r_[ms.START, 365.25]).min(1)
    for nm, sel in (("all", dist >= 0), ("ends", dist < 5)):
        for b, g in (("36-76", cm.ZO > 0), ("36-50", cm.ZO <= 50e3), ("52-76", cm.ZO > 50e3)):
            f = lambda x: np.where(sel, np.nanmean(x[:, g], 1), np.nan)
            print(f"{kind:5s} {y0}-{y1} {nm:4s} {b} n {sel.sum():6d} | " + " | ".join(f"{a} " + "{:.2f} % [{:.2f},{:.2f}]".format(*cm.boot_ratio(f(r[a]), f(r["base"]), d["day"])) for a in ("c", "co", "o")), flush=True)
