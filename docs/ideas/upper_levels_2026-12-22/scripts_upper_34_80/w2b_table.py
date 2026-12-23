"""E12b. w2_noisy failed for u: the 30-term sd table fitted on two years blows up in thin cells (rms 31 m/s against a real error of 15).
Repair, chosen on fit years only: candidate tables fitted on 2016-19 and scored on 2020-21 (served mean, truth MERRA-2), then refitted
on 2016-21. Candidates: const (one sd per level), abs (|lat| zone 0-20-40-60-90 x local season winter/spring/summer/autumn, shrunk to const with 40 rows),
ridge .01 and .3 (30 terms). Same noisy-input members, same DEV rows and same RULE as w2_noisy. DEV was seen once before with the failed table."""
from common import *
from common import ZO, load, crps_g, boot_ratio, bi, BANDS, np, uf
from e1_correct import Ridge, terms
from w1_wind import join
from w2_noisy import run, arm


def cell(d):
    z = np.digitize(np.abs(d["lat"]), [20, 40, 60])
    m = (d["month"].astype(int) + np.where(d["lat"] < 0, 6, 0)) % 12
    return z * 4 + ((m + 1) % 12) // 3


def table(kind, d, e2):
    c = e2.mean(0)
    if kind == "const":
        return lambda q: np.sqrt(np.broadcast_to(c, (len(q["lat"]), 21)))
    if kind == "abs":
        k = cell(d); T = np.stack([(e2[k == j].sum(0) + 40 * c) / ((k == j).sum() + 40) for j in range(16)])
        return lambda q: np.sqrt(T[cell(q)])
    lam = float(kind.split()[1]); F = terms(d, False); R = Ridge(F, np.log(e2 + 1.0), lam)
    f = np.sqrt((e2 / np.exp(R(F))).mean(0))
    return lambda q: np.exp(0.5 * R(terms(q, False))) * f


pick = lambda d, k: {a: v[::k] for a, v in d.items()}
tr = pick(join(load("saber", 2016, 2021), load("mls", 2016, 2021)), 5)
te = pick(join(load("saber", 2022, 2023), load("mls", 2022, 2023)), 2)
bw = {k: v for k, v in np.load("data/kit/v3/d8/balance_wind_dev_v2.npz", allow_pickle=False).items()}
pos = {int(a): b for b, a in enumerate(bw["day"])}
lo = np.deg2rad(te["lon"].astype(float)); Bf = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
jb = np.argmin(np.abs(bw["lat"][:, None] - te["lat"][None]), 0); key = te["year"].astype(int) * 1000 + te["doy"].astype(int) + 1
ot, oe = run(tr, 1), run(te, 2); q = bi(36, 70)
print("rows fit", len(tr["lat"]), "test", len(te["lat"]))
for i, c in ((1, "u"), (2, "v")):
    y, yt = te["X"][:, i, uf.OUT_K].astype(float), tr["X"][:, i, uf.OUT_K].astype(float)
    g = np.isfinite(yt).all(1); w0 = 0.5 if c == "u" else 0.0
    sub = lambda d, m: {a: v[m] for a, v in d.items()}
    m0 = arm(ot[c], w0)[0]; A, B = g & (tr["year"] <= 2019), g & (tr["year"] >= 2020)
    sc = {k: crps_g(yt[B], m0[B], table(k, sub(tr, A), (yt - m0)[A] ** 2)(sub(tr, B)))[:, q].mean() for k in ("const", "abs", "ridge .01", "ridge .3")}
    best = min(sc, key=sc.get); print("\n", c, "table CRPS on 2020-21", {k: round(float(v), 3) for k, v in sc.items()}, "->", best)
    yb = np.full_like(y, np.nan)
    for r in np.flatnonzero(np.abs(te["lat"]) >= 15):
        p = pos.get(int(key[r]))
        if p is not None:
            x, z = bw[c + "c"][p, :, jb[r]] @ Bf[r], bw["z_km"][p, :, jb[r]] * 1e3
            k = np.isfinite(x) & np.isfinite(z)
            if k.sum() > 3:
                yb[r] = np.interp(uf.geometric(ZO), z[k], x[k], left=np.nan, right=np.nan)
    E = {"served": arm(oe[c], w0)}
    for w in (w0, .25, .5, .75):
        m = arm(ot[c], w)[0]
        E[f"w{w:g}+sd"] = (arm(oe[c], w)[0], table(best, sub(tr, g), (yt - m)[g] ** 2)(te))
    ref = f"w{w0:g}+sd"
    for tn, yy in (("MERRA-2", y), ("balance", yb)):
        C = {n: np.where(np.isfinite(yy), crps_g(yy, *ms), np.nan) for n, ms in E.items()}; P = {n: np.nanmean(v[:, q], 1) for n, v in C.items()}
        print(f"{c} truth {tn}; served sd", " ".join("%.1f" % np.sqrt((E["served"][1][:, bi(*B)] ** 2).mean()) for B in BANDS), " fitted sd", " ".join("%.1f" % np.sqrt((E[ref][1][:, bi(*B)] ** 2).mean()) for B in BANDS))
        for n, (m, s) in E.items():
            cov = np.where(np.isfinite(yy), np.abs(yy - m) < 1.645 * s, np.nan)
            print(f"  {n:9s} vs served %6.1f [%6.1f, %6.1f]" % boot_ratio(P[n], P["served"], te["day"]), " vs spread only %6.1f [%6.1f, %6.1f] |" % boot_ratio(P[n], P[ref], te["day"]),
                  " ".join("%6.1f" % (100 * np.nanmean(C[n][:, bi(*B)]) / np.nanmean(C["served"][:, bi(*B)]) - 100) for B in BANDS), "| cover90", " ".join("%.2f" % np.nanmean(cov[:, bi(*B)]) for B in BANDS))
