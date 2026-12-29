"""Track 2 (34-90 km): Balanced Curvature-Aware Thermal Wind (CDTW) Regularizer & Diagnostic.

Enforces gradient-wind / thermal-wind balance in the stratosphere-mesosphere:
    du_g/dz = -(g / (f * T)) * dT/dy   (with equatorial Coriolis smooth regularization)
so 55-90 km zonal wind shear stays physically consistent with meridional temperature gradients.
"""
from __future__ import annotations

import math
import torch

OMEGA_EARTH = 7.2921159e-5
G0 = 9.80665


def regularized_coriolis(lat_deg: torch.Tensor, eps_lat_deg: float = 8.0) -> torch.Tensor:
    """Smooth equatorial-safe Coriolis parameter f_reg = 2*Omega*sign(lat)*sqrt(sin^2 + sin^2(eps))."""
    lat_rad = lat_deg * (math.pi / 180.0)
    s = torch.sin(lat_rad)
    s_eps = math.sin(math.radians(eps_lat_deg))
    sign = torch.where(s >= 0, torch.ones_like(s), -torch.ones_like(s))
    return 2.0 * OMEGA_EARTH * sign * torch.sqrt(s * s + s_eps * s_eps)


def thermal_wind_shear_target(
    T: torch.Tensor,
    dT_dy: torch.Tensor,
    lat_deg: torch.Tensor,
    g: float = G0,
) -> torch.Tensor:
    """Balanced vertical shear du_g/dz [s^-1] from temperature T [K] and meridional gradient dT/dy [K/m]."""
    f = regularized_coriolis(lat_deg).to(T.dtype)
    while f.ndim < T.ndim:
        f = f.unsqueeze(-1)
    return -(float(g) / (f * T.clamp(min=110.0))) * dT_dy


def cdtw_residual_loss(
    u: torch.Tensor,
    T: torch.Tensor,
    dT_dy: torch.Tensor,
    z_m: torch.Tensor,
    lat_deg: torch.Tensor,
    z_min: float = 34000.0,
    z_max: float = 85000.0,
) -> torch.Tensor:
    """Mid-latitude thermal-wind balance residual weighted by sin^2(lat) to respect equatorial ageostrophy."""
    z = z_m.to(u.dtype)
    dz = torch.diff(z, dim=-1).clamp(min=1.0)
    z_mid = 0.5 * (z[..., :-1] + z[..., 1:])
    mask = ((z_mid >= z_min) & (z_mid <= z_max)).to(u.dtype)
    du_dz = torch.diff(u, dim=-1) / dz
    T_mid = 0.5 * (T[..., :-1] + T[..., 1:])
    dT_dy_mid = 0.5 * (dT_dy[..., :-1] + dT_dy[..., 1:])
    du_dz_bal = thermal_wind_shear_target(T_mid, dT_dy_mid, lat_deg)
    lat_w = (torch.sin(lat_deg * (math.pi / 180.0)) ** 2).to(u.dtype)
    while lat_w.ndim < du_dz.ndim:
        lat_w = lat_w.unsqueeze(-1)
    diff2 = ((du_dz - du_dz_bal) ** 2) * mask * lat_w
    return diff2.sum() / (mask.sum().clamp(min=1.0) * lat_w.mean().clamp(min=1e-4))
