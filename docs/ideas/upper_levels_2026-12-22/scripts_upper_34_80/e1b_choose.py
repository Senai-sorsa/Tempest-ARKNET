"""E1b. Six arms were tried in e1_correct and only one ('bias') passed on DEV lidar, so the choice needs a check that does not use DEV.
Fit SABER 2016-18; judge on lidar 2019-21 (one site at 44 N, independent of SABER and MERRA-2), own net sd in all arms.
Arms: bias, half (half the bias correction), tide, student, common (SABER mean error averaged over all latitudes and seasons, per height only).
RULE (set before the run): the arm to propose is the one with the lowest lidar 2019-21 CRPS 36-70 km; it is 'confirmed' only if its
CI is below 0 there and it also passes the DEV lidar rule of E1 (coefficients then from SABER 2016-21)."""
from common import *
from common import crps_g, boot_ratio, bi, BANDS, np
from e1_correct import Ridge, prep, sel
S = prep("saber", 2016, 2021); S = sel(S, S["ok"])


def arms(tr, te):
    R = tr["y"] - tr["mu"]
    b = Ridge(tr["Fb"], R, 0.3)(te["Fb"])
    return {"net": te["mu"], "common": te["mu"] + R.mean(0), "half": te["mu"] + 0.5 * b, "bias": te["mu"] + b,
            "tide": te["mu"] + Ridge(tr["Ft"], R, 0.3)(te["Ft"]), "student": te["mu"] + Ridge(tr["Fs"], R, 0.01)(te["Fs"])}


q = bi(36, 70)
for nm, tr, te in (("lidar 2019-21, fit 2016-18", sel(S, S["year"] <= 2018), prep("lidar", 2019, 2021)), ("lidar DEV, fit 2016-21", S, prep("lidar", 2022, 2023)),
                   ("SABER DEV, fit 2016-21", S, prep("saber", 2022, 2023))):
    A = arms(tr, te)
    C = {n: np.where(np.isfinite(te["y"]), crps_g(te["y"], m, te["sd"]), np.nan) for n, m in A.items()}
    print(nm, "rows", np.isfinite(C["net"]).any(1).sum(), "days", len(np.unique(te["day"])))
    for n in list(A)[1:]:
        print(f"  {n:8s} %6.2f [%6.2f, %6.2f] |" % boot_ratio(np.nanmean(C[n][:, q], 1), np.nanmean(C["net"][:, q], 1), te["day"]),
              " ".join("%6.2f" % boot_ratio(np.nanmean(C[n][:, bi(*B)], 1), np.nanmean(C["net"][:, bi(*B)], 1), te["day"])[0] for B in BANDS))
