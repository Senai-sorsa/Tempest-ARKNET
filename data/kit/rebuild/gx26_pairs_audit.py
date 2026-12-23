"""GX26: data-level convention audit of the balloon pairs (IGRA vs ERA5 at the same store hour), years <= 2021 only.
Checks a fixed error would show: wind sign/rotation (corr and regression slope obs on ERA5, u and v separately;
a 90/180 deg error gives corr <= 0), units (std ratio obs/ERA5 far from 1), and a mean departure by lat band
and height that grows with height (frame) or flips by hemisphere (sign).
Rule (before run): FLAG a var/band when corr < 0.8, or std ratio outside [0.85, 1.15], or |mean departure|
>= 0.5 m/s (u, v) / 0.5 K (T) in a lat band with n >= 2000. No flag -> PASS. Flags get a follow-up."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path.insert(0, ROOT)
from tempest.profiles.to_heights import HEIGHTS, PROFILE
from tempest.geo import global_store as gs
z = np.load("data/train/balloon_pairs.npz")
yr = z["time"].astype("datetime64[Y]").astype(int) + 1970
keep = np.flatnonzero(yr <= 2021)
rng = np.random.default_rng(0); keep = np.sort(rng.choice(keep, min(200000, len(keep)), replace=False))
obs, era, pt = z["obs"][keep], z["era"][keep], z["point"][keep]
lat = gs.points()["lat"][pt]
bands = {"S<-30": lat < -30, "trop": np.abs(lat) <= 30, "N30-60": (lat > 30) & (lat <= 60), "N>60": lat > 60}
flags = []
for v in ("u", "v", "T"):
    j = PROFILE.index(v)
    for lo, hi in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18000)):
        k = (HEIGHTS > lo) & (HEIGHTS <= hi)
        o, e = obs[:, j][:, k].ravel(), era[:, j][:, k].ravel()
        ok = np.isfinite(o) & np.isfinite(e) & (np.abs(o - e) < (15 if v == "T" else 30))
        o1, e1 = o[ok], e[ok]
        r = np.corrcoef(o1, e1)[0, 1]; sr = o1.std() / e1.std()
        if v == "T":   # T: anomaly corr (remove the per-height mean) so the lapse does not inflate r
            oa = (obs[:, j][:, k] - np.nanmean(obs[:, j][:, k], 0)).ravel()[ok]; ea = (era[:, j][:, k] - np.nanmean(era[:, j][:, k], 0)).ravel()[ok]
            r = np.corrcoef(oa, ea)[0, 1]; sr = oa.std() / ea.std()
        line = f"{v} {lo/1000:2.0f}-{hi/1000:2.0f} km n{ok.sum():8d} corr {r:.3f} std ratio {sr:.3f} | mean obs-ERA5 by lat:"
        if r < 0.8 or not 0.85 <= sr <= 1.15: flags.append(f"{v} {lo}-{hi} corr {r:.3f} std ratio {sr:.3f}")
        for b, s in bands.items():
            d = (obs[:, j][:, k] - era[:, j][:, k])[s]; okb = np.isfinite(d) & (np.abs(d) < (15 if v == "T" else 30))
            mu = d[okb].mean() if okb.sum() else np.nan; line += f"  {b} {mu:+.2f}"
            if okb.sum() >= 2000 and abs(mu) >= 0.5: flags.append(f"{v} {lo}-{hi} {b} mean dep {mu:+.2f} (n {okb.sum()})")
        print(line)
print("FLAGGED:", len(flags)); print("\n".join(flags)); print("GX26", "PASS" if not flags else "FLAGS -> follow-up")
