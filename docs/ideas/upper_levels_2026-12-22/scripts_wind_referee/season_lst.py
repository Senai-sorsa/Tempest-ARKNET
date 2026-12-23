"""Fixed seasonal T mistake left above 34 km after the s1.177 curve. Usage: season_lst.py <lid_cols.npz>
ONE REPAIR of season_fix.py (set after its log, before this run): SABER local time is locked to the season (60-day turns), so the season map may hold a daily-cycle mistake.
The fit gets local-solar-time terms too (24 h and 12 h, each x Legendre 0-3 of latitude): arm name + "t" serves season + daily terms, without "t" only the season part. Same rule. Nights (19-05 h) of SABER DEV shown too.
Fit on SABER 2016-21 only: smooth latitude (Legendre 0-5) x season (0, 1, 2 cycles) ridge on the residual after the curve; weight on rows cos(lat); ridge strength
picked by leaving one YEAR out inside 2016-21 (grid .03 .1 .3 1 3 10). Arms:
 sea   curve + season map, all levels        sea48 same but nothing below 45 km, half at 46 (as the curve)       hemi  season map made mirror-symmetric (south = north shifted 6 months)
RULE (before the run). An arm passes if it beats the curve alone by >= 2 % in T CRPS 36-70 km on SABER DEV 2022-23 with CI below 0, AND is not worse on lidar 2000-21
(sites equal, upper CI below +1 %), AND no 10 km band is worse than the curve by over 1 % on either. Best passing arm by the leave-a-year-out score, not by DEV."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import ZO, load, predict, crps_g, boot_ratio, bi, BANDS, np
from numpy.polynomial import legendre as leg
HD = os.path.dirname(os.path.abspath(__file__)); CR = np.load(os.path.join(HD, "curve_fit.npz"))["curve"]; RW = np.where(ZO < 45000, 0, np.where(ZO < 47000, .5, 1.)); H = ZO / 1e3
def F(d, hemi=False):
    la, a = d["lat"].astype(float), 2 * np.pi * d["doy"].astype(float) / 365.25
    if hemi: a = np.where(la < 0, a + np.pi, a); la = abs(la)
    P = leg.legvander(np.sin(np.radians(la)), 5); S = np.stack([np.ones_like(a), np.cos(a), np.sin(a), np.cos(2 * a), np.sin(2 * a)], 1); h = 2 * np.pi * np.asarray(d["lst"], float) / 24; P3 = leg.legvander(np.sin(np.radians(d["lat"].astype(float))), 3); Q = np.stack([np.cos(h), np.sin(h), np.cos(2 * h), np.sin(2 * h)], 1)
    return np.concatenate([(P[:, :, None] * S[:, None]).reshape(len(a), -1), (P3[:, :, None] * Q[:, None]).reshape(len(a), -1)], 1)
def prep(d):
    d["lst"] = (d["hour"].astype(float) + d["lon"] / 15) % 24
    _, m, s = predict(d); d["mu"], d["sd"] = m[:, 0].astype(float) + CR, s[:, 0].astype(float); d["y"] = np.where((d["y"] > 150) & (d["y"] < 320), d["y"], np.nan); return d
fit = prep(load("saber", 2016, 2021)); W0 = np.cos(np.radians(fit["lat"].astype(float))); R0 = fit["y"] - fit["mu"]; G = np.isfinite(R0).all(1); yr = fit["year"]
def solve(X, R, w, lam): m = (w[:, None] * X).sum(0) / w.sum(); m[0] = 0; Xc = X - m; A = (Xc * w[:, None]).T @ Xc / w.sum(); D = np.diag(np.maximum(np.diag(A), 1e-9)); return m, np.linalg.solve(A + lam * D, (Xc * w[:, None]).T @ R / w.sum())
ok = bi(36, 70); FIT = {}
for hemi in (False, True):
    X = F(fit, hemi); best = None
    for lam in (.03, .1, .3, 1, 3, 10):
        s = 0
        for y in np.unique(yr): a, b = G & (yr != y), G & (yr == y); m, B = solve(X[a], R0[a], W0[a], lam); s += crps_g(fit["y"][b], fit["mu"][b] + (X[b] - m) @ B, fit["sd"][b])[:, ok].sum()
        s /= G.sum() * ok.sum(); best = min(best or (9e9,), (s, lam))
    b0 = crps_g(fit["y"][G], fit["mu"][G], fit["sd"][G])[:, ok].mean(); FIT[hemi] = solve(X[G], R0[G], W0[G], best[1]); print(f"hemi {hemi}: ridge {best[1]}, leave-a-year-out change {100 * (best[0] / b0 - 1):+.1f} %")
def app(d, k): h = k.startswith("hemi"); m, B = FIT[h]; Z0 = F(d, h) - m; n = 30; return (Z0 @ B if k.endswith("t") else Z0[:, :n] @ B[:n]) * (RW if k == "sea48" else 1)
def report(n, d, site=None):
    base = crps_g(d["y"], d["mu"], d["sd"]); Bq = np.nanmean(base[:, ok], 1); W1 = np.ones(len(Bq))
    if site is not None: u, i, c = np.unique(site, return_inverse=True, return_counts=True); W1 = (1 / c)[i]
    old = np.nanmean(crps_g(d["y"], d["mu"] - CR, d["sd"])[:, ok], 1); r = boot_ratio(Bq * W1, old * W1, d["day"]); print(f"\n== {n}: n {len(Bq)}; curve against served {r[0]:+.1f}; arms against the curve, 36-70 km | bands")
    for k in ("sea", "seat", "hemi", "hemit"):
        q = crps_g(d["y"], d["mu"] + app(d, k), d["sd"]); Q = np.nanmean(q[:, ok], 1); r = boot_ratio(Q * W1, Bq * W1, d["day"]); t = []
        for l, h in BANDS: x, y = q[:, bi(l, h)], base[:, bi(l, h)]; e = np.isfinite(x) & np.isfinite(y); t.append(100 * ((x * W1[:, None])[e].sum() / (y * W1[:, None])[e].sum() - 1))
        print(f"  {k:6s} {r[0]:+6.1f} [{r[1]:+.1f}, {r[2]:+.1f}] |" + "".join(f" {v:+6.1f}" for v in t) + ("" if site is None else " | " + "  ".join(f"{s} {100 * (np.nansum(Q[site == s]) / np.nansum(Bq[site == s]) - 1):+.1f}" for s in u)))
S = prep(load("saber", 2022, 2023)); report("SABER DEV", S)
nt = (S["lst"] > 19) | (S["lst"] < 5); report("SABER DEV nights", {k: v[nt] for k, v in S.items() if len(v) == len(nt)})
hs = (abs(S["lat"]) > 50) & (((S["month"] + 6 * (S["lat"] < 0)) % 12 >= 4) & ((S["month"] + 6 * (S["lat"] < 0)) % 12 <= 9)); report("SABER DEV, summer half, > 50 deg", {k: v[hs] for k, v in S.items() if len(v) == len(hs)})
L = dict(np.load(sys.argv[1])); L["y"] = L["T"][:, 1:22].astype(float); L = prep(L); N = load("lidar", 2019, 2021); N["site"] = np.where(N["lat"] > 45.5, "hohenpeissenberg", "haute.provence"); N = prep(N)
J = {k: np.concatenate([L[k], N[k]]) for k in ["site", "y", "mu", "sd", "lat", "doy", "day", "year", "lst"]}; report("LIDAR 2000-21", J, J["site"])
print("\nmap at 60 km, K: rows lat -75..75 by 25, cols Jan Apr Jul Oct"); j = int(np.argmin(abs(H - 60)))
for la in range(-75, 76, 25): print(f"{la:4d}", app({"lat": np.full(4, la), "doy": np.array([15, 105, 196, 288]), "lst": np.zeros(4)}, "sea")[:, j].round(1))
