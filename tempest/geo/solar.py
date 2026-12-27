"""B5-01 solar clock: where a time stands in the local daylight, for any latitude and day, always finite. numpy arrays and torch tensors.

    solar_clock(lat, doy_sin, doy_cos, hour_sin, hour_cos) -> (..., 5) [tau_sol, cosz, dcosz, polar_night, midnight_sun]
tau_sol = (t - sunrise) / (sunset - sunrise): 0 at sunrise, 0.5 at solar noon, 1 at sunset. At night it runs on past 1 (evening) or under 0
(before dawn), clipped to [-1, 2]. No sunrise: 0 in polar night and 0.5 under the midnight sun, with the flag set. hour is local solar hour.
Declination, zenith angle and its change per hour as scripts/global/add_solar_feature.py.
"""
import math

from tempest.geo.sh import _ns

NAMES = ["sol_tau", "sol_cosz", "sol_dcosz", "sol_polar_night", "sol_midnight_sun"]
EPS = 1e-3                      # rad: a half day shorter than this (14 s) counts as polar night, a half night that short as midnight sun


def solar_clock(lat, doy_sin, doy_cos, hour_sin, hour_cos):
    xp = _ns(lat)
    atan2, acos, clip = (xp.atan2, xp.acos, xp.clamp) if xp.__name__ == "torch" else (xp.arctan2, xp.arccos, xp.clip)
    g = atan2(doy_sin, doy_cos)
    dec = (0.006918 - 0.399912 * xp.cos(g) + 0.070257 * xp.sin(g) - 0.006758 * xp.cos(2 * g) + 0.000907 * xp.sin(2 * g)
           - 0.002697 * xp.cos(3 * g) + 0.00148 * xp.sin(3 * g))
    phi = clip(lat, -89.999, 89.999) * (math.pi / 180)
    H = atan2(-hour_sin, -hour_cos)                    # hour angle, 0 at solar noon
    a, b = xp.sin(phi) * xp.sin(dec), xp.cos(phi) * xp.cos(dec)
    H0 = acos(clip(-xp.tan(phi) * xp.tan(dec), -1, 1))
    pn, ms = H0 < EPS, H0 > math.pi - EPS
    tau = clip((H + H0) / (2 * clip(H0, EPS, math.pi)), -1, 2)
    zero = tau * 0
    tau = xp.where(pn, zero, xp.where(ms, zero + 0.5, tau))
    return xp.stack([tau, a + b * xp.cos(H), -b * xp.sin(H) * (2 * math.pi / 24), xp.where(pn, zero + 1, zero), xp.where(ms, zero + 1, zero)], -1)
