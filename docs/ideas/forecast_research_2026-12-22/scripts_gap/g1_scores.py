"""A1: served net against ERA5 on the shared sample, by lead, variable, band, zone.
CRPS, RMSE, RMS sd / RMSE, and what dull corrections fitted on 2021 give in 2022:
  D1 shift per column x lead + one scale;  D2 the same per zone.
  Variance share = 1 - MSE(corrected) / MSE(served).
Kill rule (before the run): a fault counts when the CRPS gain in 2022 has a 95 % interval above 0 and is >= 1 %.
Also the explained share of the climatological variance (harmonics per point, 2021+2022, dof corrected), for the ensemble limit."""
import numpy as np
from fclib import load, crps, VAR, BANDS, boot
from tempest.profiles.to_heights import HEIGHTS
A, B = load(2021), load(2022)
lat = np.abs(A["lat"]); Z = {"all": lat < 91, "trop": lat < 23.5, "mid": (lat >= 23.5) & (lat <= 60), "polar": lat > 60}
CO = {f"{v} {b}": np.arange(176)[s][(HEIGHTS >= lo) & (HEIGHTS <= hi)] for v, s in VAR.items() for b, (lo, hi) in BANDS.items()}
print("valid times", len(A["valid"]), len(B["valid"]), "zones", {k: int(z.sum()) for k, z in Z.items()})


def climvar():
    V = np.concatenate([A["valid"], B["valid"]]); O = np.concatenate([A["obs"], B["obs"]]).astype(np.float64)
    d = (V - V.astype("datetime64[Y]").astype(V.dtype)).astype(float) / 24 / 365.25 * 2 * np.pi; h = V.astype("datetime64[h]").astype(int) % 24 / 24 * 2 * np.pi
    X = np.stack([np.ones(len(V)), np.cos(d), np.sin(d), np.cos(2 * d), np.sin(2 * d), np.cos(h), np.sin(h)], 1)
    O = np.where(np.isfinite(O), O, np.nanmean(O, 0)); H = X @ np.linalg.pinv(X)
    O -= (H @ O.reshape(len(V), -1)).reshape(O.shape)
    return (O ** 2).sum(0) / (len(V) - 7)


cv = climvar(); out = {}
for L in range(10):
    ra, rb = (S["err"][:, L] + S["mu"][:, L] for S in (A, B)); sa, sb = A["sd"][:, L], B["sd"][:, L]
    c0 = crps(rb, sb)
    sh1 = np.nanmean(ra, (0, 1)); k1 = np.sqrt(np.nanmean((ra - sh1) ** 2, (0, 1)) / np.nanmean(sa ** 2, (0, 1)))
    r1 = rb - sh1; c1 = crps(r1, sb * k1); r2 = rb.copy(); s2 = sb.copy()
    for z in ("trop", "mid", "polar"):
        m = Z[z]; sh = np.nanmean(ra[:, m], (0, 1)); k = np.sqrt(np.nanmean((ra[:, m] - sh) ** 2, (0, 1)) / np.nanmean(sa[:, m] ** 2, (0, 1)))
        r2[:, m] -= sh; s2[:, m] *= k
    c2 = crps(r2, s2)
    for zn, m in Z.items():
        for cn, j in CO.items():
            g = lambda x: x[:, m][:, :, j]
            ms = lambda x: float(np.nanmean(g(x) ** 2)); mse = ms(rb); vc = float(np.mean(cv[m][:, j]))
            out[L, zn, cn] = [float(np.nanmean(g(c0))), mse ** .5, (ms(sb) / mse) ** .5, ms(B["err"][:, L]) ** .5, 1 - ms(r1) / mse, 1 - ms(r2) / mse,
                              *boot(g(c1), g(c0)), *boot(g(c2), g(c0)), 1 - mse / vc, ms(ra) ** .5, vc ** .5]
print("lead(d) zone cell | CRPS RMSE spread/err rawRMSE | var share removed D1 D2 % | dCRPS % D1 [CI] D2 [CI] | explained clim var | RMSE 2021 | clim sd")
for (L, z, c), v in out.items():
    print(f"{L+1:2d} {z:5s} {c:8s} | {v[0]:6.3f} {v[1]:6.3f} {v[2]:5.3f} {v[3]:6.3f} | {100*v[4]:5.1f} {100*v[5]:5.1f} | {100*(v[6]-1):+5.2f} [{100*(v[7]-1):+5.2f} {100*(v[8]-1):+5.2f}] {100*(v[9]-1):+5.2f} [{100*(v[10]-1):+5.2f} {100*(v[11]-1):+5.2f}] | {v[12]:5.2f} | {v[13]:6.3f} | {v[14]:6.2f}")
