"""TEST B: serve one T correction when the instruments disagree. Fit <= 2021; DEV 2022-23 look only (rows printed).
Tables: 30-term latitude x season ridge (0.01) on instrument - net mean, SABER and MLS 2016-21. Referee offset: mean lidar - SABER by
level over the 4 sites and all months, 2002-21 (a_referee.npz), times c chosen on lidar 2019-21 from (0,.25,.5,.75,1).
Arms: net | saber | mls | cons = mean of the two | repl = the smaller of the two where both have one sign, else 0 | cons+dark = cons with
variance fitted on both labs pooled | qavg = average of the quantiles of the saber and mls Gaussians (mean of means, mean of sds) |
ref = saber + c * offset | ref-1site = same with the offset from the 3 sites other than the main DEV site.
sd factor by level: 2020-21 with 2016-19 tables, on SABER (net keeps its own; cons, repl, dark on both labs pooled).
PASS cons+dark / repl / qavg: lidar DEV T CRPS 36-70 km below the net (CI < 0), SABER and MLS not worse than +1 %, coverage nearer 0.90
on all three. PASS ref: lidar DEV better than saber (CI < 0) with ref-1site too. BREAKTHROUGH: >= 5 % better than the net on lidar and
no instrument worse than +1 %."""
import sys
sys.path.insert(0, "../scripts_upper_34_80")
from common import *
from common import ZX, ZO, crps_g, boot_ratio, bi, BANDS, np, os
from e1_correct import Ridge, prep, sel
D = "docs/ideas/upper_levels_2026-12-22/scripts_other_fields/"
z = np.load(D + "a_referee.npz"); ok = z["r_inst"] == "saber"
sites = np.unique(z["r_site"][ok]); by = {s: -np.nanmean(z["r_d"][ok & (z["r_site"] == s)][:, 1:22], 0) for s in sites}
off = np.mean(list(by.values()), 0); off1 = np.mean([v for k, v in by.items() if k != "haute.provence"], 0)
print("lidar - SABER offset by level", " ".join("%.1f" % x for x in off)); print("same without the main DEV site ", " ".join("%.1f" % x for x in off1))
S, M = prep("saber", 2016, 2021), prep("mls", 2016, 2021); S, M = sel(S, S["ok"]), sel(M, M["ok"])
T = {}
for tag, f in (("fit", lambda d: sel(d, d["year"] <= 2019)), ("all", lambda d: d)):
    T[tag] = [Ridge(f(d)["Fb"], (d["y"] - d["mu"])[d["year"] <= 2019] if tag == "fit" else d["y"] - d["mu"], .01) for d in (S, M)]


def arms(d, tag, c):
    a, b = (r(d["Fb"]) for r in T[tag]); m = d["mu"]
    return {"net": m, "saber": m + a, "mls": m + b, "cons": m + (a + b) / 2, "repl": m + np.where(a * b > 0, np.sign(a) * np.minimum(abs(a), abs(b)), 0), "ref": m + a + c * off, "ref-1site": m + a + c * off1}


L = prep("lidar", 2019, 2021); mm = bi(36, 70)
c = min((0, .25, .5, .75, 1), key=lambda c: np.nanmean((L["y"] - arms(L, "all", c)["ref"])[:, mm] ** 2)); print("c chosen on lidar 2019-21:", c, "rows", len(L["y"]))
s2, m2 = sel(S, S["year"] >= 2020), sel(M, M["year"] >= 2020); As, Am = arms(s2, "fit", c), arms(m2, "fit", c)
zs = lambda d, m: (((d["y"] - m) / d["sd"]) ** 2).mean(0)
k = {n: np.sqrt(zs(s2, As[n])) for n in As}; k["mls"] = np.sqrt(zs(m2, Am["mls"])); k["net"] = np.ones(21); k["ref"] = k["ref-1site"] = k["saber"]
k["cons+dark"] = np.sqrt((zs(s2, As["cons"]) + zs(m2, Am["cons"])) / 2); k["repl"] = np.sqrt((zs(s2, As["repl"]) + zs(m2, Am["repl"])) / 2); k["qavg"] = (k["saber"] + k["mls"]) / 2; k["net+dark"] = np.sqrt((zs(s2, As["net"]) + zs(m2, Am["net"])) / 2)
for kind in ("lidar", "saber", "mls"):
    d = prep(kind, 2022, 2023); A = arms(d, "all", c); A["cons+dark"] = A["qavg"] = A["cons"]; A["net+dark"] = A["net"]
    C = {n: np.where(np.isfinite(d["y"]), crps_g(d["y"], A[n], k[n] * d["sd"]), np.nan) for n in A}
    print(f"\nDEV {kind} n {len(d['y'])}: change of CRPS % 36-70 km against net [CI] | bands | cover90 bands | against saber")
    P = {n: np.nanmean(v[:, mm], 1) for n, v in C.items()}
    for n in ("net", "net+dark", "saber", "mls", "cons", "cons+dark", "repl", "qavg", "ref", "ref-1site"):
        cv = np.where(np.isfinite(d["y"] - A[n]), abs(d["y"] - A[n]) < 1.645 * k[n] * d["sd"], np.nan)
        print(f"  {n:10s} %6.1f [%6.1f, %6.1f] |" % boot_ratio(P[n], P["net"], d["day"]), " ".join("%6.1f" % (100 * np.nanmean(C[n][:, bi(*B)]) / np.nanmean(C["net"][:, bi(*B)]) - 100) for B in BANDS), "|", " ".join("%.2f" % np.nanmean(cv[:, bi(*B)]) for B in BANDS), "| %6.1f [%6.1f, %6.1f]" % boot_ratio(P[n], P["saber"], d["day"]))
