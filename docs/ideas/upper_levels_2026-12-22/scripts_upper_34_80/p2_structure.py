"""Part 1b. Structure of single columns: small-scale waves, stratopause, inversions, density spread, the top splice.
Truth SABER (2 km sampling, vertical resolution about 2 km) and lidar; F1a draws = mu + sd * corr_eps (the shipped draw).
Rows 2020-21 (the net never trained on them). Scorecard, set before the run:
 wave issue if the draws' wave variance (second difference over +-4 km, noise removed) is outside 0.7-1.4 of SABER's;
 inversion issue if the share of columns with an inversion is outside 0.7-1.4 of SABER's;
 density-spread issue if the z-score sd of ln rho is outside 0.85-1.15; top issue if |bias| or sd at 80-88 km is not covered.
SABER random error used: 1.0 K to 60 km rising to 2.0 K at 80 km (published order of size, a guess here)."""
from common import *
from common import ZO, ZX, load, predict, lnrho, np, uf
from tempest.output import upper_msis as um

d = load("saber", 2020, 2021)
n = len(d["y"])
rx, mu, sd = predict(d)
mu, sd, y = mu[:, 0], sd[:, 0], d["y"]
M2 = d["X"][:, 0, uf.OUT_K].astype(float)
dr = mu + sd * uf.corr_eps(n, 5)
noise = np.interp(ZO, [60e3, 80e3], [1.0, 2.0])
p = lambda name, a, f="%6.2f": print(f"{name:26s}", " ".join(f % x for x in a))
print("SABER 2020-21 n", n)
p("km", ZO / 1000, "%6.0f")
K = slice(2, -2)


def d2(T):
    return T[:, :-4] - 2 * T[:, 2:-2] + T[:, 4:]


nv = noise[:-4] ** 2 + 4 * noise[2:-2] ** 2 + noise[4:] ** 2
for name, m in (("all", np.ones(n, bool)), ("|lat|<30", abs(d["lat"]) < 30), ("winter 40-80", np.where(d["lat"] > 0, np.isin(d["month"], (10, 11, 0, 1, 2)), np.isin(d["month"], (4, 5, 6, 7, 8))) & (abs(d["lat"]) > 40)),
                ("summer 40-80", np.where(d["lat"] < 0, np.isin(d["month"], (10, 11, 0, 1, 2)), np.isin(d["month"], (4, 5, 6, 7, 8))) & (abs(d["lat"]) > 40))):
    print("-- second difference sd, K,", name)
    q = np.zeros(21)
    for nm, T, c in (("SABER, noise removed", y, nv), ("MERRA-2", M2, 0), ("net mean", mu, 0), ("shipped draws", dr, 0)):
        v = np.nanvar(d2(T[m]), 0) - c
        p(nm, np.sqrt(np.maximum(v, 0)))
sad = np.nanstd(np.where(np.isfinite(y), dr, np.nan), 0)
p("climatological sd SABER", np.nanstd(y, 0)); p("climatological sd draws", sad)


def pause(T):
    ok = np.isfinite(T).all(1)
    i = np.argmax(np.where(np.isfinite(T), T, 0), 1)
    return ZO[i][ok] / 1000, T.max(1)[ok], ok


def mil(T):
    """inversion: from a local minimum at 56-72 km the T rises >= 10 K within the next 8 km."""
    best = np.full(len(T), -99.0)
    for i in range(10, 19):
        for j in range(i + 1, min(i + 5, 21)):
            best = np.fmax(best, T[:, j] - T[:, i])
    return best


for nm, T in (("SABER", y), ("MERRA-2", M2), ("net mean", mu), ("shipped draws", dr)):
    h, t, ok = pause(T)
    b = mil(T)
    hi = (abs(d["lat"]) > 50)[ok]
    print(f"{nm:14s} stratopause km mean {h.mean():.1f} sd {h.std():.1f} share<42 {np.mean(h < 42):.3f} share>58 {np.mean(h > 58):.3f} (|lat|>50: {np.mean(h[hi] > 58):.3f}) T {t.mean():.1f} sd {t.std():.1f}; inversion >=10 K {np.mean(b >= 10):.3f} >=20 K {np.mean(b >= 20):.3f}")
h1, _, o1 = pause(y); h2, _, o2 = pause(mu); o = o1 & o2
a1, a2 = np.argmax(np.where(np.isfinite(y), y, 0), 1), np.argmax(np.nan_to_num(mu), 1)
print("stratopause height error of the net mean, km: bias %.2f sd %.2f" % (np.mean((ZO[a2] - ZO[a1])[o]) / 1e3, np.std((ZO[a2] - ZO[a1])[o]) / 1e3))
# density
T34, lp = d["X"][:, 0, uf.K34].astype(float), d["X"][:, 4, uf.K34].astype(float)
r = 100 * (lnrho(T34, lp, mu) - d["lr"])
ens = np.stack([100 * lnrho(T34, lp, mu + sd * uf.corr_eps(n, 100 + s)) for s in range(24)])
s = ens.std(0)
p("ln rho bias %", np.nanmean(r, 0)); p("ln rho error sd %", np.nanstd(r, 0)); p("ln rho own sd %", np.sqrt((s ** 2).mean(0)))
p("ln rho z sd", np.nanstd(r / s, 0))
p("same, bias by 10deg-month removed", np.nanstd(r - np.nanmean(r, 0), 0) / np.sqrt((s ** 2).mean(0)))
# correlation length of the T errors
e = (mu - y - np.nanmean(mu - y, 0)) / sd
ok = np.isfinite(e).all(1)
C = np.corrcoef(e[ok].T)
print("error correlation at lag 2,4,6,8,12,16 km:", " ".join("%.2f" % np.mean(np.diag(C, k)) for k in (1, 2, 3, 4, 6, 8)), "| draws (L 6 km):", " ".join("%.2f" % np.exp(-0.5 * (2 * k / 6) ** 2) for k in (1, 2, 3, 4, 6, 8)))
# above the net: MSIS (the shipped column above 85 km, zero spread) against SABER
rng = np.random.default_rng(0)
pick = rng.choice(n, 500, replace=False)
zt = np.array([70., 74., 78., 82., 86., 90.]) * 1e3
kk = [int(np.flatnonzero(ZX == a)[0]) for a in zt]
ET, ER = [], []
for i in pick:
    t = np.datetime64(f"{d['year'][i]}-01-01T00") + np.timedelta64(int(d["doy"][i]) * 24 + int(d["hour"][i]), "h")
    c = um.column(uf.geometric(zt), float(d["lat"][i]), float(d["lon"][i]), t.astype("datetime64[s]"), None)
    ET.append(c["T"] - d["T"][i, kk]); ER.append(100 * (np.log(c["rho"]) - d["lnrho"][i, kk]))
ET, ER = np.array(ET), np.array(ER)
print("MSIS 2.1 minus SABER at 70 74 78 82 86 90 km geopotential, n 500")
p("T bias K", np.nanmean(ET, 0)); p("T sd K", np.nanstd(ET, 0)); p("density bias %", np.nanmean(ER, 0)); p("density sd %", np.nanstd(ER, 0))
