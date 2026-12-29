"""Track 2 (34-90 km): Measurement-In-The-Loop (MIF-LT) Forward Observation Operators.

Provides differentiable limb-sounding averaging-kernel convolution (SABER/OSIRIS/MLS),
meteor-radar Gaussian height-gate weighting, and hydrostatic ln(rho) log-density error.
"""
from __future__ import annotations

import math
import torch


def gaussian_averaging_kernel(z_model: torch.Tensor, z_obs: torch.Tensor, fwhm_m: float = 2000.0) -> torch.Tensor:
    """Row-normalized Gaussian vertical averaging kernel K (N_obs, N_model) for limb/meteor sensors."""
    sigma = float(fwhm_m) / 2.354820045
    d2 = (z_obs[:, None] - z_model[None, :]) ** 2
    K = torch.exp(-0.5 * d2 / (sigma ** 2))
    return K / K.sum(dim=-1, keepdim=True).clamp(min=1e-12)


def limb_temperature_operator(
    T_profile: torch.Tensor,
    z_model: torch.Tensor,
    z_obs: torch.Tensor,
    fwhm_m: float = 2000.0,
) -> torch.Tensor:
    """Convolve model temperature profile (..., N_model) onto limb observation grid (..., N_obs)."""
    K = gaussian_averaging_kernel(z_model.to(T_profile.dtype), z_obs.to(T_profile.dtype), fwhm_m=fwhm_m)
    return torch.matmul(T_profile, K.T)


def meteor_radar_wind_operator(
    u_profile: torch.Tensor,
    v_profile: torch.Tensor,
    z_model: torch.Tensor,
    z_gates: torch.Tensor,
    gate_fwhm_m: float = 3000.0,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Convolve model (u, v) wind profiles onto specular meteor-radar height gates (78-98 km)."""
    K = gaussian_averaging_kernel(z_model.to(u_profile.dtype), z_gates.to(u_profile.dtype), fwhm_m=gate_fwhm_m)
    return torch.matmul(u_profile, K.T), torch.matmul(v_profile, K.T)


def mif_lt_crps_loss(
    T_ens: torch.Tensor,
    T_obs: torch.Tensor,
    z_model: torch.Tensor,
    z_obs: torch.Tensor,
    fwhm_m: float = 2000.0,
    obs_sigma: float = 0.0,
) -> torch.Tensor:
    """Fair ensemble CRPS in instrument-convolved space with optional observation-error inflation."""
    pred = limb_temperature_operator(T_ens, z_model, z_obs, fwhm_m=fwhm_m)  # (B, M, N_obs)
    if obs_sigma > 0.0:
        pred = pred + torch.randn_like(pred) * float(obs_sigma)
    M = pred.shape[1]
    term1 = (pred - T_obs.unsqueeze(1)).abs().mean(dim=1)
    pair = (pred.unsqueeze(2) - pred.unsqueeze(1)).abs()
    eye = torch.eye(M, device=pred.device, dtype=pred.dtype).view(1, M, M, 1)
    term2 = (pair * (1.0 - eye)).sum(dim=(1, 2)) / (2.0 * M * max(M - 1, 1))
    return (term1 - term2).mean()
