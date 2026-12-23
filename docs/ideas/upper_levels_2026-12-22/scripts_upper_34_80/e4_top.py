"""E14. 78-90 km: the served column ends in MSIS with no spread above 85 km. Arms on SABER T and ln density at 78-90 km:
 msis       MSIS 2.1 alone, zero spread (served above 85 km; below that the blend with the faded F1a offset is NOT reproduced, so 78-84 is approximate)
 +sd        same mean, sd per level from the fit rows
 +bias+sd   mean corrected by latitude x season (30 terms), sd from the fit rows
Fit SABER 2020-21 (1200 rows), test DEV 2022-23 (1200 rows). SABER noise is inside both. PASS (before the run): CRPS better than msis with CI
below 0 for T and density, 90 % coverage 0.85-0.95 at every level. Known in advance: any honest spread beats none, so the
size of the sd and the bias part are the real result."""
from common import *
from common import ZX, load, crps_g, boot_ratio, np, uf
from e1_correct import Ridge, terms
from tempest.output import upper_msis as um
zt = np.arange(78e3, 90001.0, 2e3); kk = [int(np.flatnonzero(ZX == a)[0]) for a in zt]


def get(a, b, seed):
    d = load("saber", a, b)
    ok = np.isfinite(d["T"][:, kk]).all(1) & np.isfinite(d["lnrho"][:, kk]).all(1)
    i = np.random.default_rng(seed).choice(np.flatnonzero(ok), 1200, replace=False)
    d = {k: v[i] for k, v in d.items()}
    P = []
    for j in range(len(i)):
        t = np.datetime64(f"{d['year'][j]}-01-01T00") + np.timedelta64(int(d["doy"][j]) * 24 + int(d["hour"][j]), "h")
        c = um.column(uf.geometric(zt), float(d["lat"][j]), float(d["lon"][j]), t.astype("datetime64[s]"), None)
        P.append((c["T"], 100 * np.log(c["rho"])))
    P = np.array(P)
    return terms(d, False), P[:, 0], P[:, 1], d["T"][:, kk].astype(float), 100 * d["lnrho"][:, kk].astype(float), d["day"]


Ft, *a, _ = get(2020, 2021, 0)
Fe, *b, day = get(2022, 2023, 1)
print("km", " ".join("%6.0f" % (z / 1e3) for z in zt))
for nm, i in (("T K", 0), ("density %", 1)):
    R = a[i + 2] - a[i]; r = Ridge(Ft, R, 0.3)
    s0, s1 = np.sqrt((R ** 2).mean(0)), np.sqrt(((R - r(Ft)) ** 2).mean(0))
    y, m = b[i + 2], b[i]; c0 = np.abs(y - m)
    print(nm, "bias of MSIS DEV", " ".join("%6.2f" % x for x in (m - y).mean(0)), "| error sd", " ".join("%6.2f" % x for x in (m - y).std(0)), "| fitted sd", " ".join("%6.2f" % x for x in s1))
    for n, mm, ss in (("+sd", m, s0), ("+bias+sd", m + r(Fe), s1)):
        c = crps_g(y, mm, ss)
        print(f"  {n:9s} CRPS %% vs msis all %6.1f [%6.1f, %6.1f] |" % boot_ratio(c.mean(1), c0.mean(1), day), " ".join("%6.1f" % (100 * c[:, j].mean() / c0[:, j].mean() - 100) for j in range(len(zt))),
              "| cover", " ".join("%.2f" % x for x in (np.abs(y - mm) < 1.645 * ss).mean(0)), "| mean abs err", " ".join("%.1f" % x for x in np.abs(y - mm).mean(0)))
