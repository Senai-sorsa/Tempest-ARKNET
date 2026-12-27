"""V3-11 (docs/plans/V3_WORKPLAN.md): 18 km seam T bias diagnostic + correction for the climate-mode V2 stack.
The +1.86 K warm 18 km bias (docs/results/GLOBAL_STRAT_EXT.md) was measured on the old global model (global_model.npz, 2024-25).
Here: V2 final (mix(shrink(raw))) T bias / cov90 / spread by level 12-18 km on B5 2019-21 and DEV 2022-23, then an opt-in
shift candidate X - a * bias_B5 above 12 km with a fit on 2021 using the 2019-20 bias (no DEV). Rule (set before): DEV T 15-18 km
|bias| halved with cov90 >= 0.80.   python -I scripts/global/v3_11_seam.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
os.chdir(ROOT)
import numpy as np
import v3_10_lowwind as L, earthgram_global as EG
H = L.H
print("H top:", H[-12:])
B = "data/kit/rebuild/"; D = "data/kit/cmp/"
for nm, args, yrs in (("B5", (B+"b5_gx22le_s100.npz", B+"b5_clim_le2018.npz", B+"b5_truth.npz", B+"b5_cases.csv"), (2019,2020,2021)),
                      ("DEV", (D+"cmp_v2raw.npz", D+"cmp_clim.npz", D+"cmp_truth.npz", D+"cmp_cases.csv"), (2022,2023))):
    c, raw, C, y = L.load(*args, yrs); F = L.final(raw, C)
    for src, X in (("raw", raw), ("final", F), ("clim", C)):
        x, t = X["T"], y["T"]
        mu = np.nanmean(x, 1); sd = np.nanstd(x, 1)
        lo, hi = np.nanpercentile(x, 5, 1), np.nanpercentile(x, 95, 1)
        row = []
        for j in range(len(H)):
            if H[j] < 12000: continue
            ok = np.isfinite(t[:, j]) & np.isfinite(mu[:, j])
            b = np.mean(mu[ok, j] - t[ok, j]); cv = np.mean((t[ok, j] >= lo[ok, j]) & (t[ok, j] <= hi[ok, j]))
            row.append(f"{H[j]/1000:.1f}:{b:+.2f}/{cv:.2f}/{np.mean(sd[ok,j]):.2f}")
        print(nm, src, " ".join(row))

cb, rb, clb, yb = L.load(B+"b5_gx22le_s100.npz", B+"b5_clim_le2018.npz", B+"b5_truth.npz", B+"b5_cases.csv", (2019,2020,2021))
cb, rb, clb, yb = L.load(B+"b5_gx22le_s100.npz", B+"b5_clim_le2018.npz", B+"b5_truth.npz", B+"b5_cases.csv", (2019,2020,2021))
Fb = L.final(rb, clb)
bias = np.nanmean(np.nanmean(Fb["T"], 1) - yb["T"], 0)
c, raw, C, y = L.load(D+"cmp_v2raw.npz", D+"cmp_clim.npz", D+"cmp_truth.npz", D+"cmp_cases.csv", (2022,2023))
F = L.final(raw, C); J = (H >= 15000) & (H <= 18000)
def stats(X):
    mu = np.nanmean(X, 1); lo, hi = np.nanpercentile(X, 5, 1), np.nanpercentile(X, 95, 1); t = y["T"]
    ok = np.isfinite(t)
    b = np.nanmean(np.where(ok, mu - t, np.nan)[:, J]); cv = np.nanmean(np.where(ok, (t >= lo) & (t <= hi), np.nan)[:, J])
    cr = np.nanmean(EG.crps(X, t)[:, J]); return b, cv, cr
print("DEV T 15-18 km  base bias/cov90/crps:", ["%.3f" % s for s in stats(F["T"])])
for nm, sh in (("full B5 bias", bias), ("half B5 bias", 0.5 * bias)):
    X = F["T"] - np.where(H >= 12000, sh, 0)[None, None]
    print(nm, ["%.3f" % s for s in stats(X)])
yr = cb.year.to_numpy(); J12 = H >= 12000
b1920 = np.nanmean((np.nanmean(Fb["T"], 1) - yb["T"])[yr <= 2020], 0)
m21 = yr == 2021; t21 = yb["T"][m21]; X21 = Fb["T"][m21]
best = None
for a in np.arange(0, 1.01, 0.1):
    X = X21 - np.where(J12, a * b1920, 0)[None, None]
    b = abs(np.nanmean((np.nanmean(X, 1) - t21)[:, J])); cr = np.nanmean(EG.crps(X, t21)[:, J])
    print(f"a {a:.1f}: 2021 |bias| {b:.3f} crps {cr:.4f}")
    if best is None or cr < best[1] - 1e-6: best = (a, cr)
print("per-year B5 bias 15-18:", [round(float(np.nanmean((np.nanmean(Fb['T'],1)-yb['T'])[yr==q][:, J])),3) for q in (2019,2020,2021)])
a = best[0]; X = F["T"] - np.where(J12, a * bias, 0)[None, None]
print(f"chosen a {a:.1f} (2021 CRPS) -> DEV", ["%.3f" % s for s in stats(X)])
