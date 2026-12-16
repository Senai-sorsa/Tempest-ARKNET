"""V3-01 (row 0ov): geodesy, frames and solar geometry utilities (pure math, opt-in; no serving path calls them).

    from tempest.profiles import geo
    x, y, z = geo.geodetic_to_ecef(lat, lon, h)          # WGS84, metres
    e, n, u = geo.ecef_to_enu(dx, dy, dz, lat0, lon0)    # rotate an ECEF vector (wind or offset) into local ENU
    H = geo.geopotential_height(z_msl, lat)              # geopotential metres (g0 = 9.80665), WGS84 normal gravity
    zen, az = geo.solar_angles(time, lat, lon)           # deg; NOAA / Spencer low-precision formulas (~0.1-0.5 deg)

Gravity itself lives in tempest.profiles.thermo.gravity_wgs84 (Somigliana + 2nd-order height series); this module
reuses it. Geoid undulation (EGM96 / EGM2008) needs a grid file and is a Stage 2 item.
"""
import numpy as np

from tempest.profiles.thermo import G0, WGS84_A, WGS84_E2, WGS84_F, gravity_wgs84


def geodetic_to_ecef(lat, lon, h):
    """Geodetic lat / lon (deg) and ellipsoidal height h (m) -> ECEF x, y, z (m), WGS84."""
    p, l = np.radians(lat), np.radians(lon); h = np.asarray(h, float)
    n = WGS84_A / np.sqrt(1 - WGS84_E2 * np.sin(p) ** 2)
    return ((n + h) * np.cos(p) * np.cos(l), (n + h) * np.cos(p) * np.sin(l), (n * (1 - WGS84_E2) + h) * np.sin(p))


def ecef_to_geodetic(x, y, z, iters=6):
    """ECEF (m) -> geodetic lat, lon (deg), h (m). Bowring start + fixed-point iterations (< 1e-9 m after 6)."""
    x, y, z = (np.asarray(v, float) for v in (x, y, z))
    lon = np.arctan2(y, x); r = np.hypot(x, y)
    lat = np.arctan2(z, r * (1 - WGS84_E2))
    for _ in range(iters):
        n = WGS84_A / np.sqrt(1 - WGS84_E2 * np.sin(lat) ** 2)
        h = r / np.cos(lat) - n
        lat = np.arctan2(z, r * (1 - WGS84_E2 * n / (n + h)))
    n = WGS84_A / np.sqrt(1 - WGS84_E2 * np.sin(lat) ** 2)
    h = r / np.cos(lat) - n
    return np.degrees(lat), np.degrees(lon), h


def _enu_rot(lat0, lon0):
    p, l = np.radians(lat0), np.radians(lon0)
    sp, cp, sl, cl = np.sin(p), np.cos(p), np.sin(l), np.cos(l)
    return np.array([[-sl, cl, 0 * sp], [-sp * cl, -sp * sl, cp], [cp * cl, cp * sl, sp]])


def ecef_to_enu(dx, dy, dz, lat0, lon0):
    """Rotate an ECEF vector (offset or wind, any units) to local east, north, up at (lat0, lon0)."""
    r = _enu_rot(lat0, lon0)
    return tuple(r[i, 0] * dx + r[i, 1] * dy + r[i, 2] * dz for i in range(3))


def enu_to_ecef(e, n, u, lat0, lon0):
    r = _enu_rot(lat0, lon0)
    return tuple(r[0, i] * e + r[1, i] * n + r[2, i] * u for i in range(3))


def enu_to_ned(e, n, u):
    """ENU -> NED (north, east, down); a wind (u, v, w) in ENU is (v, u, -w) in NED."""
    return n, e, -np.asarray(u)


def geopotential_height(z, lat, n=2000):
    """Geopotential height H (m', g0 = 9.80665) of geometric height z (m above the ellipsoid) at geodetic lat (deg):
    H = (1 / g0) * int_0^z g(lat, z') dz', with g = WGS84 normal gravity. Trapezoid on n steps (error < 1 mm at 100 km)."""
    z = np.asarray(z, float); lat = np.broadcast_to(np.asarray(lat, float), z.shape)
    s = np.linspace(0.0, 1.0, n + 1)
    zz = z[..., None] * s
    g = gravity_wgs84(lat[..., None], zz)
    return np.trapezoid(g, zz, axis=-1) / G0 if hasattr(np, "trapezoid") else np.trapz(g, zz, axis=-1) / G0


def geometric_height(H, lat, iters=8):
    """Inverse of geopotential_height (Newton steps on dH/dz = g / g0)."""
    H = np.asarray(H, float); z = H.copy()
    for _ in range(iters):
        z = z - (geopotential_height(z, lat) - H) * G0 / gravity_wgs84(lat, z)
    return z


def _day_frac(t):
    t = np.asarray(t, "datetime64[s]")
    y0 = t.astype("datetime64[Y]")
    doy = (t - y0).astype("timedelta64[s]").astype(float) / 86400.0           # days since 1 Jan 00 UTC
    ny = ((y0 + 1).astype("datetime64[D]") - y0.astype("datetime64[D]")).astype(float)
    hr = (t - t.astype("datetime64[D]")).astype("timedelta64[s]").astype(float) / 3600.0
    return doy, ny, hr


def solar_declination_eot(t):
    """Solar declination (deg) and equation of time (min), Spencer (1971) / NOAA low-precision series."""
    doy, ny, hr = _day_frac(t)
    g = 2 * np.pi / ny * (np.floor(doy) + (hr - 12) / 24)
    eot = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    dec = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g)
           - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    return np.degrees(dec), eot


def local_solar_time(t, lon):
    """Apparent local solar time (hours, 0-24) at longitude lon (deg east)."""
    _, eot = solar_declination_eot(t)
    _, _, hr = _day_frac(t)
    return np.mod(hr + (eot + 4 * np.asarray(lon, float)) / 60.0, 24.0)


def solar_angles(t, lat, lon):
    """Solar zenith and azimuth (deg, azimuth clockwise from north) at UTC time t, geodetic lat / lon (deg).
    No refraction; ~0.1-0.5 deg accuracy (enough for day / night and boundary-layer regime flags)."""
    dec, _ = solar_declination_eot(t)
    ha = np.radians(15.0 * (local_solar_time(t, lon) - 12.0))
    p, d = np.radians(lat), np.radians(dec)
    cz = np.clip(np.sin(p) * np.sin(d) + np.cos(p) * np.cos(d) * np.cos(ha), -1, 1)
    zen = np.arccos(cz)
    az = np.arctan2(-np.sin(ha) * np.cos(d), np.cos(p) * np.sin(d) - np.sin(p) * np.cos(d) * np.cos(ha))
    return np.degrees(zen), np.mod(np.degrees(az), 360.0)
