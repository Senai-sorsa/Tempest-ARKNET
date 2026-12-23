"""I1 (info, read-only, CPU): how Mode F skill decays with lead on GEFS 2019, to design the 240-384 h retrain.
Arms P = dp6_G (plain), Q = dp6_G_clim (clim prior, clim <= 2015). Per day bin (0-1 ... 9-10 d) x var x height band: CRPS of the raw
forecast (MAE), the clim Gaussian (clim_1deg_le2015), P and Q; spread/skill (RMSE / RMS sd) of P and Q. Linear fit of
log(CRPS_Q / CRPS_clim) on lead over 5-10 d, extrapolated to 16 d.
Decision rule (set before): if the extrapolated Q/clim ratio at 16 d is >= 0.99 in >= 12/16 var x band cells, days 11-16 are
near-climatology and a clim-ramp router is enough there; otherwise the retrain needs long-lead training rows (reforecast)."""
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

CLIM = cg.load("results/MF_global/clim_1deg_le2015.npz")
z = np.load("data/train/dp6_gefs_rows.npz")
k = z["year"] == 2019
r = {n: z[n][k] for n in ("fc", "fc_lag", "obs", "lead_h", "valid", "lat", "lon", "oro")}
r["fc"] = r["fc_lag"]  # GEFS arms (dp6_gefs arm G) take the GEFS forecast as fc; fixed 2026-12-11
obs = r["obs"].astype(np.float64); fc = r["fc"].astype(np.float64); y = obs - fc
K = len(D.PROFILE) * D.NH
cmu, csd = cg.predict(CLIM, r["lat"], r["lon"], np.asarray(r["valid"], "datetime64[h]"))
cmu, csd = cmu[:, :K].astype(np.float64), np.maximum(csd[:, :K], 1e-3).astype(np.float64)
arms = {}
for nm, f in (("P", "dp6_G"), ("Q", "dp6_G_clim")):
    ck = torch.load(f"results/MF_global/{f}.pt", weights_only=False)
    mu, sd = mg.predict(ck, mg.lag_inputs(r, False, CLIM if ck.get("clim") else None))
    arms[nm] = (mu.astype(np.float64), sd.astype(np.float64))
C = {"raw": np.abs(y), "clim": crps_g(cmu, csd, obs)}
for nm, (mu, sd) in arms.items():
    C[nm] = crps_g(mu, sd, y)
day = np.minimum((r["lead_h"] - 1) // 24, 9)
lead_mid = np.arange(10) * 24 + 12
print(f"I1 GEFS 2019, n {len(y):,} rows; CRPS ratio to clim per day bin (Q/clim, P/clim, raw/clim) and spread/skill (P, Q)")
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
