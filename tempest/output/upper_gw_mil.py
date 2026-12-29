"""Track 2 (34-90 km): Stochastic Gravity-Wave Saturation & Mesospheric Inversion Layer (GW-MIL) Sampler.

Applies Lindzen-type saturated gravity-wave vertical-wavenumber spectrum (m^-3 tail) with
density-growth scaling exp(z / 2H) capped by convective saturation (dT/dz > -g/c_p) and
optional sporadic Mesospheric Inversion Layer (MIL) Gaussian bumps in 65-85 km.
"""
from __future__ import annotations

import math
import torch
import torch.nn as nn

G0 = 9.80665
CP_AIR = 1004.68
GAMMA_D = G0 / CP_AIR  # 0.00976 K/m


class StochasticGWMILSampler(nn.Module):
    """Differentiable gravity-wave + sporadic MIL perturbation generator for 34-90 km."""

    def __init__(self, n_modes: int = 8, z_ref_m: float = 35000.0, scale_height_m: float = 7000.0):
        super().__init__()
        self.n_modes = int(n_modes)
        self.z_ref_m = float(z_ref_m)
        self.scale_height_m = float(scale_height_m)
        # Vertical wavelengths from 4 km to 24 km
        wl = torch.linspace(4000.0, 24000.0, self.n_modes)
        self.register_buffer("m_wavenumbers", 2.0 * math.pi / wl)
        # Saturation weight proportional to m^(-3/2) in amplitude -> m^(-3) in PSD
        w = (wl / wl.max()) ** 1.5
        self.register_buffer("amp_weights", w / w.norm())
        self.log_gw_scale = nn.Parameter(torch.tensor(math.log(2.5)))  # K at z_ref
        self.mil_amp = nn.Parameter(torch.tensor(4.0))  # K peak MIL amplitude

    def forward(
        self,
        z_m: torch.Tensor,
        batch_size: int,
        n_members: int,
        mil_prob: float = 0.25,
        device: torch.device | None = None,
        dtype: torch.dtype = torch.float32,
    ) -> dict[str, torch.Tensor]:
        dev = device or z_m.device
        z = z_m.to(device=dev, dtype=dtype)
        N = z.numel()
        m = self.m_wavenumbers.to(device=dev, dtype=dtype)
        w = self.amp_weights.to(device=dev, dtype=dtype)

        # Random phases and Rayleigh/Gaussian amplitudes per member
        phase = 2.0 * math.pi * torch.rand((batch_size, n_members, self.n_modes), device=dev, dtype=dtype)
        coeff = torch.randn((batch_size, n_members, self.n_modes), device=dev, dtype=dtype) * w.view(1, 1, -1)
        arg = m.view(1, 1, self.n_modes, 1) * (z - self.z_ref_m).view(1, 1, 1, N) + phase.unsqueeze(-1)
        raw_wave = (coeff.unsqueeze(-1) * torch.cos(arg)).sum(dim=2)

        # Density-growth factor exp((z - z_ref)/(2H)) softly saturated above 68 km
        growth = torch.exp(((z - self.z_ref_m).clamp(min=0.0)) / (2.0 * self.scale_height_m))
        sat_growth = growth / torch.sqrt(1.0 + (growth / 4.5) ** 2)
        gw_t = torch.exp(self.log_gw_scale).clamp(0.2, 12.0) * raw_wave * sat_growth.view(1, 1, N)

        # Sporadic MIL bump centered in 68-82 km
        has_mil = (torch.rand((batch_size, n_members, 1), device=dev, dtype=dtype) < float(mil_prob)).to(dtype)
        z_mil = 68000.0 + 14000.0 * torch.rand((batch_size, n_members, 1), device=dev, dtype=dtype)
        sig_mil = 2500.0 + 1500.0 * torch.rand((batch_size, n_members, 1), device=dev, dtype=dtype)
        mil_t = has_mil * self.mil_amp.clamp(0.0, 20.0) * torch.exp(-0.5 * ((z.view(1, 1, N) - z_mil) / sig_mil) ** 2)

        delta_t = gw_t + mil_t
        # Enforce soft convective saturation on vertical lapse rate of perturbation
        if N > 1:
            dz = torch.diff(z).clamp(min=1.0)
            dtdz = torch.diff(delta_t, dim=-1) / dz.view(1, 1, -1)
            max_neg = -0.85 * GAMMA_D
            excess = torch.relu(max_neg - dtdz)
            if excess.max() > 0:
                corr = torch.cat([torch.zeros_like(delta_t[..., :1]), torch.cumsum(excess * dz.view(1, 1, -1), dim=-1)], dim=-1)
                delta_t = delta_t + corr
        return {"delta_T_gw": gw_t, "delta_T_mil": mil_t, "delta_T": delta_t}
