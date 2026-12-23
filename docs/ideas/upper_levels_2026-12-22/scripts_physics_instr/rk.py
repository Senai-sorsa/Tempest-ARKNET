"""Shared: rocketsonde file (path is given on the command line, never copied here), served v layer, MERRA-2 daily tide."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
RK = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else None
from common import *
from common import crps_g, boot_ratio, bi, BANDS, ZO, np, uf
ZG = uf.geometric(ZO)                                        # 21 geometric heights of the served levels, 36-76 km


def rockets(keys=("U", "V", "T")):
    r = np.load(RK, allow_pickle=False); t = r["t"]; day = t.astype("M8[D]")
    d = dict(st=r["station"].astype(str), lat=r["lat"].astype(float), lon=(r["lon"].astype(float) + 180) % 360 - 180,
             month=t.astype("M8[M]").astype(int) % 12, year=t.astype("M8[Y]").astype(int) + 1970, day=day.astype(int),
             hour=(t - day.astype("M8[m]")).astype(int) / 60.0, tsen=r["tsen"], wsen=r["wsen"], z=r["Z"].astype(float))
    d["lst"] = (d["hour"] + d["lon"] / 15) % 24
    d.update({k: r[k].astype(float) for k in keys}); return d


def tide(var):
    """24 h sun-following part from MERRA-2 1991-2021 month means at 00 and 12 UTC (half their difference holds the odd harmonics only).
    -> function(month, lat, lst) giving (n, 30) on uf.Z, and the raw coefficients (12, 30, 91, 2)."""
    with np.load("data/kit/v3/d6/merra2_clim.npz", allow_pickle=False) as c:
        assert int(c["fit_last"]) <= 2021
        m = c["mean"][:, :, ["T", "U", "V"].index(var)].astype(float); la, lo = c["lat"], np.deg2rad(c["lon"].astype(float))
    D = 0.5 * (m[:, 0] - m[:, 1]).reshape(12, 30, la.size, lo.size)
    A = np.stack([2 * np.nanmean(D * np.cos(lo), -1), 2 * np.nanmean(D * np.sin(lo), -1)], -1)
    def f(month, lat, lst):
        j = np.clip(np.searchsorted(la, lat) - 1, 0, la.size - 2); w = ((lat - la[j]) / (la[j + 1] - la[j]))[:, None, None]
        q = (1 - w) * A[month, :, j] + w * A[month, :, j + 1]; h = 2 * np.pi * lst / 24
        return q[..., 0] * np.cos(h)[:, None] + q[..., 1] * np.sin(h)[:, None]
    return f, A
