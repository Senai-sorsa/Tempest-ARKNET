"""B5-01: uncapped boundary-layer depth and a C1 gate for it. numpy arrays and torch tensors, same code path.

    h = h_bl_softplus(raw)                1000 softplus(raw) + 100 m: smooth, > 100 m, no upper cap
    w = w_abl(z, h, delta)                1 below h - delta, 0 above h + delta, half cosine between (value and slope continuous)
    d = bulk_ri_depth(z, u, v, T)         first height where the bulk Richardson number passes 0.25 (numpy; NaN when it never does)
"""
import numpy as np

from tempest.geo.sh import _ns
from tempest.physics.constants import CP, G0

H_MIN, H_SCALE, DELTA, RI_C = 100.0, 1000.0, 200.0, 0.25


def h_bl_softplus(raw):
    xp = _ns(raw)
    sp = xp.nn.functional.softplus(raw) if xp.__name__ == "torch" else np.logaddexp(0.0, raw)
    return H_SCALE * sp + H_MIN


def w_abl(z, h_bl, delta=DELTA):
    """delta (m, > 0) is the half width. A depth under delta still gives w in [0, 1]."""
    xp = _ns(h_bl)
    s = (z - (h_bl - delta)) / (2 * delta)
    s = s.clamp(0, 1) if xp.__name__ == "torch" else np.clip(s, 0, 1)
    return 0.5 * (1 + xp.cos(np.pi * s))


def bulk_ri_depth(z, u, v, T, ri_c=RI_C, wind2_floor=0.1):
    """z (H,) m above ground; u, v (m/s), T (K) (..., H) -> depth (m), linear between the two levels around ri_c. NaN when no level passes it or a
    value up to that level is missing. The lowest level is the reference (dry potential temperature)."""
    z = np.asarray(z, float)
    u, v, T = (np.asarray(a, float) for a in (u, v, T))
    th = T + G0 / CP * z
    with np.errstate(invalid="ignore", divide="ignore"):
        ri = G0 / th[..., :1] * (th - th[..., :1]) * (z - z[0]) / np.maximum(u ** 2 + v ** 2, wind2_floor)
        over = ri > ri_c
    at = lambda a, i: np.take_along_axis(a, i[..., None], -1)[..., 0]
    k = over.argmax(-1)
    j = np.maximum(k - 1, 0)
    good = over.any(-1) & (k > 0) & (at(np.cumsum(~np.isfinite(ri), -1), k) == 0)
    lo, hi = np.where(good, at(ri, j), 0.0), np.where(good, at(ri, k), 1.0)
    return np.where(good, z[j] + (ri_c - lo) / (hi - lo) * (z[k] - z[j]), np.nan)
