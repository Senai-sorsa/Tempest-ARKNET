"""Size of the hard steps in the wind climatologies that are ON by default above 34 km. Reads the served functions, changes nothing.
Rule, written before the run: a step counts as a fault worth a repair if its rms over places is >= 3 m/s at any height 36-76 km,
or >= 10 m/s at 82.5-90 km (no rocket truth there, so only reported). Months: last minute of a month against the first of the next."""
import sys
from types import SimpleNamespace as NS

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from tempest_arknet import api

Z = np.array([36, 40, 45, 50, 55, 60, 65, 70, 76, 82.5, 85, 90]) * 1e3
rms = lambda a: np.sqrt(np.nanmean(np.square(a), axis=0))
show = lambda name, a: print(f"{name:34s}" + " ".join(f"{x:6.1f}" for x in a))
lons = np.arange(-180, 180, 45.0)


def clim(lat, lon, t):
    f, _ = api._upper_wind_clim(NS(lat=float(lat), lon=float(lon)), t)
    return np.array(f(Z))


def eq(lat, lon, t):
    r = api._upper_wind_eq(NS(lat=float(lat), lon=float(lon)), t)
    out = np.array([np.interp(Z, r[0], r[1]), np.interp(Z, r[0], r[2])])
    out[:, Z > r[0][-1]] = np.nan
    return out


ends = [pd.Timestamp(2020, m, 1, tz="UTC") for m in range(1, 13)]
eps = pd.Timedelta(minutes=1)
print("rms step, m/s; km:".ljust(34) + " ".join(f"{z/1e3:6.1f}" for z in Z))
for lo, hi in ((-75, -50), (-50, -25), (-25, 25), (25, 50), (50, 75)):
    d = np.array([clim(a, o, t) - clim(a, o, t - eps) for a in np.arange(lo + 2.5, hi, 5) for o in lons for t in ends])
    show(f"month end, clim u {lo}..{hi}", rms(d[:, 0]))
    show(f"month end, clim v {lo}..{hi}", rms(d[:, 1]))
d = np.array([eq(a, o, t) - eq(a, o, t - eps) for a in np.arange(-20, 21, 5) for o in lons for t in ends])
show("month end, tropics table u", rms(d[:, 0])); show("month end, tropics table v", rms(d[:, 1]))
for h in (6, 18):
    t = [pd.Timestamp(2020, m, 15, h, tz="UTC") for m in range(1, 13)]
    d = np.array([eq(a, o, x) - eq(a, o, x - eps) for a in np.arange(-20, 21, 5) for o in lons for x in t])
    show(f"{h:02d} UTC, tropics table u", rms(d[:, 0])); show(f"{h:02d} UTC, tropics table v", rms(d[:, 1]))
B = api._upper_wind_bundle(str(api.UPPER_WIND_BUNDLE))
mid = [pd.Timestamp(2020, m, 15, 12, tz="UTC") for m in range(1, 13)]
e = B["tidi_lat_edges"].astype(float); e = e[(e > -80) & (e < 80)]
d = np.array([clim(a + .01, o, t) - clim(a - .01, o, t) for a in e for o in lons for t in mid])
show("latitude edge of the top table u", rms(d[:, 0])); show("latitude edge of the top table v", rms(d[:, 1]))
n = int(B["tidi_nlst"])
d = np.array([clim(a, 0, x) - clim(a, 0, x - eps) for a in np.arange(-70, 71, 20) for m in range(1, 13)
              for x in [pd.Timestamp(2020, m, 15, tz="UTC") + pd.Timedelta(hours=24 / n * k) for k in range(n)]])
show("local-time edge of the top table u", rms(d[:, 0])); show("local-time edge of the top table v", rms(d[:, 1]))
print("top-table edges", e, "local-time bins", n)
