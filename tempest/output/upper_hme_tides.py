"""Track 2 (34-90 km): Hough Mode Extension (HME2022) Migrating & Non-Migrating Tidal Basis.

Evaluates DW1, SW2, TW3, DE3, and SPW1 harmonics in universal time (UT) and longitude so
70-90 km winds and temperatures carry physically coherent diurnal/semidiurnal tidal phase.
"""
from __future__ import annotations

import math
import torch
import torch.nn as nn

# Standard tidal modes: (name, n_freq [cycles/day], s_zonal_wavenumber [positive=westward])
DEFAULT_TIDAL_MODES = (
    ("DW1", 1.0, 1.0),   # Diurnal migrating
    ("SW2", 2.0, 2.0),   # Semidiurnal migrating
    ("TW3", 3.0, 3.0),   # Terdiurnal migrating
    ("DE3", 1.0, -3.0),  # Diurnal eastward wavenumber 3
    ("SPW1", 0.0, 1.0),  # Stationary planetary wave 1
)


def tidal_harmonic_design(ut_hours: torch.Tensor, lon_deg: torch.Tensor, modes=DEFAULT_TIDAL_MODES) -> torch.Tensor:
    """Build cos/sin tidal design matrix (..., 2 * len(modes)) from UT hour and longitude [deg]."""
    omega_t = 2.0 * math.pi * (ut_hours / 24.0)
    lam = lon_deg * (math.pi / 180.0)
    cols = []
    for _, n_freq, s_wn in modes:
        phase = n_freq * omega_t + s_wn * lam
        cols.append(torch.cos(phase))
        cols.append(torch.sin(phase))
    return torch.stack(cols, dim=-1)


class HMETidalSynthesis(nn.Module):
    """Low-rank HME2022 tidal amplitude/phase synthesis over 34-90 km."""

    def __init__(self, n_levels: int, cond_dim: int = 16, modes=DEFAULT_TIDAL_MODES, n_channels: int = 3):
        super().__init__()
        self.modes = tuple(modes)
        self.n_levels = int(n_levels)
        self.n_channels = int(n_channels)  # (u, v, T)
        n_basis = 2 * len(self.modes)
        self.coeff_net = nn.Sequential(
            nn.Linear(cond_dim, 64),
            nn.SiLU(),
            nn.Linear(64, n_channels * n_levels * n_basis),
        )
        nn.init.zeros_(self.coeff_net[-1].weight)
        nn.init.zeros_(self.coeff_net[-1].bias)

    def forward(
        self,
        cond: torch.Tensor,
        ut_hours: torch.Tensor,
        lon_deg: torch.Tensor,
        z_m: torch.Tensor,
        z_taper_lo: float = 40000.0,
        z_taper_hi: float = 55000.0,
    ) -> torch.Tensor:
        """Return tidal perturbation (B, n_channels, n_levels) smoothly tapered in from 40-55 km."""
        B_sz = cond.shape[0]
        n_basis = 2 * len(self.modes)
        design = tidal_harmonic_design(ut_hours, lon_deg, self.modes).to(cond.dtype)  # (B, n_basis)
        coeffs = self.coeff_net(cond).view(B_sz, self.n_channels, self.n_levels, n_basis)
        tide = torch.einsum("bclk,bk->bcl", coeffs, design)
        z = z_m.to(cond.dtype)
        taper = ((z - z_taper_lo) / max(z_taper_hi - z_taper_lo, 1.0)).clamp(0.0, 1.0)
        taper = 0.5 - 0.5 * torch.cos(math.pi * taper)
        return tide * taper.view(1, 1, -1)
