"""Falsification & physics invariant tests for Track 2 (34-90 km): B-Spline, MIF-LT, HME Tides, CDTW, GW-MIL."""
import math
import torch
import pytest

from tempest.output.mlt_bspline_closure import (
    somigliana_gravity,
    MLTBSplineClosure,
    hydrostatic_lnp_from_tv_geopotential,
)
from tempest.physics.mif_lt_operators import (
    gaussian_averaging_kernel,
    limb_temperature_operator,
    meteor_radar_wind_operator,
    mif_lt_crps_loss,
)
from tempest.output.upper_hme_tides import HMETidalSynthesis
from tempest.output.upper_cdtw import regularized_coriolis, cdtw_residual_loss
from tempest.output.upper_gw_mil import StochasticGWMILSampler


def test_mlt_bspline_c1_boundary_and_hydrostatic_consistency():
    z = torch.linspace(34000.0, 90000.0, 57)
    B, C = 3, 16
    mod = MLTBSplineClosure(cond_dim=C, n_interior=8)
    cond = torch.randn(B, C)
    t_bg = torch.full((B, z.numel()), 235.0)
    t_bdy = torch.tensor([2.5, -1.5, 0.0])
    dt_bdy = torch.tensor([1e-4, -1e-4, 0.0])
    lnp0 = torch.full((B,), math.log(650.0))
    lat = torch.tensor([0.0, 45.0, 75.0])

    out = mod(cond, z, t_bg, t_bdy, dt_bdy, lnp0, lat)
    # Exact boundary value lock at 34 km
    assert torch.allclose(out["delta_T"][:, 0], t_bdy, atol=1e-4)
    # Pressure strictly decreases with height and density > 0
    assert (torch.diff(out["lnp"], dim=-1) < 0).all()
    assert (out["rho"] > 0).all()
    # Gravity decreases with altitude and is larger at poles than equator
    g_eq = somigliana_gravity(0.0, 0.0)
    g_pole = somigliana_gravity(90.0, 0.0)
    g_80km = somigliana_gravity(45.0, 80000.0)
    assert g_pole > g_eq and g_80km < somigliana_gravity(45.0, 0.0)


def test_mif_lt_operators_and_crps_finite():
    z_m = torch.linspace(34000.0, 90000.0, 57)
    z_o = torch.linspace(36000.0, 86000.0, 26)
    K = gaussian_averaging_kernel(z_m, z_o, fwhm_m=2000.0)
    assert torch.allclose(K.sum(dim=-1), torch.ones_like(z_o), atol=1e-5)

    T_ens = (230.0 + 5.0 * torch.randn(2, 8, z_m.numel())).detach().requires_grad_(True)
    T_obs = 230.0 + 3.0 * torch.randn(2, z_o.numel())
    loss = mif_lt_crps_loss(T_ens, T_obs, z_m, z_o, fwhm_m=2000.0)
    assert torch.isfinite(loss)
    loss.backward()
    assert torch.isfinite(T_ens.grad).all()

    u_g, v_g = meteor_radar_wind_operator(
        torch.randn(2, z_m.numel()), torch.randn(2, z_m.numel()), z_m, torch.tensor([78000.0, 84000.0, 90000.0])
    )
    assert u_g.shape == (2, 3) and v_g.shape == (2, 3)


def test_hme_tides_zero_below_taper_and_grad_flows():
    z = torch.linspace(30000.0, 90000.0, 61)
    mod = HMETidalSynthesis(n_levels=z.numel(), cond_dim=8)
    # Give non-zero weights so we test taper
    with torch.no_grad():
        mod.coeff_net[-1].weight.fill_(0.05)
    tide = mod(torch.randn(2, 8), torch.tensor([6.0, 18.0]), torch.tensor([-96.0, 120.0]), z)
    assert tide.shape == (2, 3, z.numel())
    assert torch.allclose(tide[:, :, z <= 40000.0], torch.zeros_like(tide[:, :, z <= 40000.0]))
    assert tide[:, :, z >= 60000.0].abs().max() > 0


def test_cdtw_equator_safe_and_gw_mil_finite():
    lat = torch.tensor([-45.0, 0.0, 45.0])
    f = regularized_coriolis(lat)
    assert torch.isfinite(f).all() and (f.abs() > 0).all()

    z = torch.linspace(34000.0, 90000.0, 57)
    u = torch.randn(3, z.numel(), requires_grad=True)
    T = torch.full((3, z.numel()), 230.0)
    dT_dy = torch.full((3, z.numel()), 1e-6)
    loss = cdtw_residual_loss(u, T, dT_dy, z, lat)
    assert torch.isfinite(loss)
    loss.backward()
    assert torch.isfinite(u.grad).all()

    gw = StochasticGWMILSampler()
    out = gw(z, batch_size=2, n_members=6, mil_prob=0.5)
    assert out["delta_T"].shape == (2, 6, z.numel())
    assert torch.isfinite(out["delta_T"]).all()
