"""Round 7, after fix s1.227 (third argument = pad switch on): the corridor tool. (a) pad height: corridor at the pad against api.monte_carlo at the same place, hour, members;
(b) date line: where the anchors land when a track crosses 180 degrees. Climate mode, no scoring data read."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from tempest_arknet import api
from tempest_arknet.corridor import Corridor
import tempest_arknet.corridor as _c
_c.CORRIDOR_PAD_ELEVATION = len(sys.argv) > 2
what = sys.argv[1]
if what == "pad":
    SITES = [("Florida coast", 28.5, -80.6, 3.0), ("Xichang", 28.25, 102.03, 1825.0), ("Kiruna", 67.89, 21.10, 330.0), ("Mahia", -39.26, 177.86, 100.0)]
    for name, la, lo, el in SITES:
        s = api.LaunchSite(name, la, lo, el)
        m = api.monte_carlo(s, "2022-01-15 12:00", "UTC", n=200, seed=0, top_m=20000, step_m=250)
        c = Corridor([la, la], [lo, lo + .5], [el, 20000.0], [0.0, 120.0], "2022-01-15 12:00", tz="UTC", n=200, seed=0)
        g = c.ground[0]; out = []
        for z in (el, el + 250, el + 1000, el + 3000, el + 10000):
            x, fl = c._point(0.0, z); i = int(np.argmin(abs(m.mean.alt_m.values - z)))
            f = lambda k: m.values(k)[:, i]
            out.append(f"{z-el:.0f} m: T {x[0].mean():.1f}/{f('temp').mean():.1f} p {x[1].mean()/100:.0f}/{f('p').mean()/100:.0f} rho {x[2].mean():.3f}/{f('rho').mean():.3f} speed {np.hypot(x[5],x[6]).mean():.1f}/{np.hypot(f('u'),f('v')).mean():.1f} {fl or ''}")
        print(f"{name}: pad {el:.0f} m, corridor ground {g:.0f} m (corridor / monte_carlo)\n   " + "\n   ".join(out), flush=True)
else:
    for step_s, npt in (("7 points", 7), ("61 points", 61), ("601 points", 601)):
        lon = np.linspace(177.86, 187.0, npt); lat = np.linspace(-39.26, -41.0, npt)
        c = Corridor(lat, lon, np.linspace(100, 60000, npt), np.linspace(0, 400, npt), "2022-01-15 12:00", tz="UTC", n=20)
        true = np.interp(c.sa, c.s, lon)
        print(step_s, "anchor longitudes", np.round(c.alon, 2).tolist(), "should be", np.round((true + 180) % 360 - 180, 2).tolist(), "ground", np.round(c.ground).tolist(), flush=True)
