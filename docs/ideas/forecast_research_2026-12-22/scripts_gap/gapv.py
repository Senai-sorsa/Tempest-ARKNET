"""One variable at a time, month by month (under 200 MB, so no memory lock)."""
import os
import numpy as np
from fclib import VAR, crps, boot, BANDS
from gap import CO, g
from tempest.profiles.to_heights import HEIGHTS
CV = {v: {c: j - VAR[v].start for c, j in CO.items() if c.split()[0] == v} for v in VAR}


def loadv(year, var):
    """r = forecast + net shift - ERA5, sd: (case, lead, point, 44); obs (case, point, 44)"""
    assert year in (2021, 2022); s = VAR[var]; o = dict(r=[], sd=[], obs=[], valid=[])
    for m in range(1, 13):
        with np.load(f"{os.environ['FC']}/cube_{year}{m:02d}.npz") as z:
            n = len(z["valid"]); f = lambda k: z[k][..., s].reshape(n, 10, -1, 44).astype(np.float32)
            o["r"].append(f("err") + f("mu")); o["sd"].append(f("sd")); o["obs"].append(z["obs"][..., s].astype(np.float32)); o["valid"].append(z["valid"].astype("datetime64[h]"))
            st = {k: z[k] for k in ("lat", "lon", "oro", "point")}
    return {**{k: np.concatenate(v) for k, v in o.items()}, **st}
