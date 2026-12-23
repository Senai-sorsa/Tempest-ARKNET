"""Winter minus summer-half error of served pressure (temperature part, hydrostatic from 34 km), three instruments, same sites.
A fixed instrument offset drops out of the contrast. Season amplitude: least squares error = a + b cos(season phase), phase 0 = 1 Jan north / 1 Jul south; prints 2b with a day-block bootstrap.
Fit years only (<= 2021). Prediction noted before the run: if the model is at fault, all three instruments give the same sign and size within their ranges."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
SITES = dict(HP=43.9, HohP=47.8, TabMtn=34.4, Lauder=-45.0, MaunaLoa=19.5)
dz = np.diff(np.r_[34e3, ZO]); D = {k: load(k, *y) for k, y in dict(saber=(2016, 2021), mls=(2016, 2021), lidar=(2019, 2021)).items()}
E = {}
for k, d in D.items():
    _, mu, sd = predict(d); m = mu[:, 0]; y = np.where((d["y"] > 150) & (d["y"] < 330), d["y"], np.nan)
    dT = y - m; w = .5 * (dz + np.r_[dz[1:], 0]) * G0 / RD / m ** 2
    ph = 2 * np.pi * (d["doy"] - 1) / 365.25 + np.pi * (d["lat"] < 0)
    E[k] = (np.cumsum(w * dT, 1) * 100, dT, ph, d["lat"], d["day"], d["lst"])
def amp(e, ph, day, n=300):
    ok = np.isfinite(e); e, ph, day = e[ok], ph[ok], day[ok]
    if len(e) < 40: return "      -       "
    A = np.c_[np.ones(len(e)), np.cos(ph), np.sin(ph)]; u, i = np.unique(day // 5, return_inverse=True); rng = np.random.default_rng(0)
    G_ = np.zeros((len(u), 3, 3)); H = np.zeros((len(u), 3)); np.add.at(G_, i, A[:, :, None] * A[:, None]); np.add.at(H, i, A * e[:, None])
    f = lambda k: 2 * np.linalg.lstsq(G_[k].sum(0), H[k].sum(0), rcond=None)[0][1]
    b = [f(rng.integers(0, len(u), len(u))) for _ in range(n)]; return f"{f(np.arange(len(u))):+.1f} [{np.percentile(b,2.5):+.1f},{np.percentile(b,97.5):+.1f}]"
print("2b: winter minus summer error (seen - served); pressure % at 46/56/66/74 km, then T (K) mean 36-46, 48-56, 58-66, 68-76 km")
rows = [(s, la - 5, la + 5) for s, la in SITES.items()] + [("25-50 N", 25, 50), ("25-50 S", -50, -25), (">50 N", 50, 90), (">50 S", -90, -50), ("<25", -25, 25)]
for s, lo, hi in rows:
    for k in E:
        P, dT, ph, la, day, lst = E[k]; g = (la >= lo) & (la <= hi)
        for tag, h in (("", g), (" night", g & ((lst > 19) | (lst < 5)))):
            if tag and k != "saber": continue
            if h.sum() < 40: continue
            print(f"{s:9s}{k + tag:12s} n {h.sum():5d}  p", *[amp(P[h, int(np.argmin(abs(ZO - z * 1e3)))], ph[h], day[h]) for z in (46, 56, 66, 74)], " T", *[amp(np.nanmean(dT[h][:, bi(*b)], 1), ph[h], day[h]) for b in BANDS])
