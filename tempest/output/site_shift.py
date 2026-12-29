"""Site-elevation shift for the global runtime's samples (post-processing; the model never sees the site elevation).

The global model's 44 heights are above its 0.25 deg grid orography. A launch site dz = site - grid metres away from it gets
(n, 179) physical rows moved to heights above the site, by one of:
  "fade1500"  the regional rule (tempest.generator.sample.to_site = tempest_weather._core.site_shift): T shifted by
              -LAPSE * dz * exp(-h / 1500 m), dew point kept, t2m by -LAPSE * dz, sp hypsometric, winds unchanged.
              Only the lowest ~1.5 km move.
  "reindex"   the column read at the same absolute altitude: the value at h above the site is the sample's value at
              h + dz above the grid (linear in height; humidity through the dew point). Below the model's lowest level
              (site under the grid): T extrapolated with the standard lapse rate (t_below="std") or the sample's own
              10-500 m lapse clipped to [-3, 9.8] K/km ("own"); wind held at its 10 m value ("hold") or log-reduced toward
              the new ground ("log"); dew-point depression of the 10 m level kept. Above 18 km (site above grid): the
              17.5-18 km gradient continued. t2m by the 10 m T change, rh2m dew point kept, sp hypsometric (as fade1500).
              "reindex" (the default) re-reads T and humidity only and leaves u, v as the model gave them;
              "reindex_all" re-reads the winds too. Chosen on 2024 cases (site_elev_variants.py, progress log): the same
              T gains, while re-read winds were borderline worse at 0-1 km (v CRPS +0.03, u/v cov90 -0.02 to -0.03).
  "member_lapse" (opt-in, PC2 M1): below MEMBER_BLEND[0] every member keeps its own steps in height above the ground and moves
              by its own 500-1500 m lapse, T(h) - G dz (dew-point depression kept); from MEMBER_BLEND[1] up it is "reindex";
              smoothstep between. "reindex" hands every member the same standard-lapse steps under the model's ground.
Deterministic per row: no draws, no reordering.
"""
import numpy as np

from tempest_weather._core import LAPSE, es_liquid   # GX8: same constant / formula as tempest.generator.sample, without importing torch
from tempest.profiles.thermo import RD
from tempest.profiles.to_heights import HEIGHTS, PROFILE

METHODS = ("fade1500", "reindex", "reindex_all", "member_lapse")
DEFAULT = "reindex"
H = np.asarray(HEIGHTS, np.float64)
NH = len(H)
Z0_LOG = 0.1                  # m, roughness for the "log" wind reduction below the model's ground
MEMBER_BLEND = (300.0, 1500.0)  # m, "member_lapse": boundary-layer scale, fixed, not tuned
GAMMA_CLIP = (-0.003, 0.0098)  # K/m, own-lapse range: a modest inversion .. dry adiabatic


def _dewpoint(t, rh):
    """T (K), RH (%) -> dew point (K) over liquid water (inverse of es_liquid); RH floored at 0.5 %."""
    y = np.log(np.clip(rh, 0.5, 100.0) / 100.0 * es_liquid(t) / 611.21)
    return (y * 32.19 - 17.502 * 273.16) / (y - 17.502)


def _read(a, z):
    """a (n, NH) on H, z (n, NH) model heights -> a at z: linear inside, the end segments' gradients outside."""
    i = np.clip(np.searchsorted(H, z, "right") - 1, 0, NH - 2)
    f = (z - H[i]) / (H[i + 1] - H[i])
    lo, hi = np.take_along_axis(a, i, 1), np.take_along_axis(a, i + 1, 1)
    return lo + f * (hi - lo)


def reindex(phys, dz, t_below="std", wind_below="hold", shift_wind=True, sp_t="std", member_blend=None):
    """(n, 179) rows above the grid -> above a site dz metres higher (in place; dz a number or one per row).
    shift_wind=False leaves u, v as the model gave them (re-index T / humidity only).
    sp_t: layer-mean T for the hypsometric sp shift; "std" = t2 - LAPSE*dz/2 (past behaviour), "column" = mean of the grid-ground
    and site T read from the column (blueprint item 8: follows an inversion instead of assuming the standard lapse)."""
    # member_blend (h1, h2): the "member_lapse" rule of the module text; None = off
    n = len(phys)
    dz = np.broadcast_to(np.asarray(dz, np.float64), (n,))
    iu, iv, iT, iR = (PROFILE.index(k) * NH for k in ("u", "v", "T", "RH"))
    j = len(PROFILE) * NH
    T = phys[:, iT:iT + NH].astype(np.float64)
    td = _dewpoint(T, phys[:, iR:iR + NH].astype(np.float64))
    z = H[None, :] + dz[:, None]                                     # model height of each output height
    below = z < H[0]
    T_new, td_new = _read(T, z), _read(td, z)
    if below.any():                                                  # under the model's lowest level: no data there, extrapolate
        g = np.full(n, LAPSE)
        if t_below == "own":
            k500 = int(np.flatnonzero(H == 500)[0])
            g = np.clip((T[:, 0] - T[:, k500]) / (H[k500] - H[0]), *GAMMA_CLIP)
        elif t_below != "std":
            raise ValueError(f"t_below must be 'std' or 'own', got {t_below!r}")
        t_ext = T[:, :1] - g[:, None] * (z - H[0])
        T_new = np.where(below, t_ext, T_new)
        td_new = np.where(below, t_ext - (T[:, :1] - td[:, :1]), td_new)   # dew-point depression of the lowest level kept
    if member_blend is not None:
        k5, k15 = (int(np.flatnonzero(H == h)[0]) for h in (500, 1500))
        s = np.clip((H - member_blend[0]) / (member_blend[1] - member_blend[0]), 0, 1); w = s * s * (3 - 2 * s)
        t_own = T - (T[:, k5] - T[:, k15])[:, None] / (H[k15] - H[k5]) * dz[:, None]
        T_new, td_new = (1 - w) * t_own + w * T_new, (1 - w) * (t_own - (T - td)) + w * td_new
    for c in (iu, iv) if shift_wind else ():
        a = phys[:, c:c + NH].astype(np.float64)
        w = _read(a, np.maximum(z, H[0]))                             # held at 10 m below the model's ground
        if wind_below == "log":
            ref = H[0] - dz                                           # the model's 10 m level, in heights above the site
            r = np.log(H[None, :] / Z0_LOG) / np.log(np.maximum(ref, H[0])[:, None] / Z0_LOG)
            w = np.where(below, a[:, :1] * np.minimum(r, 1.0), w)
        elif wind_below != "hold":
            raise ValueError(f"wind_below must be 'hold' or 'log', got {wind_below!r}")
        phys[:, c:c + NH] = w
    t2 = phys[:, j].astype(np.float64)
    dt10 = T_new[:, 0] - T[:, 0]
    if sp_t not in ("std", "column"):
        raise ValueError(f"sp_t must be 'std' or 'column', got {sp_t!r}")
    t_mean = t2 + dt10 / 2 if sp_t == "column" else t2 - LAPSE * dz / 2
    phys[:, j + 1] *= np.exp(-9.80665 * dz / (RD * t_mean))
    phys[:, j + 2] = np.clip(phys[:, j + 2] * es_liquid(t2) / es_liquid(t2 + dt10), 0, 100)
    phys[:, j] = t2 + dt10
    phys[:, iR:iR + NH] = np.clip(100.0 * es_liquid(np.minimum(td_new, T_new)) / es_liquid(T_new), 0, 100)
    phys[:, iT:iT + NH] = T_new
    return phys


def apply(phys, dz, method=DEFAULT, **kw):
    """(n, 179) -> shifted in place by `method` (METHODS); dz = site - grid (m)."""
    if method == "fade1500":
        from tempest.generator.sample import to_site   # torch only on this path
        return to_site(phys, 0.0, dz)
    if method in ("reindex", "reindex_all"):
        return reindex(phys, dz, shift_wind=method == "reindex_all", **kw)
    if method == "member_lapse":
        return reindex(phys, dz, shift_wind=False, member_blend=MEMBER_BLEND, **kw)
    raise ValueError(f"site_shift must be one of {METHODS}, got {method!r}")


# ---- B5-01: 0-50 m surface-layer closure (opt-in; no method above calls it)
MOST_K, MOST_LAPSE, MOST_USTAR_MIN, MOST_ZETA = 0.40, 0.0098, 0.05, 10.0
_BH = (1.0, 2 / 3, 5.0, 0.35)


def psi_m(zeta):
    """Integrated momentum correction: Businger-Dyer / Paulson for zeta < 0, Beljaars-Holtslag 1991 for zeta >= 0."""
    z = np.asarray(zeta, np.float64)
    a, b, c, d = _BH
    x = (1 - 16 * np.minimum(z, 0)) ** 0.25
    p = np.maximum(z, 0)
    return np.where(z < 0, 2 * np.log((1 + x) / 2) + np.log((1 + x ** 2) / 2) - 2 * np.arctan(x) + np.pi / 2,
                    -(a * p + b * (p - c / d) * np.exp(-d * p) + b * c / d))


def psi_h(zeta):
    """The same for heat."""
    z = np.asarray(zeta, np.float64)
    a, b, c, d = _BH
    x = (1 - 16 * np.minimum(z, 0)) ** 0.25
    p = np.maximum(z, 0)
    return np.where(z < 0, 2 * np.log((1 + x ** 2) / 2),
                    -((1 + 2 / 3 * a * p) ** 1.5 + b * (p - c / d) * np.exp(-d * p) + b * c / d - 1))


def most_safe_0_50m_closure(z, z0, ustar, L, theta0=None, thstar=0.0, clamp=True):
    """Wind speed (m/s) and, with theta0 (K), temperature (K) at z (m above ground, 0-50 m) from the roughness z0 (m), the friction velocity ustar
    (m/s), the Obukhov length L (m; inf = neutral) and the temperature scale thstar (K). All arguments broadcast.
    + psi_m(z0 / L) and + psi_h(z0h / L) are the lower limits of the integrals: without them the wind at z0 is not zero.
    clamp=False returns the wind before the floor at 0 (tests). -> (U, T or None)"""
    z, z0, ustar, L = (np.asarray(v, np.float64) for v in (z, z0, ustar, L))
    ze, z0h, us = np.maximum(z, z0 + 0.1), np.maximum(0.1 * z0, 1e-5), np.maximum(ustar, MOST_USTAR_MIN)
    inv = 1 / np.where(L == 0, 1e-9, L)

    def zt(h):
        return np.clip(h * inv, -MOST_ZETA, MOST_ZETA)
    U = us / MOST_K * (np.log(ze / z0) - psi_m(zt(ze)) + psi_m(zt(z0)))
    T = None
    if theta0 is not None:
        T = theta0 + np.asarray(thstar) / MOST_K * (np.log(ze / z0h) - psi_h(zt(ze)) + psi_h(zt(z0h))) - MOST_LAPSE * z
    return (np.maximum(U, 0) if clamp else U), T


try:
    from tempest.output.efb_closure import efb_safe_0_50m_closure, h_bl_unfloored  # Track 1 B-T2 EFB closure
except ImportError:
    efb_safe_0_50m_closure = None
    h_bl_unfloored = None
