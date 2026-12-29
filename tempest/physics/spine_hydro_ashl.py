"""B4-01: log-pressure grid, hydrostatic layer means that are safe at equal temperatures, the clamped ASH-L chart and the 35-80.5 km wave score.

    logp_grid_256       Z = -ln(p / P0), 256 levels on [0, 11.5]: 1000 hPa .. 1.013 Pa
    log_mean_t_torch_dw log-mean temperature with two `where`: value and gradient stay finite at T1 = T2 (gradient [0.5, 0.5])
    spine_geopotential  Phi on the grid from virtual temperature (hypsometric equation, layer by layer)
    z_to_zagl_adapter   values on geopotential / g heights -> values at asked heights above ground
    ashl_fwd / ashl_inv s = asinh(m / delta), |s| <= s_cap; ashl_close moves the layers of an interval so that they sum to the anchor step
    at_sm_crps          smoothed energy score plus CRPS of the log gravity-wave variance, 35-80.5 km

The training file ends at 18 km, so at_sm_crps has no truth there; train.py refuses its weight unless the targets reach 80.5 km."""
import math

import torch

from tempest.physics.constants import G0, P0, R_D

Z_MAX, N_SPINE, S_CAP, DELTA = 11.5, 256, 7.5, 0.1
ANCHORS_M = (10., 200., 1e3, 3e3, 6e3, 9e3, 12e3, 15e3, 18e3, 24e3, 30e3, 40e3, 50e3, 64e3, 80e3)
AT_ZMIN, AT_ZMAX, GW_BAND_M = 35000.0, 80500.0, (1500.0, 8000.0)


def logp_grid_256(n=N_SPINE, z_max=Z_MAX, device=None, dtype=torch.float64):
    """-> (Z, p in Pa)."""
    Z = torch.linspace(0.0, z_max, n, device=device, dtype=dtype)
    return Z, P0 * torch.exp(-Z)


def log_mean_t_torch_dw(t1, t2, tie=1e-4):
    """(t2 - t1) / ln(t2 / t1), and its series (t1 + t2) / 2 - d^2 / (6 (t1 + t2)) for |d| <= tie. The inner `where` keeps 0 / 0 out of the backward pass."""
    d = t2 - t1
    far = d.abs() > tie
    t2s = torch.where(far, t2, t1 * 2.0)
    exact = (t2s - t1) / torch.log(t2s / t1)
    return torch.where(far, exact, 0.5 * (t1 + t2) - d * d / (6.0 * (t1 + t2)))


def spine_geopotential(tv, Z, phi0=0.0):
    """tv (..., L) K on Z (L,): Phi (..., L) in m2 s-2, Phi[0] = phi0. tv is floored at 100 K."""
    tv = tv.clamp_min(100.0)
    step = R_D * log_mean_t_torch_dw(tv[..., :-1], tv[..., 1:]) * torch.diff(Z)
    return torch.cat([torch.zeros_like(tv[..., :1]), step.cumsum(-1)], -1) + phi0


def ln_pressure_from_tv(tv, z, lnp0, g=G0):
    """tv (..., N) at heights z (N,): ln p with ln p[0] = lnp0, by the same layer mean (g constant or per layer)."""
    step = -g * torch.diff(z) / (R_D * log_mean_t_torch_dw(tv[..., :-1], tv[..., 1:]))
    return lnp0 + torch.cat([torch.zeros_like(tv[..., :1]), step.cumsum(-1)], -1)


def interp_rows(xq, x, y):
    """Linear interpolation of y (..., N) from increasing x (..., N) to xq (Q,) or (..., Q); held constant outside."""
    x, y = torch.broadcast_tensors(x, y)
    xq = xq.expand(*x.shape[:-1], xq.shape[-1]).contiguous()
    i = torch.searchsorted(x.contiguous(), xq).clamp(1, x.shape[-1] - 1)
    x0, x1, y0, y1 = x.gather(-1, i - 1), x.gather(-1, i), y.gather(-1, i - 1), y.gather(-1, i)
    return y0 + (y1 - y0) * ((xq - x0) / (x1 - x0)).clamp(0, 1)


def z_to_zagl_adapter(values, phi, z_agl, elev_m=0.0):
    """values, phi (..., L) on the spine -> values at z_agl (m above a surface at elev_m, geopotential metres)."""
    return interp_rows(torch.as_tensor(z_agl, dtype=phi.dtype, device=phi.device) + elev_m, phi / G0, values)


def ashl_fwd(m, delta=DELTA, s_cap=S_CAP):
    return torch.asinh(m / delta).clamp(-s_cap, s_cap)


def ashl_inv(s, delta=DELTA, s_cap=S_CAP):
    return delta * torch.sinh(s.clamp(-s_cap, s_cap))


def ashl_fwd_inv_7p5(x, delta=DELTA, s_cap=S_CAP):
    """Round trip through the chart: x where |x| <= delta sinh(s_cap) = 90.4021 K, that bound beyond it; never inf or nan for finite x."""
    return ashl_inv(ashl_fwd(x, delta, s_cap), delta, s_cap)


def ashl_close(s, C, ix, delta=DELTA):
    """lam_j = asinh(C_j / sqrt(B_j^2 - A_j^2)) - atanh(A_j / B_j), A = sum delta sinh(s), B = sum delta cosh(s) over the layers of interval j:
    then sum delta sinh(s + lam_j) = C_j. s (..., K) layers, C (..., J), ix the J + 1 interval edges. Written with logsumexp (B^2 - A^2 loses all digits
    at large |s|)."""
    parts = []
    for j, (a, b) in enumerate(zip(ix[:-1], ix[1:])):
        lp, ln = torch.logsumexp(s[..., a:b], -1), torch.logsumexp(-s[..., a:b], -1)
        lam = torch.asinh(C[..., j] / delta * torch.exp(-0.5 * (lp + ln))) - 0.5 * (lp - ln)
        parts.append(lam.unsqueeze(-1).expand(*lam.shape, b - a))
    return s + torch.cat(parts, -1)


def dequantise(T, half=0.05):
    """The archive's temperatures lie on a 0.1 K lattice: add U(-half, +half) K."""
    return T + (torch.rand_like(T) * 2 - 1) * half


def fair_crps(x, y):
    """x (B, M, ...), y (B, ...): fair CRPS, mean over everything."""
    M = x.shape[1]
    srt = x.sort(1).values
    w = (2 * torch.arange(1, M + 1, device=x.device, dtype=x.dtype) - M - 1).view(1, M, *([1] * (x.dim() - 2)))
    return ((x - y.unsqueeze(1)).abs().mean(1) - (w * srt).sum(1) / (M * (M - 1))).mean()


def gw_log_energy(x, dz, band=GW_BAND_M):
    """x (..., N) on a uniform grid of spacing dz (m): log mean square of the part with vertical wavelength inside `band` (FFT, linear trend removed)."""
    n = x.shape[-1]
    t = torch.linspace(-1, 1, n, device=x.device, dtype=x.dtype)
    x = x - x.mean(-1, keepdim=True)
    x = x - t * (x * t).sum(-1, keepdim=True) / (t * t).sum()
    k = torch.fft.rfftfreq(n, dz, device=x.device)
    on = (k >= 1 / band[1]) & (k <= 1 / band[0])
    if not on.any():
        raise ValueError(f"no wavelength of {band} m on a {n} x {dz} m grid")
    f = torch.fft.rfft(x, dim=-1)[..., on]
    return torch.log((f.real ** 2 + f.imag ** 2).sum(-1) * 2 / n ** 2 + 1e-6)


def at_sm_crps(x, y, z, lam_m=1.0, smooth_m=8000.0, zmin=AT_ZMIN, zmax=AT_ZMAX):
    """x (B, M, N), y (B, N) temperatures on uniform heights z (N,) covering [zmin, zmax] (default 35-80.5 km; Track 2 supports up to 90 km).
    Fair energy score of the profiles smoothed over smooth_m + lam_m x CRPS of log wave energy."""
    z = torch.as_tensor(z, dtype=x.dtype, device=x.device)
    dz = float(z[1] - z[0])
    if float(z[0]) > zmin + 1 or float(z[-1]) < zmax - 1 or not torch.allclose(torch.diff(z), z[1] - z[0], rtol=1e-3):
        raise ValueError(f"at_sm_crps needs uniform heights over {zmin/1000:.1f}-{zmax/1000:.1f} km")
    on = (z >= zmin - 1) & (z <= zmax + 1)
    x, y, M = x[..., on], y[..., on], x.shape[1]
    d2 = (z[on][:, None] - z[on][None]) ** 2
    B = torch.exp(-0.5 * d2 / (smooth_m / 2.355) ** 2)
    B = B / B.sum(-1, keepdim=True)
    sx, sy = x @ B.T, y @ B.T
    nrm = lambda a: torch.sqrt((a * a).sum(-1) + 1e-12)
    pair = nrm(sx[:, :, None] - sx[:, None]) * (1 - torch.eye(M, device=x.device, dtype=x.dtype))
    es = (nrm(sx - sy[:, None]).mean(1) - pair.sum((1, 2)) / (2 * M * (M - 1))).mean() / math.sqrt(sx.shape[-1])
    return es + lam_m * fair_crps(gw_log_energy(x, dz), gw_log_energy(y, dz))


def msis_blend_tv_hydro(tv_col, tv_msis, w, z, lnp0, g=G0):
    """Blend virtual temperature only, then integrate: numpy (n, N) columns on heights z (N,). -> (Tv, ln p, rho); rho = p / (R_d Tv) exactly."""
    import numpy as np
    tv = (1 - np.asarray(w)) * np.asarray(tv_col, float) + np.asarray(w) * np.asarray(tv_msis, float)
    T, Z, L = (torch.as_tensor(np.asarray(a, float)) for a in (tv, z, lnp0))
    lnp = ln_pressure_from_tv(T, Z, L.reshape(-1, 1), torch.as_tensor(np.asarray(g, float))).numpy()
    return tv, lnp, np.exp(lnp) / (R_D * tv)
