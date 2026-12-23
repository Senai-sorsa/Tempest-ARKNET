"""I2 (info, read-only, CPU): I1 repeated on HRES Mode F (ref_p100 plain, t49_clim_p100 clim arm; clim <= 2020), DEV 2022 rows.
Same decision rule as I1 (set before): extrapolated Q/clim at 16 d >= 0.99 in >= 12/16 cells -> near-clim by 16 d. Also: is the T 12-18 km
over-confidence (I1 GEFS spread/skill up to 1.26) present in HRES too (flag if ss > 1.1)."""
import sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global"]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
from tempest.geo import clim_global as cg

H = np.asarray(D.HEIGHTS)
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}


def crps_g(mu, sd, y):
    from scipy.stats import norm
    z = (y - mu) / sd
    return sd * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))


# self-check: CRPS of N(0,1) at 0 = (sqrt2 - 1)/sqrt(pi)
assert abs(crps_g(0.0, 1.0, 0.0) - (np.sqrt(2) - 1) / np.sqrt(np.pi)) < 1e-9

CLIM = cg.load("models/global/clim_1deg_le2020.npz")
z = np.load("data/train/mfg_rows_p100.npz")
k = z["year"] == 2022
r = {n: z[n][k] for n in ("fc", "obs", "lead_h", "valid", "lat", "lon", "oro")}
obs = r["obs"].astype(np.float64); fc = r["fc"].astype(np.float64); y = obs - fc
K = len(D.PROFILE) * D.NH
cmu, csd = cg.predict(CLIM, r["lat"], r["lon"], np.asarray(r["valid"], "datetime64[h]"))
cmu, csd = cmu[:, :K].astype(np.float64), np.maximum(csd[:, :K], 1e-3).astype(np.float64)
arms = {}
for nm, f in (("P", "ref_p100"), ("Q", "t49_clim_p100")):
    ck = torch.load(f"results/MF_global/{f}.pt", weights_only=False)
    mu, sd = mg.predict(ck, mg.lag_inputs(r, False, CLIM if ck.get("clim") else None))
    arms[nm] = (mu.astype(np.float64), sd.astype(np.float64))
C = {"raw": np.abs(y), "clim": crps_g(cmu, csd, obs)}
for nm, (mu, sd) in arms.items():
    C[nm] = crps_g(mu, sd, y)
day = np.minimum((r["lead_h"] - 1) // 24, 9)
lead_mid = np.arange(10) * 24 + 12
print(f"I2 HRES DEV 2022, n {len(y):,} rows; CRPS ratio to clim per day bin (Q/clim, P/clim, raw/clim) and spread/skill (P, Q)")
far, lines = 0, []
for vi, v in enumerate(D.PROFILE):
    for b, (lo, hi) in BANDS.items():
        cc = vi * D.NH + np.where((H >= lo) & (H < hi))[0]
        rq, rp, rr, ssp, ssq = [], [], [], [], []
        for d in range(10):
            j = day == d
            if not j.any():
                rq.append(np.nan); rp.append(np.nan); rr.append(np.nan); ssp.append(np.nan); ssq.append(np.nan); continue
            cl = C["clim"][j][:, cc].mean()
            rq.append(C["Q"][j][:, cc].mean() / cl); rp.append(C["P"][j][:, cc].mean() / cl); rr.append(C["raw"][j][:, cc].mean() / cl)
            for nm, ss in (("P", ssp), ("Q", ssq)):
                mu, sd = arms[nm]
                ss.append(np.sqrt(((y[j][:, cc] - mu[j][:, cc]) ** 2).mean() / (sd[j][:, cc] ** 2).mean()))
        rq = np.array(rq); ok = np.isfinite(rq) & (lead_mid >= 120)
        a, c0 = np.polyfit(lead_mid[ok], np.log(rq[ok]), 1)
        ext = float(np.exp(c0 + a * 384))
        far += ext >= 0.99
        lines.append(f"{v}{b:5s} Q/clim " + " ".join(f"{x:.3f}" for x in rq) + f" | ext16d {ext:.3f}"
                     f" | P/clim d10 {rp[-1]:.3f} raw/clim d10 {rr[-1]:.3f} | ss P {np.nanmin(ssp):.2f}-{np.nanmax(ssp):.2f} Q {np.nanmin(ssq):.2f}-{np.nanmax(ssq):.2f}")
print("\n".join(lines))
print(f"cells with extrapolated Q/clim >= 0.99 at 16 d: {far}/16 -> {'NEAR-CLIM: clim-ramp router enough for 11-16 d' if far >= 12 else 'NEEDS long-lead training rows'}")
