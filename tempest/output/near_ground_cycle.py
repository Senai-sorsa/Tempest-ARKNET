"""s1.217 (opt-in): daily cycle of near-ground wind speed.

The served model keeps about .02 of the real 10 m wind daily cycle (peer report 2026-12-23, airports 2022-23). This module
moves member wind speeds by a table offset that depends on the local solar hour, the height above the grid ground, the
month group and the latitude belt, and fades to 0 by 1 km. Members keep their direction; a speed never goes below 0.

    from tempest.output import near_ground_cycle as ngc
    tab = ngc.load("data/kit/v3/s1217/cycle_le2018.npz")
    x = ngc.apply(x, tab, lat, lon, when)       # x (n, 179) physical members, columns u 0..43, v 44..87

global_atmosphere.NEAR_GROUND_CYCLE = path turns it on inside GlobalAtmosphere.sample; None (default) = unchanged output.
Table file (scripts/global/v3_s1217_fit_cycle.py): off (belts, 4 month groups, 8 solar-hour bins, len(Z)) m/s,
z (heights, m), belts (edges), tested (belts,) bool, meta (json).
"""
import json

import numpy as np

BELTS = np.array([-90.0, -23.5, 23.5, 55.0, 90.0])   # S, tropics, N 23.5-55 (the Lindenberg mast belt), N > 55
Z = np.array([10.0, 50.0, 100.0, 150.0, 200.0, 300.0, 500.0, 750.0])   # model heights below 1 km (columns 0..7)
BIN_H = np.arange(0, 24, 3, dtype=float)              # solar-hour bin centres
TOP_M = 1000.0                                       # the offset is 0 from here up
NU = 44                                              # heights per variable: u 0..43, v 44..87

_CACHE = {}


def belt(lat):
    """latitude -> belt index 0..3"""
    return int(np.clip(np.searchsorted(BELTS, float(lat), side="right") - 1, 0, len(BELTS) - 2))


def month_group(month):
    """1..12 -> 0 DJF, 1 MAM, 2 JJA, 3 SON"""
    return (int(month) % 12) // 3


def solar_hour(when, lon):
    import pandas as pd
    t = pd.Timestamp(when)
    t = t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t
    return (t.hour + t.minute / 60.0 + t.second / 3600.0 + float(lon) / 15.0) % 24.0


def fade(z_m):
    """1 at <= 100 m, falling linearly in log height to 0 at TOP_M"""
    z = np.asarray(z_m, float)
    return np.clip(1.0 - np.log10(np.maximum(z, 100.0) / 100.0) / np.log10(TOP_M / 100.0), 0.0, 1.0)


def load(path):
    if path not in _CACHE:
        with np.load(path, allow_pickle=False) as d:
            tab = {k: d[k] for k in d.files}
        off = np.asarray(tab["off"], float)
        if off.shape != (len(BELTS) - 1, 4, len(BIN_H), len(Z)) or not np.isfinite(off).all():
            raise ValueError(f"{path}: off must be finite with shape {(len(BELTS) - 1, 4, len(BIN_H), len(Z))}, got {off.shape}")
        if not np.allclose(tab["z"], Z) or not np.allclose(tab["belts"], BELTS):
            raise ValueError(f"{path}: heights or belts differ from near_ground_cycle.Z / BELTS")
        tab["off"] = off
        tab["meta"] = json.loads(str(tab["meta"])) if "meta" in tab else {}
        _CACHE[path] = tab
    return _CACHE[path]


def offsets(tab, lat, lon, when):
    """-> (len(Z),) m/s speed offset at Z for this place and time (periodic linear interpolation in solar hour)"""
    import pandas as pd
    sh = solar_hour(when, lon)
    k = sh / 3.0
    i0 = int(np.floor(k)) % 8
    f = k - np.floor(k)
    o = tab["off"][belt(lat), month_group(pd.Timestamp(when).month)]
    return (1.0 - f) * o[i0] + f * o[(i0 + 1) % 8]


def apply(x, tab, lat, lon, when):
    """x (n, >= 88) physical members -> copy with wind speed at heights Z moved by the table offset (direction kept, speed >= 0)"""
    off = offsets(tab, lat, lon, when)
    if not off.any():
        return x
    y = np.array(x, copy=True)
    k = np.arange(len(Z))
    u, v = y[:, k].astype(np.float64), y[:, NU + k].astype(np.float64)
    s = np.hypot(u, v)
    s2 = np.maximum(s + off[None, :], 0.0)
    r = np.where(s > 1e-6, s2 / np.where(s > 1e-6, s, 1.0), 1.0)
    y[:, k] = (u * r).astype(y.dtype)
    y[:, NU + k] = (v * r).astype(y.dtype)
    return y
