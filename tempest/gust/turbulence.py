"""Profile-coupled Dryden / von Karman turbulence scales (V3 s2.15; opt-in post-processing, no model weights).

mil_scales: the MIL-F-8785C / MIL-HDBK-1797 reference scales from the 6 m (20 ft) wind W20 alone:
  h < 1000 ft: L_w = h, L_u = L_v = h / (0.177 + 0.000823 h)^1.2, sigma_w = 0.1 W20,
               sigma_u = sigma_v = sigma_w / (0.177 + 0.000823 h)^0.4    (h in ft)
  h > 2000 ft: L = 1750 ft (Dryden) or 2500 ft (von Karman), sigma = sigma_hi (default 0.1 W20, the 1000 ft value)
  1000-2000 ft: linear in h between the two.
profile_scales: the same per member, then coupled to that member's own profile (BLH, Ri(z), N^2(z)):
  by day below the BLH, sigma is at least the convective (Lenschow) value from w*;
  elsewhere sigma is scaled by f(Ri): a peak (x1.5) where Ri nears 0.25 and an exponential collapse above it;
  in stable layers the lengths are capped by the buoyancy length sigma_w / N.
All inputs and outputs SI (m, m/s). Nothing else in the package calls this module.
"""
import numpy as np

FT = 0.3048
G = 9.80665
CP = 1004.0
RI_C = 0.25


def mil_scales(h, w20, form="dryden", sigma_hi=None):
    """MIL-F-8785C scales at height h (m AGL) for 6 m wind w20 (m/s): dict of sigma_u/v/w (m/s) and L_u/v/w (m)."""
    h, w20 = np.broadcast_arrays(np.asarray(h, float), np.asarray(w20, float))
    hf = np.clip(h / FT, 10.0, None)                                   # the low-altitude law is singular at h = 0; MIL starts at 10 ft
    lo = np.minimum(hf, 1000.0)
    k = 0.177 + 0.000823 * lo
    sw_lo, L_w_lo, L_u_lo = 0.1 * w20, lo, lo / k ** 1.2
    su_lo = sw_lo / k ** 0.4
    s_hi = 0.1 * w20 if sigma_hi is None else np.broadcast_to(np.asarray(sigma_hi, float), h.shape)
    L_hi = {"dryden": 1750.0, "vonkarman": 2500.0}[form]
    t = np.clip((hf - 1000.0) / 1000.0, 0.0, 1.0)                     # 0 at or below 1000 ft, 1 at or above 2000 ft
    mix = lambda a, b: (1 - t) * a + t * b
    su, sw = mix(su_lo, s_hi), mix(sw_lo, s_hi)
    L_u, L_w = mix(L_u_lo, L_hi) * FT, mix(L_w_lo, L_hi) * FT
    return {"sigma_u": su, "sigma_v": su.copy(), "sigma_w": sw, "L_u": L_u, "L_v": L_u.copy(), "L_w": L_w}


def theta_z(z, T):
    """Dry static energy temperature T + g z / cp: a height-only stand-in for potential temperature (no pressure in the members)."""
    return T + G / CP * z


def gradient_ri(z, u, v, T):
    """Gradient Richardson number and N^2 on layer midpoints: arrays (..., k-1) and the midpoint heights (k-1,)."""
    z = np.asarray(z, float)
    dz = np.diff(z)
    th = theta_z(z, T)
    n2 = G / (0.5 * (th[..., 1:] + th[..., :-1])) * np.diff(th, axis=-1) / dz
    s2 = (np.diff(u, axis=-1) / dz) ** 2 + (np.diff(v, axis=-1) / dz) ** 2
    return n2 / np.maximum(s2, 1e-6), n2, 0.5 * (z[1:] + z[:-1])


def bulk_blh(z, u, v, T, ri_c=RI_C, z0=0.03):
    """Boundary-layer height (m): lowest level where the bulk Ri from the lowest level exceeds ri_c (top level if never).

    Shear term floored by 100 u*^2 (Vogelezang & Holtslag 1996), u* from the log law at the lowest level, at least 0.1 m/s.
    """
    z = np.asarray(z, float)
    th = theta_z(z, T)
    du2 = (u - u[..., :1]) ** 2 + (v - v[..., :1]) ** 2
    ustar = np.maximum(0.4 * np.hypot(u[..., :1], v[..., :1]) / np.log(z[0] / z0), 0.1)
    rib = G / th[..., :1] * (th - th[..., :1]) * (z - z[0]) / (du2 + 100 * ustar ** 2)
    over = rib[..., 1:] > ri_c
    i = np.where(over.any(-1), over.argmax(-1) + 1, len(z) - 1)
    return z[i]


def ri_factor(ri):
    """Stability factor on sigma: 1 when unstable / neutral, x1.5 peak at Ri = 0.25, exponential collapse beyond."""
    ri = np.asarray(ri, float)
    peak = 1.0 + 0.5 * np.exp(-((ri - RI_C) / 0.1) ** 2) * (ri > 0)
    return peak * np.exp(-np.maximum(ri - RI_C, 0.0) / RI_C)


def profile_scales(z, u, v, T, day, blh=None, heat_flux=0.1, z0=0.03, form="dryden"):
    """Per-member turbulence scales on the member's own heights.

    z (k,) m AGL; u, v, T (n, k) m/s, m/s, K; day (n,) bool (local daytime); blh (n,) m or None (bulk-Ri estimate).
    heat_flux: kinematic surface heat flux (K m/s) for w* by day.
    shortcut: the members carry no surface flux, so w* uses this one clear-day value; upgrade when a flux channel exists.
    Returns dict of (n, k) arrays sigma_u/v/w, L_u/v/w, plus blh (n,) and w_star (n,).
    """
    z = np.asarray(z, float)
    u, v, T = (np.atleast_2d(np.asarray(a, float)) for a in (u, v, T))
    day = np.broadcast_to(np.asarray(day, bool), u.shape[:1])
    blh = bulk_blh(z, u, v, T, z0=z0) if blh is None else np.broadcast_to(np.asarray(blh, float), u.shape[:1])
    w10 = np.hypot(u[:, 0], v[:, 0])
    w20 = w10 * np.log(6.0 / z0) / np.log(z[0] / z0)                   # log law from the lowest member level to 6 m
    out = mil_scales(z[None, :], w20[:, None], form=form)
    ri, n2, zm = gradient_ri(z, u, v, T)
    ri_k = np.stack([np.interp(z, zm, r) for r in ri])                 # back to the member levels
    n2_k = np.stack([np.interp(z, zm, r) for r in n2])
    th0 = theta_z(z[0], T[:, 0])
    w_star = np.where(day, np.cbrt(G / th0 * blh * heat_flux), 0.0)
    zi = z[None, :] / blh[:, None]
    in_cbl = day[:, None] & (zi < 1.0)
    f = np.where(in_cbl, 1.0, ri_factor(ri_k))
    sw_conv = w_star[:, None] * 1.8 * np.cbrt(np.clip(zi, 0, 1)) * np.clip(1 - 0.8 * zi, 0, None)
    su_conv = 0.6 * w_star[:, None] * np.ones_like(zi)
    out["sigma_w"] = np.where(in_cbl, np.maximum(out["sigma_w"], sw_conv), out["sigma_w"] * f)
    for c in ("sigma_u", "sigma_v"):
        out[c] = np.where(in_cbl, np.maximum(out[c], su_conv), out[c] * f)
    stable = ~in_cbl & (n2_k > 0)
    lb = np.where(stable, out["sigma_w"] / np.sqrt(np.where(stable, n2_k, 1.0)), np.inf)
    for c in ("L_u", "L_v", "L_w"):
        out[c] = np.where(stable, np.clip(lb, 10.0, out[c]), out[c])
    out["blh"], out["w_star"] = blh, w_star
    return out
