"""Round 6: does asking for more members reach rarer values? Speed at 10 km (and T at 10 m, u at 5 km) from the served sampler for growing n,
against real balloons of the same site and season (within 20 days of the date, 1991-2021). Shape only: (level - median) / (95 % - median)."""
import sys, glob
import numpy as np
sys.path.insert(0, ".")
from tempest.output.global_atmosphere import GlobalAtmosphere
from tempest.scoring.score import HEIGHTS
from tempest.geo import holdout
H = HEIGHTS.astype(float); g = GlobalAtmosphere(); L = (99, 99.9)
def shape(x): m, a = np.median(x), np.percentile(x, 95); return [(np.percentile(x, p) - m) / (a - m) for p in L] + [(x.max() - m) / (a - m)]
best = []
for f in glob.glob("data/igra_heights/*.npz"):
    if any(s in f for s in ("USM00072210", "USM00074794", "GMM00010393", "SWM00002365", "JAM00047646", "ASM00094672", "USM00072469", "RSM00030230", "SPM00008001", "USM00072403")): best.append(f)
for f in best:
    z = dict(np.load(f))
    if "u" not in z or not len(z["time"]): continue
    la, lo, el = (float(np.ravel(z[k])[0]) for k in ("lat", "lon", "elev"))
    if bool(np.any(holdout.locked_mask(np.array([la]), np.array([lo])))): continue
    t = z["time"].astype("datetime64[h]"); D = t.astype("datetime64[D]"); doy = (D - D.astype("datetime64[Y]")).astype(int); h12 = t.astype(int) % 24 == 12
    for tag, dd, when in (("Jan", 15, "2022-01-15 12:00"), ("Jul", 196, "2022-07-15 12:00")):
        s = (t >= np.datetime64("1991-01-01")) & (t < np.datetime64("2022-01-01")) & h12 & (np.minimum(abs(doy - dd), 365 - abs(doy - dd)) <= 20)
        hh = np.asarray(z["heights"], float); i = int(np.argmin(abs(hh - 10000))); u, v = z["u"][s][:, i].astype(float), z["v"][s][:, i].astype(float)
        k = (u > -9000) & (v > -9000); r = np.hypot(u[k], v[k]) / 10
        if len(r) < 700: continue
        P = np.concatenate([g.sample(la, lo, when, 480, sd)[0] for sd in range(6)]); j = int(np.argmin(abs(H - 10000))); w = np.hypot(P[:, j], P[:, 44 + j])
        b = shape(r); m = shape(w); top = [w[:n].max() for n in (96, 480, 2880)]
        print(f.replace("\\", "/").split("/")[-1][:11], tag, "speed 10 km shape 99 / 99.9 / max: balloons", np.round(b, 2).tolist(), f"n {len(r)}", "| members", np.round(m, 2).tolist(), "n", len(w), "| balloon p95, p99.9, max", np.round([*np.percentile(r, [95, 99.9]), r.max()], 0).tolist(), "member p95, p99.9", np.round(np.percentile(w, [95, 99.9])).tolist(), "highest of 96 / 480 / 2880:", np.round(top).tolist(), flush=True)
