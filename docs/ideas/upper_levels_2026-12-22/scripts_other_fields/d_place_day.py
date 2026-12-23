"""TESTS D and E on T, fit SABER 2016-21, choice of strengths inside it (2016-19 -> 2020-21), DEV 2022-23 look only.
Baseline tab: net + 30-term latitude x season table, sd = net sd x level factor.
D1 station: + longitude waves 1-2 x latitude (4 terms) x season (5): 80 terms, ridge chosen.  D2 cell: + credibility cells 15 deg x 45 deg x 3 months,
 weight n/(n+k), k chosen.  D3 walk: + mean SABER-tab error by 20-deg band of the last sampled year (year before the row), weight chosen.
E1 day: sd from a ridge on the net's inputs (log error^2) instead of net sd.  E2: E1 but on SABER and MLS errors pooled.
PASS: 36-70 km CRPS better than tab, CI < 0, on SABER DEV and on MLS DEV (MLS debiased by its own 2016-21 table so that only place and day
structure counts). BREAKTHROUGH >= 5 %. One repair allowed for the best."""
import sys
sys.path.insert(0, "../scripts_upper_34_80")
from common import *
from common import crps_g, boot_ratio, bi, BANDS, np
from numpy.polynomial import legendre as leg
from e1_correct import Ridge, prep, sel
S, M = prep("saber", 2016, 2021), prep("mls", 2016, 2021); S, M = sel(S, S["ok"]), sel(M, M["ok"]); mm = bi(36, 70)


def lonf(d):
    P = leg.legvander(np.sin(np.deg2rad(d["lat"].astype(float))), 3); a = 2 * np.pi * d["doy"].astype(float) / 365.25; l = np.deg2rad(d["lon"].astype(float))
    A = np.stack([a * 0 + 1, np.cos(a), np.sin(a), np.cos(2 * a), np.sin(2 * a)], 1); W = np.stack([np.cos(l), np.sin(l), np.cos(2 * l), np.sin(2 * l)], 1)
    return (P[:, :, None, None] * A[:, None, :, None] * W[:, None, None] * np.abs(np.cos(np.deg2rad(d["lat"])))[:, None, None, None]).reshape(len(a), -1)


cid = lambda d: (np.clip((d["lat"] + 90) // 15, 0, 11) * 32 + ((d["lon"] + 180) % 360) // 45 * 4 + d["month"] // 3).astype(int)
band = lambda d: np.clip((d["lat"] + 90) // 20, 0, 8).astype(int)


def fit(a):
    t = Ridge(a["Fb"], a["y"] - a["mu"], .01); return t, a["y"] - a["mu"] - t(a["Fb"])


def add(a, e, d, kind, k, hist=None):
    if kind == "station": return Ridge(lonf(a), e, k)(lonf(d))
    if kind == "cell":
        n = np.bincount(cid(a), minlength=384)[:, None]; s = np.stack([np.bincount(cid(a), e[:, j], 384) for j in range(21)], 1); return (s / (n + k))[cid(d)]
    o = np.zeros_like(d["y"])
    for y in np.unique(d["year"]):
        q = hist["year"] == y - 1
        for b in range(9):
            g = q & (band(hist) == b); h = (d["year"] == y) & (band(d) == b)
            if g.sum() > 20: o[h] = k * hist["e"][g].mean(0)
    return o


a, b = sel(S, S["year"] <= 2019), sel(S, S["year"] >= 2020); t0, ea = fit(a); rb = b["y"] - b["mu"] - t0(b["Fb"]); grid = {"station": (.01, .03, .1, .3, 1, 3), "cell": (5, 10, 20, 40, 80, 320), "walk": (0, .25, .5, .75, 1)}
Hs = {"year": np.concatenate([a["year"], b["year"]]), "e": np.concatenate([ea, rb]), "lat": np.concatenate([a["lat"], b["lat"]])}
K, Ab = {}, {"tab": 0 * rb}
for n, g in grid.items():
    K[n] = min(g, key=lambda k: ((rb - add(a, ea, b, n, k, Hs))[:, mm] ** 2).mean()); Ab[n] = add(a, ea, b, n, K[n], Hs)
print("chosen", K, "| mean square error on 2020-21 against tab %:", {n: round(100 * ((rb - v)[:, mm] ** 2).mean() / (rb[:, mm] ** 2).mean() - 100, 2) for n, v in Ab.items()})
F = {n: np.sqrt((((rb - v) / b["sd"]) ** 2).mean(0)) for n, v in Ab.items()}
tm, _ = fit(sel(M, M["year"] <= 2019)); mb = sel(M, M["year"] >= 2020); resM = mb["y"] - mb["mu"] - tm(mb["Fb"])
X = lambda d: np.concatenate([d["Fs"], np.log(d["sd"])], 1); lam = .1


def sdr(P):
    F_, E = np.concatenate([x for x, _ in P]), np.concatenate([y for _, y in P]); r = Ridge(F_, np.log(E ** 2 + .5), lam); f = np.sqrt(((E / np.exp(.5 * r(F_))) ** 2).mean(0)); return lambda d: np.exp(.5 * r(X(d))) * f


sE = {"day": sdr([(X(b), rb)]), "day2": sdr([(X(b), rb), (X(mb), resM)])}; fM = np.sqrt(((resM / mb["sd"]) ** 2).mean(0))
tS, eS = fit(S); tM, _ = fit(M)
ds = prep("saber", 2022, 2022); ds = sel(ds, ds["ok"]); H = {"year": np.concatenate([S["year"], ds["year"]]), "lat": np.concatenate([S["lat"], ds["lat"]]), "e": np.concatenate([eS, ds["y"] - ds["mu"] - tS(ds["Fb"])])}
for kind, tt in (("saber", tS), ("mls", tM)):
    d = prep(kind, 2022, 2023); d = sel(d, d["ok"]); r = d["y"] - d["mu"] - tt(d["Fb"])
    f0 = F["tab"] if kind == "saber" else fM; Q = {"tab": crps_g(r, 0, f0 * d["sd"])}
    for n in grid: Q[n] = crps_g(r, add(S, eS, d, n, K[n], H), (F[n] if kind == "saber" else fM) * d["sd"])
    for n, g in sE.items(): Q[n] = crps_g(r, 0, g(d))
    print(f"DEV {kind} n {len(r)} tab CRPS {Q['tab'][:, mm].mean():.3f} K")
    for n in Q: print(f"  {n:8s} %6.2f [%6.2f, %6.2f] |" % boot_ratio(Q[n][:, mm].mean(1), Q["tab"][:, mm].mean(1), d["day"]), " ".join("%6.2f" % (100 * Q[n][:, bi(*B)].mean() / Q["tab"][:, bi(*B)].mean() - 100) for B in BANDS))
