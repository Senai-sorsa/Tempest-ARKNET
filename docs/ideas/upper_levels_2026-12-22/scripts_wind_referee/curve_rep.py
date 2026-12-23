"""Does F1a carry the MLS height pattern, and does taking out one height curve help on instruments not used in the fit? Usage: curve.py <lid_cols.npz>
Every curve is fitted on SABER 2016-21 only. Arms (same F1a sd, mean moved):
 curve  21 numbers, one per level (mean SABER minus F1a, cos-lat weighted)      half   half of it
 bias   the old 30-term latitude x season correction (e1_correct.py, ridge .3)
 mlspat one number: a x (MLS minus SABER by height, 2016-21, both against F1a), a fitted on SABER
RULE (before the run). PASS for an arm: T CRPS 36-70 km at least 5 % better on SABER DEV and on lidar 2000-2021 (each site the same weight), CI below 0 on both, at least 3 of 4 sites better, no 10 km band worse by over 1 % on the lidar mean. MLS reported only.
ONE REPAIR (set after curve.log, before this run): the curve is 0 up to 44 km, half at 46 km, full from 48 km ("rep"; "repk" = rep with one sd factor per level
fitted on SABER 2016-21, reported). Same rule. Density: hydrostatic ln rho error on SABER / MLS DEV, constant sd per level (rms of the error on 2016-21).
Also report: lidar before Aug 2004 (when MLS did not exist) and by site."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import ZO, load, predict, crps_g, boot_ratio, bi, BANDS, np
from numpy.polynomial import legendre as leg
def F(d):
    P = leg.legvander(np.sin(np.radians(d["lat"].astype(float))), 5); a = 2 * np.pi * d["doy"].astype(float) / 365.25
    S = np.stack([np.ones_like(a), np.cos(a), np.sin(a), np.cos(2 * a), np.sin(2 * a)], 1); return (P[:, :, None] * S[:, None]).reshape(len(a), -1)
def prep(d):
    _, m, s = predict(d); d["mu"], d["sd"] = m[:, 0].astype(float), s[:, 0].astype(float); d["y"] = np.where((d["y"] > 150) & (d["y"] < 320), d["y"], np.nan); return d
fit = prep(load("saber", 2016, 2021)); mf = prep(load("mls", 2016, 2021)); w = np.cos(np.radians(fit["lat"].astype(float)))[:, None]
def mean(d):
    r = d["y"] - d["mu"]; q = np.cos(np.radians(d["lat"].astype(float)))[:, None] * np.isfinite(r); return np.nansum(r * q, 0) / q.sum(0)
C, M = mean(fit), mean(mf); pat = C - M; a = (C @ pat) / (pat @ pat)
X = F(fit); m0, s0 = X.mean(0), X.std(0) + 1e-9; A = (X - m0) / s0; R = fit["y"] - fit["mu"]; g = np.isfinite(R).all(1); A, R = A[g], R[g]; b0 = R.mean(0); W = np.linalg.solve(A.T @ A + .3 * len(A) * np.eye(A.shape[1]), A.T @ (R - b0))
print("km             ", (ZO / 1000).astype(int)); print("SABER - F1a    ", C.round(1)); print("MLS   - F1a    ", M.round(1)); print(f"SABER - MLS     {pat.round(1)}\nF1a's offset is {a:.2f} x (SABER-MLS); corr {np.corrcoef(C[:15], pat[:15])[0,1]:+.2f} at 36-64 km")
RW = np.where(ZO < 45000, 0, np.where(ZO < 47000, .5, 1.)); CR = C * RW
ARM = {"curve": lambda d: C, "rep": lambda d: CR, "repk": lambda d: CR, "bias": lambda d: b0 + (F(d) - m0) / s0 @ W}
from scipy.optimize import minimize_scalar
KS = np.array([minimize_scalar(lambda k: np.nanmean(crps_g(fit["y"][:, j], fit["mu"][:, j] + CR[j], k * fit["sd"][:, j])), bounds=(.5, 4), method="bounded").x for j in range(21)]); print("sd factor      ", KS.round(2)); print("repaired curve ", CR.round(1))
def bands(d, x): return [x[:, bi(l, h)] for l, h in BANDS]
def report(n, d, site=None):
    ok = bi(36, 70); base = crps_g(d["y"], d["mu"], d["sd"]); B = np.nanmean(base[:, ok], 1); W1 = np.ones(len(B))
    if site is not None:
        u, i, c = np.unique(site, return_inverse=True, return_counts=True); W1 = (1 / c)[i]
    print(f"\n== {n}: n {len(B)}; T CRPS change % 36-70 km [CI] | bands 36-46 48-56 58-66 68-76" + (" | sites" if site is not None else ""))
    for k, f in ARM.items():
        q = crps_g(d["y"], d["mu"] + f(d), d["sd"] * (KS if k == "repk" else 1)); Q = np.nanmean(q[:, ok], 1); r = boot_ratio(Q * W1, B * W1, d["day"]); t = []
        for x, y in zip(bands(d, q), bands(d, base)):
            e = np.isfinite(x) & np.isfinite(y); t.append(100 * ((x * W1[:, None])[e].sum() / (y * W1[:, None])[e].sum() - 1))
        print(f"  {k:7s} {r[0]:+6.1f} [{r[1]:+.1f}, {r[2]:+.1f}] |" + "".join(f" {v:+6.1f}" for v in t) + ("" if site is None else " | " + "  ".join(f"{s} {100 * (np.nansum(Q[site == s]) / np.nansum(B[site == s]) - 1):+.1f}" for s in u)))
report("SABER DEV 2022-23", prep(load("saber", 2022, 2023))); report("MLS DEV 2022-23", prep(load("mls", 2022, 2023)))
L = dict(np.load(sys.argv[1])); L["y"] = L["T"][:, 1:22].astype(float); L = prep(L); N = load("lidar", 2019, 2021); N["site"] = np.where(N["lat"] > 45.5, "hohenpeissenberg", "haute.provence"); N = prep(N)
K = ["site", "y", "mu", "sd", "lat", "doy", "day", "year"]; J = {k: np.concatenate([L[k], N[k]]) for k in K}
def cut(d, q): return {k: v[q] for k, v in d.items()}
c4 = int((np.datetime64("2004-08-01") - np.datetime64("1970-01-01")).astype(int)); report("LIDAR 2000-2021, sites equal", J, J["site"]); e = J["day"] < c4
report("LIDAR before Aug 2004", cut(J, e), J["site"][e]); report("LIDAR 2005-2021", cut(J, J["day"] > c4 + 150), J["site"][J["day"] > c4 + 150])
print("\nlidar minus F1a, K, and nights:")
for s in np.unique(J["site"]):
    for n, q in (("before", e), ("after ", ~e)):
        q = q & (J["site"] == s)
        if q.sum() > 20: print(f"  {s:17s}{n} {q.sum():5d}", np.nanmean(J["y"][q] - J["mu"][q], 0).round(1))

from common import lnrho, uf
print("\nln rho, % : rms error of the served mean and of the repaired mean, bands")
for n, d in (("saber", prep(load("saber", 2022, 2023))), ("mls", prep(load("mls", 2022, 2023)))):
    T34, lp = d["X"][:, 0, uf.K34].astype(float), d["X"][:, 4, uf.K34].astype(float)
    for m, x in (("served", d["mu"]), ("rep", d["mu"] + CR)):
        e = 100 * (d["lr"] - lnrho(T34, lp, x)); print(f"  {n:5s} {m:6s} rms", [round(float(np.sqrt(np.nanmean(v ** 2))), 2) for v in bands(d, e)], "bias", [round(float(np.nanmean(v)), 2) for v in bands(d, e)])
np.savez(sys.argv[2], z=ZO, curve=CR, raw=C, sdk=KS)
