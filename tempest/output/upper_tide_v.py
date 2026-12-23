"""V3 s1.192: daily 24 h tide in the north-south wind above the 34 km knot (numpy only).

Maths copied from docs/ideas/upper_levels_2026-12-22/scripts_short_waves/tide_v.py (`part`), nothing imported from there.
Table tide_v.npz: A (12 months, 30 levels, 91 lat, cos / sin of local solar hour) from MERRA-2 month means 1991-2021,
z (30,) geometric m, lat (91,). The tide goes on the climatology layer part of v only (api multiplies it by 1 - F1a weight
through the blend): the month is slid (straight line between mid-months), 0 at and below the knot, the knot's own share
taken off with exp(-dz / 30 km), the value faded to 0 from 75 to 85 km. The top table level (77 km) is left out."""
import numpy as np


def load(path):
    """-> dict A (12, 30, nlat, 2) float64, z (30,), lat (nlat,); ValueError on a wrong layout."""
    with np.load(path, allow_pickle=False) as z:
        b = {k: z[k] for k in z.files}
    A, zt, la = b.get("A"), b.get("z"), b.get("lat")
    if A is None or zt is None or la is None or A.ndim != 4 or A.shape[0] != 12 or A.shape[-1] != 2 \
            or A.shape[1] != zt.size or A.shape[2] != la.size or zt.size < 10:
        raise ValueError(f"{path}: not a tide_v table (A (12, nz, nlat, 2), z, lat)")
    return dict(A=A.astype(float), z=zt.astype(float), lat=la.astype(float))


def part(b, lat, lon, doy, hour, z, zk=None):
    """lat, lon, doy (0-based), hour (UTC) scalars; z (k,) m above sea level -> v tide (k,) m/s; zk = height of the
    34 km knot (m above sea level; None = table level 8)."""
    A, zt = np.asarray(b["A"], float)[:, :-1], np.asarray(b["z"], float)[:-1]
    zk = zt[8] if zk is None else zk
    m = (doy / 30.4375 - .5) % 12
    i = int(m)
    f = m - i
    Am = (1 - f) * A[i] + f * A[(i + 1) % 12]
    la = np.asarray(b["lat"], float)
    j = int(np.clip(np.searchsorted(la, lat) - 1, 0, la.size - 2))
    w = (lat - la[j]) / (la[j + 1] - la[j])
    q = (1 - w) * Am[:, j] + w * Am[:, j + 1]
    h = 2 * np.pi * ((hour + lon / 15) % 24) / 24
    t = np.nan_to_num(q[:, 0] * np.cos(h) + q[:, 1] * np.sin(h))
    z = np.asarray(z, float)
    x = np.interp(z, zt, t) - np.interp(zk, zt, t) * np.exp(-(z - zk) / 30e3)
    return np.where(z <= zk, 0, x * np.clip((85e3 - z) / 10e3, 0, 1))
