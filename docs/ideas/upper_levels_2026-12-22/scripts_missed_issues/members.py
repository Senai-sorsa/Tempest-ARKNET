"""Make the 0-18 km climate members of the shipped api at a few places once (no scoring, no observations) and store them.
Usage: members.py <cache.pkl>. Places: tropics, mid latitude, high ground, pole, both sides of the date line."""
import pickle, sys
import pandas as pd
from tempest_arknet import api
S = {"trop": (0.0, -60.0, 50.0), "mid": (40.0, -100.0, 700.0), "south": (-52.0, 20.0, 0.0), "arct": (70.0, 25.0, 50.0),
     "high": (-16.5, -68.2, 4000.0), "plat": (33.0, 90.0, 4800.0), "npole": (90.0, 0.0, 0.0), "spole": (-90.0, 0.0, 2800.0),
     "dlE": (52.0, 179.99, 0.0), "dlW": (52.0, -179.99, 0.0)}
T = {"jan": "2021-01-15 12:00", "jul": "2021-07-15 12:00"}
out = {}
for s, (la, lo, el) in S.items():
    for m, w in T.items():
        site, t = api.LaunchSite(s, la, lo, el), pd.Timestamp(w, tz="UTC")
        atm, info = api._global_climate_set(site, t, 100, 7)
        out[s, m] = (site, t, atm, {k: info.get(k) for k in ("quality", "ground_m", "dz_m", "site_shift")})
        print(s, m, info.get("ground_m"), info.get("dz_m"), info.get("site_shift"), flush=True)
g = api._global_runtime(api.GLOBAL_BUNDLE)
out["noise_dim"], out["nu"], out["chi"] = g.noise_dim, g.nu, g.chi_dims
pickle.dump(out, open(sys.argv[1], "wb"))
