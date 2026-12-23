"""TEST C: density spread from real error columns (filtered historical simulation) and path integrals.
Fit SABER 2016-21 with errors out of sample by year; DEV 2022-23 look only, SABER 1 row in 2, MLS 1 in 4. 60 members per row, sample CRPS (fair).
All arms but 'net' share one mean: net + SABER latitude x season tables for T and for ln density (table = 30 terms, ridge 0.01).
 net      shipped T noise (own sd, 6 km), hydrostatic density from the 34 km knot, no table
 T-only   T noise with the sd refitted on SABER, density hydrostatic (what a T fix alone gives)
 anchor   T-only plus one random ln p offset per member, sd fitted so the density spread at 36-44 km is right
 columns  a real past error column of T and ln density together, same season (+-1 month, 6 months shifted across the equator) and |lat|
          within 15 deg, scaled per level by sd(day) = exp(half a ridge on place and season) at the target over the donor
 gauss    Gaussian noise with the joint 42 x 42 covariance of the same scaled errors
Scores: ln density by level; path numbers: column mass 36-76 km, 50-76 km, heating-type weight (sqrt rho, 50-76), the thickness 36-76 km.
PASS: columns (or gauss) better than T-only on level density AND on both mass numbers, CI < 0, coverage of the mass numbers nearer 0.90,
T energy score not worse than +0.5 %. BREAKTHROUGH: >= 5 % on both density and mass numbers against T-only. Extra question: against anchor."""
import sys
sys.path.insert(0, "../scripts_upper_34_80")
from common import *
from common import ZO, lnrho, boot_ratio, bi, BANDS, np
from e1_correct import Ridge, prep, sel
rng = np.random.default_rng(3); NM = 60
S = prep("saber", 2016, 2021); S = sel(S, S["ok"])
Y = lambda d: np.concatenate([d["y"] - d["mu"], 100 * d["r"]], 1)
R = Ridge(S["Fb"], Y(S), .01); e = np.empty((len(S["y"]), 42))
for y in np.unique(S["year"]):
    m = S["year"] == y; e[m] = Y(S)[m] - Ridge(S["Fb"][~m], Y(S)[~m], .01)(S["Fb"][m])
V = Ridge(S["Fb"], np.log(e ** 2 + 0.3), .01); sv = lambda F: np.exp(.5 * V(F)); f = np.sqrt(((e / sv(S["Fb"])) ** 2).mean(0)); u = e / (sv(S["Fb"]) * f)
C = np.linalg.cholesky(np.corrcoef(u.T) + 1e-6 * np.eye(42)); kT = np.sqrt(((e[:, :21] / S["sd"]) ** 2).mean(0))
L6 = np.linalg.cholesky(np.exp(-.5 * ((ZO[:, None] - ZO) / 6e3) ** 2) + 1e-6 * np.eye(21))
q = rng.permutation(len(e))[:3000]; x = S["mu"][q]; t = kT * S["sd"][q] * (rng.standard_normal((3000, 21)) @ L6.T); own = 100 * (lnrho(S["T34"][q], S["lp"][q], x + t) - lnrho(S["T34"][q], S["lp"][q], x))
lo = bi(36, 44); sp = np.sqrt(max((e[:, 21:][:, lo] ** 2).mean() - (own[:, lo] ** 2).mean(), 0)); print("fitted ln p offset sd %.2f %%; error sd of ln density 36-44: %.2f, own %.2f" % (sp, np.sqrt((e[:, 21:][:, lo] ** 2).mean()), np.sqrt((own[:, lo] ** 2).mean())))
hs = lambda d: np.where(d["lat"] >= 0, d["month"], (d["month"].astype(int) + 6) % 12).astype(int)
sm, sl = hs(S), abs(S["lat"])


def fcrps(X, y):  # X (m, ...)
    m = len(X); A = np.abs(X - y).mean(0); o = np.sort(X, 0); w = (2 * np.arange(1, m + 1) - m - 1).reshape((-1,) + (1,) * y.ndim)
    return A - (w * o).sum(0) / (m * (m - 1))


def paths(T, lr):
    r = np.exp(lr / 100); dz = 2000.; W = np.ones(21); W[[0, -1]] = .5; w5 = np.where(ZO >= 50e3, 1., 0.); w5[ZO == 50e3] = .5; w5[-1] = .5
    return np.stack([100 * np.log((r * W * dz).sum(-1)), 100 * np.log((r * w5 * dz).sum(-1)), 100 * np.log((np.sqrt(r) * w5 * dz).sum(-1)), (T * W).sum(-1) / 20.], -1)


for kind, step in (("saber", 2), ("mls", 4)):
    d = prep(kind, 2022, 2023); d = sel(d, d["ok"]); d = sel(d, np.arange(len(d["y"])) % step == 0); n = len(d["y"])
    tb = R(d["Fb"]); mT = d["mu"] + tb[:, :21]; h0 = 100 * lnrho(d["T34"], d["lp"], d["mu"]); mr = h0 + tb[:, 21:]; s = sv(d["Fb"]) * f; hh, la = hs(d), abs(d["lat"])
    J = np.stack([rng.choice(np.flatnonzero((np.minimum((sm - hh[i]) % 12, (hh[i] - sm) % 12) <= 1) & (abs(sl - la[i]) <= 15)), NM) for i in range(n)], 1)
    Z = rng.standard_normal((NM, n, 21)) @ L6.T; hyd = lambda T: 100 * np.stack([lnrho(d["T34"], d["lp"], t) for t in T]); A = {}
    Tn = d["mu"] + d["sd"] * Z; A["net"] = (Tn, hyd(Tn)); Tk = kT * d["sd"] * Z; H = hyd(d["mu"] + Tk) - h0; A["T-only"] = (mT + Tk, mr + H)
    A["anchor"] = (mT + Tk, mr + H + sp * rng.standard_normal((NM, n, 1))); G = u[J] * s; A["columns"] = (mT + G[..., :21], mr + G[..., 21:]); G = (rng.standard_normal((NM, n, 42)) @ C.T) * s; A["gauss"] = (mT + G[..., :21], mr + G[..., 21:])
    yr = 100 * d["lr"]; yp = paths(d["y"], yr); Q = {}
    print(f"\nDEV {kind} n {n} | change % against T-only [CI]: ln density all levels; mass 36-76, mass 50-76, heat 50-76, thickness; T energy score | density bands | cover90 density bands; the 4 path numbers")
    for a, (T, r) in A.items():
        p = paths(T, r); es = np.sqrt(((T - d["y"]) ** 2).mean(-1)).mean(0) - .5 * np.sqrt(((T - np.roll(T, 1, 0)) ** 2).mean(-1)).mean(0)
        qq = np.quantile(r, [.05, .95], 0); qp = np.quantile(p, [.05, .95], 0); Q[a] = (fcrps(r, yr), fcrps(p, yp), es, ((yr > qq[0]) & (yr < qq[1])), ((yp > qp[0]) & (yp < qp[1])))
    B0 = Q["T-only"]; print("  T-only scores: density %.2f %%, paths" % B0[0].mean(), " ".join("%.2f" % v for v in B0[1].mean(0)))
    for a, v in Q.items():
        rr = lambda x, y: "%6.1f [%5.1f,%5.1f]" % boot_ratio(x, y, d["day"])
        print(f"  {a:8s}", rr(v[0].mean(1), B0[0].mean(1)), ";", " ".join(rr(v[1][:, j], B0[1][:, j]) for j in range(4)), ";", rr(v[2], B0[2]), "|", " ".join("%6.1f" % (100 * v[0][:, bi(*B)].mean() / B0[0][:, bi(*B)].mean() - 100) for B in BANDS), "|", " ".join("%.2f" % v[3][:, bi(*B)].mean() for B in BANDS), ";", " ".join("%.2f" % x for x in v[4].mean(0)))
    for a in ("columns", "gauss"): print(f"  {a} against anchor: density", "%.1f [%.1f, %.1f]" % boot_ratio(Q[a][0].mean(1), Q["anchor"][0].mean(1), d["day"]), " mass 36-76 %.1f [%.1f, %.1f]" % boot_ratio(Q[a][1][:, 0], Q["anchor"][1][:, 0], d["day"]))
