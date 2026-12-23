"""A2 like for like: (a) our Europe points, 2022, in the lead windows of Bulte et al. 2403.13458 (their box is taken as 35-75 N, 12.5 W-42.5 E; ERA5 truth, 0.25 deg);
(b) served CRPS / RMSE and raw RMSE at the heights nearest 850, 500, 250 and ~75 hPa, cos-latitude weighted within the sample;
(c) perfect-model bound on an ensemble: gain = 1 - 1/sqrt(1+s), s = sqrt(explained climatological variance) from g1_scores.out."""
import re, os
import numpy as np
from fclib import load, crps
from tempest.profiles.to_heights import HEIGHTS
B = load(2022); r = B["err"] + B["mu"]; la, lo = B["lat"], (B["lon"] + 180) % 360 - 180
eu = (la >= 35) & (la <= 75) & (lo >= -12.5) & (lo <= 42.5); k = lambda h: int(np.abs(HEIGHTS - h).argmin())
print("Europe points", int(eu.sum()), "valid times", len(r))
for nm, j in (("U 10 m", k(10)), ("V 10 m", 44 + k(10)), ("T 10 m", 88 + k(10)), ("T 1.5 km", 88 + k(1500))):
    out = []
    for w in ([0, 1], [2, 3, 4], [5, 6, 7, 8, 9]):
        x = r[:, w][:, :, eu][..., j]; e = B["err"][:, w][:, :, eu][..., j]
        out.append(f"{np.nanmean(crps(x, B['sd'][:, w][:, :, eu][..., j])):.2f} (raw MAE {np.nanmean(np.abs(e)):.2f})")
    print(f"{nm:9s} d1-2 {out[0]} | d3-5 {out[1]} | d6-10 {out[2]}")
W = np.cos(np.deg2rad(la)); wm = lambda x: float(np.nansum(x * W[:, None][None, :, 0]) / np.nansum(np.isfinite(x) * W[None]))
for v, o in (("u", 0), ("v", 44), ("T", 88)):
    for h, p in ((1500, 850), (5600, 500), (10400, 250), (18000, 75)):
        j = o + k(h); print(f"{v} {HEIGHTS[k(h)]/1000:.1f} km ~{p} hPa: served CRPS / served RMSE / raw RMSE", "  ".join(f"d{L+1} {wm(crps(r[:, L, :, j], B['sd'][:, L, :, j])):.2f}/{wm(r[:, L, :, j]**2)**.5:.2f}/{wm(B['err'][:, L, :, j]**2)**.5:.2f}" for L in (0, 2, 4, 6, 9)))
t = open(os.path.join(os.path.dirname(__file__), "g1_scores.out")).read().splitlines()
print("perfect-model bound, %, by lead 1..10")
for z in ("trop", "mid", "polar"):
    for c in ("u 1-5", "u 5-12", "T 0-1", "T 1-5", "T 5-12", "RH 1-5"):
        x = [float(l.split("|")[4]) for l in t if re.match(rf"^ *\d+ {z} +{c} +\|", l)]
        print(f"{z:5s} {c:7s} " + " ".join(f"{100*(1-1/np.sqrt(1+np.sqrt(max(a,0)))):4.0f}" for a in x))
