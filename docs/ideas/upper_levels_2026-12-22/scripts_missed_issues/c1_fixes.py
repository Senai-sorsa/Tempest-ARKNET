"""Part C: two fixes tried. Usage: c1_fixes.py
 C1 month edge: F1a run for both neighbouring months and mixed by the day's distance to the two mid-months (runtime only, no refit). Truth MLS and SABER 2021.
    PASS if T and u RMSE at 36-76 km within 5 days of a month edge do not rise in any 10 km band by > 1 %, fall in at least one with the 95 % range below 0, and mid-month days (within 5) stay within 1 %;
    the hourly jump of the mean at the edge is 0 by construction.
 C2 forecast site shift: the forecast path keeps a grid column's 16-18 km values at the same height above ground after a shift dz, the climate path re-reads them at the same altitude above sea.
    Issue proven if p or T at 18 km above the site differs by > 0.3 % / 0.5 K for dz of +-500 m."""
import sys; sys.path[:0] = [".", "docs/ideas/upper_levels_2026-12-22/scripts_upper_34_80"]
import numpy as np
import common as cm
from common import uf, ZO
from tempest_weather import _core
B = uf.load(); mid = np.array([15.5, 45, 74.5, 105, 135.5, 166, 196.5, 227.5, 258, 288.5, 319, 349.5])
for kind in ("mls", "saber"):
    d = cm.load(kind, 2021, 2021); n = len(d["y"]); r = np.sort(np.random.default_rng(0).permutation(n)[:40000]); d = {k: v[r] for k, v in d.items() if len(v) == n}
    doy = d["doy"].astype(float); mo = d["month"].astype(int); e = doy - mid[mo]; nb = np.where(e >= 0, (mo + 1) % 12, (mo - 1) % 12); gap = np.abs(((mid[nb] - mid[mo] + 182.6) % 365.25) - 182.6); w = np.clip(np.abs(e) / gap, 0, .5)
    a = cm.predict(d)[1]; b = cm.predict(dict(d, month=nb))[1]; mixm = (1 - w)[:, None, None] * a + w[:, None, None] * b
    print(kind, len(r), "columns 2021; month index range", mo.min(), mo.max(), "| mean |a - b| within 5 d of an edge: T %.1f K u %.1f m/s" % tuple(np.abs(a - b)[(w > .33)][:, i].mean() for i in (0, 1)))
    for nm, m in (("edge +-5 d", w > .33), ("mid +-5 d", np.abs(e) < 5)):
        o = []
        for lo, hi in cm.BANDS:
            k = cm.bi(lo, hi); f = lambda x: np.nanmean((x[:, 0] - d["y"])[:, k] ** 2, 1); A, C = f(a)[m], f(mixm)[m]; o.append("%d-%d MSE %+.1f %% [%+.1f, %+.1f] (rmse %.2f K)" % (lo, hi, *cm.boot_ratio(C, A, np.floor(doy[m])), np.sqrt(np.nanmean(A))))
        print("  T", nm, " | ".join(o))
print("C2"); H = _core.HEIGHTS.astype(float); nh = _core.NH
from tempest.output import site_shift as ss
for nm, T0, tr in (("tropics", 300., 17000.), ("mid", 288., 11000.)):
    x = np.zeros((1, 4 * nh + 3)); T = np.where(H < tr, T0 - .0065 * H, T0 - .0065 * tr + np.maximum(H - tr, 0) * (.003 if tr > 15000 else 0.)); x[0, 2 * nh:3 * nh] = T; x[0, 3 * nh:4 * nh] = 30; x[0, 4 * nh:] = (T0, 100000. if True else 0, 50)
    for dz in (-500., 500., 1000.):
        r = []
        for f in (lambda y: _core.site_shift(y, dz), lambda y: ss.apply(y, dz, "reindex")):
            y = x.copy(); z = f(y); y = y if z is None else np.asarray(z, float); th = _core.thermo_column(H, y[:, 2 * nh:3 * nh], y[:, 3 * nh:4 * nh], y[:, 4 * nh + 1], t_sfc=y[:, 4 * nh], rh_sfc=y[:, 4 * nh + 2], z_sfc=1000. + dz); r.append((y[0, 3 * nh - 1], th["p"][0, -1], y[0, 2 * nh + int(np.argmin(abs(H - 10000)))]))
        print(f"  {nm} dz {dz:+.0f}: forecast path minus re-read: T 18 km {r[0][0] - r[1][0]:+.2f} K, T 10 km {r[0][2] - r[1][2]:+.2f} K, p 18 km {100 * (r[0][1] / r[1][1] - 1):+.2f} %")
