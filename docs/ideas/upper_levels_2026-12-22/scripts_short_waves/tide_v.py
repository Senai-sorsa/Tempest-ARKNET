"""Daily 24 h tide in the north-south wind above the 34 km knot, reference form for serving (s1.192; numpy only). Table tide_v.npz: A (12 months, 30 levels, 91 lat, cos / sin of local solar hour) from MERRA-2 month means 1991-2021
(rk.py), z (30,) geometric m, lat (91,). part(): goes on the CLIMATOLOGY LAYER part of v only, times (1 - F1a weight): F1a knows the hour, and the 34 km knot already holds the tide there, so its share exp(-dz / 30 km) is taken off.
The month is slid (straight line between mid-months), 0 at the knot, 75 km value faded to 0 at 85 km. The top table level (77 km, top of the MERRA-2 model) is left out: 12 m/s within 2 deg of latitude there."""
import numpy as np
def part(b, lat, lon, doy, hour, z, zk=None):
    """lat, lon, doy (0-based), hour (UTC) scalars; z (k,) m above sea level -> v tide (k,) m/s; zk = height of the 34 km knot (m above sea level)."""
    A, zt = b["A"].astype(float)[:, :-1], b["z"].astype(float)[:-1]; zk = zt[8] if zk is None else zk; m = (doy / 30.4375 - .5) % 12; i = int(m); f = m - i; Am = (1 - f) * A[i] + f * A[(i + 1) % 12]
    la = b["lat"].astype(float); j = int(np.clip(np.searchsorted(la, lat) - 1, 0, la.size - 2)); w = (lat - la[j]) / (la[j + 1] - la[j]); q = (1 - w) * Am[:, j] + w * Am[:, j + 1]; h = 2 * np.pi * ((hour + lon / 15) % 24) / 24
    t = np.nan_to_num(q[:, 0] * np.cos(h) + q[:, 1] * np.sin(h)); z = np.asarray(z, float); x = np.interp(z, zt, t) - np.interp(zk, zt, t) * np.exp(-(z - zk) / 30e3)
    return np.where(z <= zk, 0, x * np.clip((85e3 - z) / 10e3, 0, 1))
