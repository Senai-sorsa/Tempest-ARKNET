"""Independent check of the hemisphere sign fault: corr(z_v, z_T) by latitude and lead against the served copula, and joint-event rates.
z = (err + mu) / sd made normal by rank within lead bin and hemisphere, so marginal misfit cannot create the effect."""
import os, numpy as np
from scipy.stats import norm, rankdata
from tempest.profiles.to_heights import HEIGHTS as H
from tempest.output.global_forecast import GlobalForecast
G = GlobalForecast("models/global/modeF_v2_full"); C = np.asarray(G.C)
b1, b2 = (H <= 2000), (H <= 2000); iv, iT = 44 + np.flatnonzero(b1), 88 + np.flatnonzero(b2)
col = np.r_[iv, iT]; nv = len(iv)
for year in (2021, 2022):
    Z, L, la, vt = [], [], [], []
    for m in range(1, 13):
        with np.load(f"{os.environ['FC']}/cube_{year}{m:02d}.npz") as z:
            r = (z["err"][..., col].astype("f4") + z["mu"][..., col]) / z["sd"][..., col]
            Z.append(np.stack([r[..., :nv].mean(-1), r[..., nv:].mean(-1)], -1)); L.append(z["lead_h"]); lat = z["lat"]; vt.append(z["vi"] + 100 * m)
    Z, L, vt = map(np.concatenate, (Z, L, vt))
    for lo, hi, b in ((18, 72, 1), (90, 144, 2), (162, 240, 3)):
        S = C[b][np.ix_(col, col)]; w = np.r_[np.ones(nv) / nv, np.zeros(len(iT))]; q = np.r_[np.zeros(nv), np.ones(len(iT)) / len(iT)]
        rho = w @ S @ q / np.sqrt((w @ S @ w) * (q @ S @ q)); k = (L >= lo) & (L <= hi)
        for name, p, s in (("N20-90", lat > 20, 1), ("S20-90", lat < -20, -1), ("tropics", abs(lat) <= 20, 1)):
            x = Z[k][:, p]; t = np.repeat(vt[k], p.sum()); x = x.reshape(-1, 2); ok = np.isfinite(x).all(1); x = x[ok]; t = t[ok]
            g = np.stack([norm.ppf((rankdata(x[:, i]) - .5) / len(x)) for i in (0, 1)], -1); g[:, 0] *= s
            hit = (g > norm.ppf(.8)).all(1); u = np.random.default_rng(0).standard_normal((2, 2_000_000)); r0 = s * rho
            told = ((u[0] > norm.ppf(.8)) & (r0 * u[0] + np.sqrt(1 - r0 ** 2) * u[1] > norm.ppf(.8))).mean()
            days, inv = np.unique(t, return_inverse=True); num, den = np.bincount(inv, hit), np.bincount(inv)
            j = np.random.default_rng(1).integers(0, len(days), (500, len(days))); ci = np.quantile(num[j].sum(1) / den[j].sum(1), [.025, .975]) / told
            print(year, f"bin{b}", f"{name:8s} corr(poleward v,T) {np.corrcoef(g.T)[0,1]:+.2f} served {r0:+.2f} | seen/told {hit.mean()/told:.2f} [{ci[0]:.2f}, {ci[1]:.2f}]", flush=True)
