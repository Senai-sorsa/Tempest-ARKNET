"""Check of a suspected unit slip in scripts_main/rocket_wind.py: rocket ln p is ln(hPa), F1a was trained on MERRA-2 ln p. Look only, plus idea 21 for u.
Prints ln p at 34 km in both sources, then the F1a bias and error for u, v on rockets with ln p as given and converted to Pa.
RULE for u tide (before the run): served u = half F1a (knows the hour) + half layer (does not); adding HALF the MERRA-2 24 h tide must lower
36-70 km CRPS, station-month CI < 0, |lat| >= 15. Spread: rms error of the served arm on odd years, scored on even years."""
from rk import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_main"))
import rocket_wind as rw
from common import load
from w2_noisy import run, arm
d = rw.rockets(); d = {k: v[::2] for k, v in d.items()}; s = load("saber", 2020, 2020)
print("median ln p at 34 km: rockets %.2f, MERRA-2 rows %.2f, ln(100) = 4.61" % (np.median(d["X"][:, 4, 8]), np.nanmedian(s["X"][:, 4, 8])))
clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
f, _ = tide("U"); W = f(d["month"], d["lat"], (d["hour"] + d["lon"] / 15) % 24); Wt = (W[:, uf.OUT_K] - W[:, uf.K34][:, None] * np.exp(-(ZG - ZG[0]) / 30e3))
q = bi(36, 70); mid = np.abs(d["lat"]) >= 15; odd = d["year"] % 2 == 1; e = mid & ~odd
for nm, sh in (("as given", 0.0), ("Pa", np.log(100.0))):
    x = dict(d); x["X"] = d["X"].copy(); x["X"][:, 4] += sh; o = run(x, 2)
    for i, c in ((0, "u"), (1, "v")):
        y = d["Y"][:, i]
        for w in (0, .25, .5, 1.0):
            m = arm(o[c], w)[0]; r = np.where(np.isfinite(y), m - y, np.nan)[mid]
            print(f"{nm:9s} {c} F1a weight {w:4.2f} |lat|>=15 bias", " ".join("%6.1f" % np.nanmean(r[:, bi(*B)]) for B in BANDS), "rms", " ".join("%5.1f" % np.sqrt(np.nanmean(r[:, bi(*B)] ** 2)) for B in BANDS), flush=True)
    m = arm(o["u"], .5)[0]; y = d["Y"][:, 0]; sd = np.sqrt(np.nanmean(((m - y)[mid & odd]) ** 2, 0)); a, b = (np.where(np.isfinite(y[e]), crps_g(y[e], k[e], sd), np.nan) for k in (m + .5 * np.nan_to_num(Wt), m))
    print(nm, "u served + half tide vs served %.2f %% [%.2f, %.2f]" % boot_ratio(np.nanmean(a[:, q], 1), np.nanmean(b[:, q], 1), clu[e]), "bands", " ".join("%.1f" % (100 * np.nanmean(a[:, bi(*B)]) / np.nanmean(b[:, bi(*B)]) - 100) for B in BANDS), flush=True)
