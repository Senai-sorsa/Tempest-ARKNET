"""Track 2 (34-90 km): Hydrostatic Clamped Cubic B-Spline MLT Closure + Geopotential Gravity.

Replaces the 55-80 km MSIS/T_blend splicing kink with a C2-continuous clamped cubic B-spline
over temperature/virtual temperature and integrates hydrostatic ln(p) with exact WGS-84/Somigliana
latitude- and altitude-dependent gravity g(lat, z).
"""
from __future__ import annotations

import math
import numpy as np
import torch
import torch.nn as nn

R_D = 287.052874
G_EQ = 9.7803253359
K_SOM = 0.00193185265241
E2_WGS = 0.00669437999014
R_EARTH = 6371008.7714


def somigliana_gravity(lat_deg, z_m):
    """Latitude- and altitude-dependent gravitational acceleration g(lat, z) [m/s^2]."""
    if isinstance(z_m, torch.Tensor):
        lat_rad = torch.as_tensor(lat_deg, dtype=z_m.dtype, device=z_m.device) * (math.pi / 180.0)
        sin2 = torch.sin(lat_rad) ** 2
        g0 = G_EQ * (1.0 + K_SOM * sin2) / torch.sqrt(1.0 - E2_WGS * sin2)
        if g0.ndim == 1 and z_m.ndim == 1 and g0.shape[0] != z_m.shape[0]:
            g0 = g0.unsqueeze(-1)
            z_b = z_m.unsqueeze(0)
        elif g0.ndim < z_m.ndim:
            g0 = g0.unsqueeze(-1)
            z_b = z_m
        else:
            z_b = z_m
        return g0 * (R_EARTH / (R_EARTH + z_b)) ** 2
    lat_rad = np.deg2rad(np.asarray(lat_deg, dtype=np.float64))
    sin2 = np.sin(lat_rad) ** 2
    g0 = G_EQ * (1.0 + K_SOM * sin2) / np.sqrt(1.0 - E2_WGS * sin2)
    z = np.asarray(z_m, dtype=np.float64)
    if np.ndim(g0) < np.ndim(z):
        g0 = np.expand_dims(g0, -1)
    return g0 * (R_EARTH / (R_EARTH + z)) ** 2


def cubic_bspline_basis(z_eval: torch.Tensor, knots: torch.Tensor) -> torch.Tensor:
    """Cox-de Boor clamped cubic (degree=3) B-spline basis matrix B (N_eval, N_ctrl)."""
    k = 3
    n_knots = knots.numel()
    n_ctrl = n_knots - k - 1
    z = z_eval.clamp(knots[k], knots[-k - 1])
    # Degree 0
    B = torch.zeros((z.numel(), n_knots - 1), dtype=z.dtype, device=z.device)
    for i in range(n_knots - 1):
        if i == n_knots - k - 2:
            B[:, i] = ((z >= knots[i]) & (z <= knots[i + 1])).to(z.dtype)
        else:
            B[:, i] = ((z >= knots[i]) & (z < knots[i + 1])).to(z.dtype)
    for deg in range(1, k + 1):
        B_next = torch.zeros((z.numel(), n_knots - 1 - deg), dtype=z.dtype, device=z.device)
        for i in range(n_knots - 1 - deg):
            d1 = knots[i + deg] - knots[i]
            d2 = knots[i + deg + 1] - knots[i + 1]
            t1 = ((z - knots[i]) / d1) * B[:, i] if d1 > 0 else 0.0
            t2 = ((knots[i + deg + 1] - z) / d2) * B[:, i + 1] if d2 > 0 else 0.0
            B_next[:, i] = t1 + t2
        B = B_next
    return B[:, :n_ctrl]


def build_clamped_knots(z_min: float = 34000.0, z_max: float = 90000.0, n_interior: int = 8) -> torch.Tensor:
    interior = torch.linspace(z_min, z_max, n_interior + 2)
    return torch.cat([
        torch.full((3,), z_min),
        interior,
        torch.full((3,), z_max),
    ])


def hydrostatic_lnp_from_tv_geopotential(
    tv: torch.Tensor, z_m: torch.Tensor, lnp0: torch.Tensor, lat_deg: torch.Tensor
) -> tuple[torch.Tensor, torch.Tensor]:
    """Trapezoidal hydrostatic integration of d(ln p)/dz = -g(lat, z)/(R_d * Tv) -> (lnp, rho)."""
    g = somigliana_gravity(lat_deg, z_m)
    inv_H = g / (R_D * tv.clamp(min=100.0))
    dz = torch.diff(z_m, dim=-1)
    if dz.ndim < inv_H.ndim:
        dz = dz.view(*([1] * (inv_H.ndim - 1)), -1)
    dlnp = -0.5 * (inv_H[..., :-1] + inv_H[..., 1:]) * dz
    lnp = torch.cat([lnp0.unsqueeze(-1), lnp0.unsqueeze(-1) + torch.cumsum(dlnp, dim=-1)], dim=-1)
    rho = torch.exp(lnp) / (R_D * tv.clamp(min=100.0))
    return lnp, rho


class MLTBSplineClosure(nn.Module):
    """C2-continuous clamped cubic B-spline residual closure over 34-90 km.

    Locks the first two control points (c_0, c_1) to match boundary value T(z0) and slope dT/dz(z0)
    so the 34 km handoff has zero value jump and zero first-derivative kink.
    """

    def __init__(self, cond_dim: int = 16, n_interior: int = 8, z_min: float = 34000.0, z_max: float = 90000.0):
        super().__init__()
        self.z_min = float(z_min)
        self.z_max = float(z_max)
        knots = build_clamped_knots(z_min, z_max, n_interior=n_interior)
        self.register_buffer("knots", knots)
        self.n_ctrl = knots.numel() - 4
        # Predict residual delta for free control points c_2 ... c_{n_ctrl-1}
        self.head = nn.Sequential(
            nn.Linear(cond_dim, 64),
            nn.SiLU(),
            nn.Linear(64, self.n_ctrl - 2),
        )
        nn.init.zeros_(self.head[-1].weight)
        nn.init.zeros_(self.head[-1].bias)

    def forward(
        self,
        cond: torch.Tensor,
        z_m: torch.Tensor,
        t_bg: torch.Tensor,
        t_bdy_delta: torch.Tensor,
        dt_dz_bdy_delta: torch.Tensor,
        lnp0: torch.Tensor,
        lat_deg: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        B = cubic_bspline_basis(z_m.to(cond.dtype), self.knots.to(cond.dtype))  # (N, K)
        # Clamped cubic B-spline boundary derivative: dS/dz(z_min) = 3 * (c1 - c0) / (t_4 - t_1)
        dt_span = (self.knots[4] - self.knots[1]).clamp(min=1.0).to(cond.dtype)
        c0 = t_bdy_delta.unsqueeze(-1)
        c1 = c0 + (dt_span / 3.0) * dt_dz_bdy_delta.unsqueeze(-1)
        c_free = self.head(cond)
        ctrl = torch.cat([c0, c1, c_free], dim=-1)  # (..., K)
        delta_t = torch.matmul(ctrl, B.T)
        t_out = (t_bg + delta_t).clamp(min=110.0, max=360.0)
        lnp, rho = hydrostatic_lnp_from_tv_geopotential(t_out, z_m.to(cond.dtype), lnp0, lat_deg)
        return {
            "T": t_out,
            "delta_T": delta_t,
            "lnp": lnp,
            "rho": rho,
            "ctrl": ctrl,
        }
