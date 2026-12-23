"""Part 2, E8-E11: member realism and extra information, all on top of the E1 'student' mean (SABER 2016-21 fit).
E8 vertical noise of the members (mean and total sd fixed, only the correlation and the wave part change):
   L6 shipped; L4; emp = correlation matrix of the 2020-21 SABER errors (coefficients from 2016-19), instrument noise taken off;
   PASS: on DEV SABER the density z-score sd is nearer 1 than L6 AND the energy score of the T column is not worse (CI) AND the
   second-difference sd is within 0.7-1.4 of SABER's.
E9 disturbed winters (|lat| > 50, Nov-Mar north / May-Sep south): per-row sd = exp(ridge on inputs) instead of the net sd; and a
   two-Gaussian mixture (wide part share and width fitted per band). PASS: CRPS lower with CI below 0 in those rows, 36-70 km.
E10 stratopause model: height, temperature and the two slopes predicted by ridge, column rebuilt. PASS: beats the student.
E11 NEW: the last satellite pass. Mean error of the student in the same 10-degree band on the previous sampled day (about 10
   days older), regressed (fit 2016-21) onto today's error. Needs an observation, so it is for launches in the next days or past dates.
   PASS: 36-70 km CRPS lower than the student with CI below 0 on DEV SABER. BREAKTHROUGH >= 5 %."""
from common import *
from common import ZO, lnrho, crps_g, boot_ratio, boot_day, bi, BANDS, np, uf
from e1_correct import Ridge, prep, sel, terms

S = prep("saber", 2016, 2021); S = sel(S, S["ok"])
D = prep("saber", 2022, 2023); D = sel(D, D["ok"])
a, b = sel(S, S["year"] <= 2019), sel(S, S["year"] >= 2020)
LAM = 0.01
Ra = a["y"] - a["mu"]
mb = b["mu"] + Ridge(a["Fs"], Ra, LAM)(b["Fs"])
R = Ridge(S["Fs"], S["y"] - S["mu"], LAM)
mD, mS = D["mu"] + R(D["Fs"]), S["mu"] + R(S["Fs"])
k = np.sqrt((((b["y"] - mb) / b["sd"]) ** 2).mean(0))
sD = k * D["sd"]
main = bi(36, 70)
# E8
noise = np.interp(ZO, [60e3, 80e3], [1.0, 2.0])
e = (b["y"] - mb)
Cv = np.cov(e.T) - np.diag(noise ** 2)
c0 = np.sqrt(np.diag(Cv)); Re = Cv / np.outer(c0, c0)
print("E8 error correlation, noise removed, lag 2 4 6 8 12 16 24 km:", " ".join("%.2f" % np.mean(np.diag(Re, j)) for j in (1, 2, 3, 4, 6, 8, 12)))
G = lambda L: np.exp(-0.5 * ((ZO[:, None] - ZO[None]) / L) ** 2) + 1e-9 * np.eye(21)
w, V = np.linalg.eigh(Re); Re = (V * np.maximum(w, 1e-6)) @ V.T; q = np.sqrt(np.diag(Re)); Re = Re / np.outer(q, q)
M = 32
rng = np.random.default_rng(0)
Z0 = rng.standard_normal((M, len(mD), 21))
d2 = lambda T: T[..., :-4] - 2 * T[..., 2:-2] + T[..., 4:]
nv = noise[:-4] ** 2 + 4 * noise[2:-2] ** 2 + noise[4:] ** 2
print("second-difference sd SABER ", " ".join("%.1f" % x for x in np.sqrt(np.maximum(d2(D["y"]).var(0) - nv, 0))[::3]))
ES, RC = {}, {}
for nm, C in (("L6", G(6e3)), ("L4", G(4e3)), ("emp", Re)):
    X = mD + sD * (Z0 @ np.linalg.cholesky(C + 1e-8 * np.eye(21)).T)
    lr = np.stack([100 * lnrho(D["T34"], D["lp"], x) for x in X])
    er = 100 * D["lr"] - lr.mean(0)
    sr = lr.std(0)
    n1 = np.mean([np.sqrt(((x - D["y"]) ** 2).mean(1)) for x in X], 0)
    n2 = np.mean([np.sqrt(((X[i] - X[(i + 1) % M]) ** 2).mean(1)) for i in range(M)], 0)
    ES[nm], RC[nm] = n1 - 0.5 * n2, crps_g(100 * D["lr"], lr.mean(0), sr).mean(1)
    print(f"  {nm:4s} d2 sd {' '.join('%.1f' % x for x in d2(X).std((0, 1))[::3])} | rho z sd by band", " ".join("%.2f" % (er[:, bi(*B)] / sr[:, bi(*B)]).std() for B in BANDS),
          "| energy vs L6 %.2f [%.2f, %.2f]" % boot_ratio(ES[nm], ES["L6"], D["day"]), "| rho CRPS vs L6 %.2f [%.2f, %.2f]" % boot_ratio(RC[nm], RC["L6"], D["day"]))
# E9
win = lambda d: (np.abs(d["lat"]) > 50) & np.where(d["lat"] > 0, np.isin(d["month"], (10, 11, 0, 1, 2)), np.isin(d["month"], (4, 5, 6, 7, 8)))
wb, wD = win(b), win(D)
base = crps_g(D["y"], mD, sD)
lv = Ridge(b["Fs"], np.log(((b["y"] - mb) / (k * b["sd"])) ** 2 + 0.05), 0.3)
f = np.exp(0.5 * lv(b["Fs"])); g = np.sqrt((((b["y"] - mb) / (k * b["sd"] * f)) ** 2).mean(0))
sH = sD * np.exp(0.5 * lv(D["Fs"])) * g
print("E9 winter rows", wD.sum(), "own sd by row, CRPS %% vs student: %.2f [%.2f, %.2f]" % boot_ratio(crps_g(D["y"], mD, sH)[wD][:, main].mean(1), base[wD][:, main].mean(1), D["day"][wD]),
      "all rows %.2f [%.2f, %.2f]" % boot_ratio(crps_g(D["y"], mD, sH)[:, main].mean(1), base[:, main].mean(1), D["day"]))


def crps_mix(z, p, s1, s2):
    from scipy.special import ndtr
    A = lambda m, s: 2 * s * np.exp(-0.5 * (m / s) ** 2) / np.sqrt(2 * np.pi) + m * (2 * ndtr(m / s) - 1)
    q = p * A(z, s1) + (1 - p) * A(z, s2)
    return q - 0.5 * (p * p * A(0, s1 * 2 ** .5) + (1 - p) ** 2 * A(0, s2 * 2 ** .5) + 2 * p * (1 - p) * A(0, (s1 * s1 + s2 * s2) ** .5))


zb = ((b["y"] - mb) / (k * b["sd"]))[wb][:, main]
opt = min((crps_mix(zb, p, s1, s2).mean(), p, s1, s2) for p in (0, .1, .2, .3, .4) for s1 in (1.2, 1.5, 2., 2.5) for s2 in (.6, .7, .8, .9, 1., 1.1))
zD = ((D["y"] - mD) / sD)[wD][:, main]
print("   mixture chosen on 2020-21: wide share %.1f widths %.1f / %.1f;" % opt[1:], "CRPS %% vs student: %.2f [%.2f, %.2f]" % boot_ratio((crps_mix(zD, *opt[1:]) * sD[wD][:, main]).mean(1), base[wD][:, main].mean(1), D["day"][wD]))
kz = lambda z: ((z / z.std()) ** 4).mean()
print("   kurtosis of winter z-scores %.2f, other rows %.2f (Gaussian 3)" % (kz(zD), kz(((D["y"] - mD) / sD)[~wD][:, main])))


# E10
def par(T):
    i = np.clip(np.argmax(T[:, :16], 1), 1, 15)
    zs, Ts = ZO[i] / 1e3, T[np.arange(len(T)), i]
    lo = (Ts - T[:, 0]) / np.maximum(zs - 36, 2)
    up = (Ts - T[:, -1]) / (76 - zs)
    return np.stack([zs, Ts, lo, up], 1)


def rebuild(P):
    z = ZO[None] / 1e3
    zs, Ts, lo, up = (P[:, [j]] for j in range(4))
    x = z - zs
    return Ts - np.where(x < 0, -lo * x, up * x)


rp = Ridge(S["Fs"], par(S["y"]), LAM)
shape = Ridge(S["Fb"], S["y"] - rebuild(par(S["y"])), LAM)
mP = rebuild(rp(D["Fs"])) + shape(D["Fb"])
sP = np.sqrt(((S["y"] - rebuild(rp(S["Fs"])) - shape(S["Fb"])) ** 2).mean(0))
print("E10 stratopause model CRPS %% vs student: %.2f [%.2f, %.2f]" % boot_ratio(crps_g(D["y"], mP, sP)[:, main].mean(1), base[:, main].mean(1), D["day"]))


# E11
def lag(d, err):
    """mean error in the same 10-deg band on the previous sampled day (8-12 days older), at least 5 profiles; else nan."""
    bnd = np.floor((d["lat"] + 90) / 10).astype(int)
    o = np.full_like(err, np.nan)
    days = np.unique(d["day"])
    tab = {(t, j): err[(d["day"] == t) & (bnd == j)].mean(0) for t in days for j in np.unique(bnd) if ((d["day"] == t) & (bnd == j)).sum() >= 5}
    for r in range(len(err)):
        for g_ in (10, 11, 9, 8, 12):
            x = tab.get((d["day"][r] - g_, bnd[r]))
            if x is not None:
                o[r] = x
                break
    return o


# errors for the fit must be out of sample: two halves by year
eS = np.empty_like(S["y"])
for yr in np.unique(S["year"]):
    m = S["year"] == yr
    eS[m] = (S["y"] - S["mu"])[m] - Ridge(S["Fs"][~m], (S["y"] - S["mu"])[~m], LAM)(S["Fs"][m])
xS, xD = lag(S, eS), lag(D, D["y"] - mD)
oS, oD = np.isfinite(xS).all(1), np.isfinite(xD).all(1)
r11 = Ridge(xS[oS], eS[oS], 0.03)
m11 = mD.copy(); m11[oD] += r11(xD[oD])
sf = np.sqrt((((eS[oS] - r11(xS[oS])) / S["sd"][oS]) ** 2).mean(0))
c11 = crps_g(D["y"], m11, sf * D["sd"])
print("E11 rows with an older pass", oD.sum(), "of", len(oD), "| lag-10-day correlation of band errors by band:", " ".join("%.2f" % np.corrcoef(xD[oD][:, bi(*B)].mean(1), (D["y"] - mD)[oD][:, bi(*B)].mean(1))[0, 1] for B in BANDS))
print("   T CRPS %% vs student: %.2f [%.2f, %.2f]" % boot_ratio(c11[oD][:, main].mean(1), base[oD][:, main].mean(1), D["day"][oD]), "bands", " ".join("%.2f" % (100 * c11[oD][:, bi(*B)].mean() / base[oD][:, bi(*B)].mean() - 100) for B in BANDS))
l0, l1 = 100 * (lnrho(D["T34"], D["lp"], mD) - D["lr"]), 100 * (lnrho(D["T34"], D["lp"], m11) - D["lr"])
print("   density mean abs error %, student", " ".join("%.2f" % np.abs(l0[oD][:, bi(*B)]).mean() for B in BANDS), "with the older pass", " ".join("%.2f" % np.abs(l1[oD][:, bi(*B)]).mean() for B in BANDS))
rl = Ridge(np.concatenate([S["Fs"], np.where(np.isfinite(xS), xS, 0)], 1), S["r"] * 100, LAM)
