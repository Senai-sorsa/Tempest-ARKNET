"""I3 (info, read-only, CPU): where the GEFS Mode F T 12-18 km over-confidence (I1: ss up to 1.26) sits, by lead and latitude,
and whether a per (var x band x day) sd factor fit on 2018 rows carries to 2019 (information for the retrain loss only; no
shipping variant). Arm Q = dp6_G_clim.
Decision rule (set before): (a) if ss > 1.1 is confined to |lat| < 30 (tropical tropopause) in >= 7/10 day bins, the retrain
fix is a tropopause / latitude input issue, else a general spread issue; (b) if the 2018-fit sd factor lowers 2019 T 12-18
CRPS by >= 0.5 % at 5-10 d, the retrain should add a spread term (or calibrate sd per lead); < 0.5 % = not worth it."""
import sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global", "data/kit/info"]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
from tempest.geo import clim_global as cg


def crps_g(mu, sd, y):
    from scipy.stats import norm
    z = (y - mu) / sd
    return sd * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))


assert abs(crps_g(0.0, 1.0, 0.0) - (np.sqrt(2) - 1) / np.sqrt(np.pi)) < 1e-9
H = np.asarray(D.HEIGHTS)
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
CLIM = cg.load("results/MF_global/clim_1deg_le2015.npz")
ck = torch.load("results/MF_global/dp6_G_clim.pt", weights_only=False)
z = np.load("data/train/dp6_gefs_rows.npz")
out = {}
for yr in (2018, 2019):
    k = z["year"] == yr
    r = {n: z[n][k] for n in ("fc", "fc_lag", "obs", "lead_h", "valid", "lat", "lon", "oro")}
    r["fc"] = r["fc_lag"]  # GEFS arms take the GEFS forecast as fc (dp6_gefs arm G); fixed 2026-12-11
    mu, sd = mg.predict(ck, mg.lag_inputs(r, False, CLIM))
    out[yr] = dict(y=(r["obs"] - r["fc"]).astype(np.float64), mu=mu.astype(np.float64), sd=sd.astype(np.float64),
                   day=np.minimum((r["lead_h"] - 1) // 24, 9), lat=r["lat"])
LATB = {"trop<30": (0, 30), "mid30-60": (30, 60), "pol>60": (60, 91)}
o = out[2019]
print(f"I3 GEFS Q arm; 2019 n {len(o['y']):,}, 2018 n {len(out[2018]['y']):,}")
print("(a) spread/skill by day x |lat| band (2019)")
tropic_only = {}
for vi, v in enumerate(D.PROFILE):
    for b, (lo, hi) in BANDS.items():
        cc = vi * D.NH + np.where((H >= lo) & (H < hi))[0]
        rows = []
        for ln, (a0, a1) in LATB.items():
            ss = []
            for d in range(10):
                j = (o["day"] == d) & (np.abs(o["lat"]) >= a0) & (np.abs(o["lat"]) < a1)
                ss.append(np.sqrt(((o["y"][j][:, cc] - o["mu"][j][:, cc]) ** 2).mean() / (o["sd"][j][:, cc] ** 2).mean()) if j.sum() > 50 else np.nan)
            rows.append(np.array(ss))
        ss = np.array(rows)
        if v == "T" or np.nanmax(ss) > 1.1:
            print(f"  {v}{b:5s} " + " | ".join(f"{ln} " + " ".join(f"{x:.2f}" for x in s_) for ln, s_ in zip(LATB, ss)))
        tropic_only[(v, b)] = int(((ss[0] > 1.1) & (ss[1] <= 1.1) & (ss[2] <= 1.1)).sum())
print("  day bins with ss > 1.1 only in the tropics, T 12-18:", tropic_only[("T", "12-18")], "/10")
print("(b) sd factor per var x band x day fit on 2018 (closed-form CRPS grid search), applied to 2019")
grid = np.exp(np.linspace(np.log(0.7), np.log(1.6), 37))
for vi, v in enumerate(D.PROFILE):
    for b, (lo, hi) in BANDS.items():
        cc = vi * D.NH + np.where((H >= lo) & (H < hi))[0]
        base = new = 0.0; fs = []
        for d in range(4, 10):
            f8 = out[2018]; j8 = f8["day"] == d; j9 = o["day"] == d
            c8 = [crps_g(f8["mu"][j8][:, cc], g * f8["sd"][j8][:, cc], f8["y"][j8][:, cc]).mean() for g in grid]
            g = grid[int(np.argmin(c8))]; fs.append(g)
            base += crps_g(o["mu"][j9][:, cc], o["sd"][j9][:, cc], o["y"][j9][:, cc]).mean()
            new += crps_g(o["mu"][j9][:, cc], g * o["sd"][j9][:, cc], o["y"][j9][:, cc]).mean()
        print(f"  {v}{b:5s} factors d5-10 " + " ".join(f"{x:.2f}" for x in fs) + f" | 2019 CRPS change {100 * (new / base - 1):+.2f} %")
