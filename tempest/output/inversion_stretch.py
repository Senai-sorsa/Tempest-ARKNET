"""V3 s1.208 ground inversions (opt-in recipe step `inv` of v3_post_stack_snap, after `pair`).

Poleward of 23.5 deg the members promise a T rise from 10 to 300 m of > 2 K about .10 of the time where balloons show .16.
A member with rise g = T(300 m) - T(10 m) gets g' = g + c max(g - g0, 0), by cooling its T below 300 m: most at the lowest
level, linearly less up to nothing at 300 m. One c and g0 for both belts (the repair of x15, ONE=1), fitted on all 2019-21
cases (scripts/global/v3_s1208_fit_stretch.py). Tropics, rows with a non-finite value and levels from 300 m up are unchanged.
Maths copied from docs/ideas/upper_levels_2026-12-22/scripts_flight/x15_inversion_stretch.py (nothing imported).
Only T moves; derived 2 m T and humidity must be taken from the moved 10 m T by the caller.
"""
import json
import numpy as np

COEF = "data/kit/v3/s1208/stretch_coef.json"


def load(path=COEF):
    with open(path, encoding="utf8") as f:
        d = json.load(f)
    return float(d["c"]), float(d["g0"])


def apply(T, lat, h, c, g0, poleward=23.5, top=300.):
    """Members T (n, M, L) at lat (n,) and heights h (L,) -> new T."""
    T0 = np.asarray(T, float); out = T0.copy(); h = np.asarray(h, float)
    i3 = int(np.argmin(abs(h - top))); ok = np.isfinite(T0).all((1, 2)) & (abs(np.asarray(lat, float)) >= poleward)
    if not ok.any() or c == 0:
        return out
    g = T0[ok][..., i3] - T0[ok][..., 0]; add = c * np.maximum(g - g0, 0)
    out[np.ix_(np.flatnonzero(ok), np.arange(T0.shape[1]), np.arange(i3))] -= add[..., None] * (1 - (h[:i3] - h[0]) / (h[i3] - h[0]))
    return out
