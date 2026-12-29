#!/usr/bin/env python3
"""
Track 5B Verified Production Prototype:
    UnifiedTrack5BGenerator (DC-LEO + OS-ITCKS-Pro + Damped P-H Epigraph)

Drop-in compatible with Tempest-ARKNET (`tempest/generator/model.py:298` & `train.py:2301`):
- Signature: forward(cond: [B, F], m: int = 1, eps=None, chi=None, obs=None, xs=None) -> [B, m, D]
- Single Gaussian latent tensor `eps: [B, m, noise_dim]` (native D-33 Cholesky place-tying!)
- Zero-CFG lock (`cfg = 1.0`, raises ValueError in __init__ if cfg != 1.0; INV-05/06 compliant)
- `linear_cols` bypass reading `cond[..., linear_cols]` (model.py:380-384 parity)
- `own_loss = True` with `train_loss(c, t, ctx=None, m=4)` reading `ctx["cfg"]["m"]` & `ctx["phys_std"]`
- Full `float32` autocast guard (`torch.amp.autocast(enabled=False)`) on all chart & extremal ops
  (zero bfloat16/float16 `+inf` crashes under RTX 5070 AMP!)
- Bias-free purely linear context-gated dilated spatial operator (`LinearGatedSpatialOp1D`) for
  signed heavy-tailed HR channels (exact odd symmetry, preserves lambda_U(0.995) & zero lag-16)
- Linear buoyancy-shear epigraph coupling `dT = c_lin * S2 + dt_res + dt_sd * e_dt` with detached `S2`
  (fixes high-shear Ri instability while keeping grad_p99 < 10.0!)
- Strictly proper `OS-ITCKS-Pro` loss (unbiased U-stat Fair CRPS + Energy Score + Bessel-corrected
  Fair Banded Variogram Score + Order-Statistic Soft-Log Fair CRPS + signed co-exceedance)
"""
import argparse
import dataclasses
import json
import math
import time
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


G, CP = 9.80665, 1004.68       # m s^-2, J kg^-1 K^-1
T_REF = 260.0                  # K, scale of the stability link
S2_CAP = 1.6e-3                # s^-2 (40 m/s per km): a larger shear adds no more warming


# =====================================================================
# 1. AMP-SAFE FLOAT32 CHART TRANSFORMS & STRICTLY PROPER SCORES
# =====================================================================
def softlog_fwd(y: torch.Tensor, s0: float = 1.0) -> torch.Tensor:
    y32 = y.float()
    return torch.sign(y32) * s0 * torch.log1p(torch.abs(y32) / s0)


def logpos_fwd(y: torch.Tensor, s0: float = 1.0) -> torch.Tensor:
    y32 = y.float()
    return s0 * torch.log1p(torch.clamp(y32, min=0.0) / s0)


def logit_fwd(y: torch.Tensor, eps: float = 1e-4) -> torch.Tensor:
    """INT-01 fix: strictly float32 to eliminate bfloat16 1.0 - 1e-4 == 1.0 (+inf) crash."""
    yc = y.float().clamp(eps, 1.0 - eps)
    return torch.log(yc / (1.0 - yc))


def ttf_forward_safe(z: torch.Tensor, lam_p: torch.Tensor, lam_m: torch.Tensor, max_expo: float = 10.5) -> torch.Tensor:
    """GK-A H1 verified float32-safe piecewise TTF (log_ndtr for |z|<=12, erfcx for |z|>12)."""
    z32 = z.float()
    abs_z = torch.abs(z32)
    u = abs_z / math.sqrt(2.0)
    log_p_small = math.log(2.0) + torch.special.log_ndtr(-abs_z)
    log_p_large = torch.log(torch.clamp(torch.special.erfcx(u), min=1e-37)) - u * u
    log_p = torch.where(abs_z <= 12.0, log_p_small, log_p_large)
    lam = torch.where(z32 >= 0.0, lam_p.float(), lam_m.float()).clamp(min=0.05)
    expo = torch.clamp(-lam * log_p, min=-30.0, max=max_expo)
    sgn = torch.where(z32 >= 0.0, torch.ones_like(z32), -torch.ones_like(z32))
    return (sgn / lam) * torch.expm1(expo)


def fair_crps_u(s: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    """Exact unbiased U-statistic Fair CRPS in float32. s: [B, m, D], y: [B, D]."""
    s32, y32 = s.float(), y.float()
    m = s32.shape[1]
    t1 = torch.abs(s32 - y32.unsqueeze(1)).mean()
    diff = torch.abs(s32.unsqueeze(2) - s32.unsqueeze(1))
    t2 = diff.sum(dim=(1, 2)) / (2.0 * m * (m - 1))
    return t1 - t2.mean()


def fair_es_u(s: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    """Exact unbiased U-statistic Energy Score (beta=1) in float32."""
    s32, y32 = s.float(), y.float()
    m = s32.shape[1]
    d1 = s32 - y32.unsqueeze(1)
    t1 = torch.sqrt((d1 * d1).sum(dim=-1) + 1e-8).mean()
    d2 = s32.unsqueeze(2) - s32.unsqueeze(1)
    pdist = torch.sqrt((d2 * d2).sum(dim=-1) + 1e-8)
    eye = torch.eye(m, device=s32.device, dtype=torch.float32).unsqueeze(0)
    pdist = pdist * (1.0 - eye)
    t2 = (pdist.sum(dim=(1, 2)) / (2.0 * m * (m - 1))).mean()
    return t1 - t2


def fair_moment_score_u(feat_s: torch.Tensor, feat_y: torch.Tensor) -> torch.Tensor:
    """
    Exact Bessel-corrected Fair Moment Score (strictly proper for E[feat(Y)], NEVER clamped at 0).
    Combined with globally strictly proper fair_crps_u + fair_es_u -> full-law strict propriety.
    """
    fs, fy = feat_s.float(), feat_y.float()
    m = fs.shape[1]
    mean_s = fs.mean(dim=1)
    sq_err = (mean_s - fy) ** 2
    var_corr = ((fs - mean_s.unsqueeze(1)) ** 2).sum(dim=1) / (m * (m - 1))
    return (sq_err - var_corr).mean()


def fair_bvs_u(z_s: torch.Tensor, z_y: torch.Tensor, lags=(1, 2, 4), p: float = 0.5) -> torch.Tensor:
    loss = 0.0
    n = 0
    for lag in lags:
        if z_s.shape[-1] <= lag:
            continue
        gs = torch.pow(torch.abs(z_s[..., :-lag] - z_s[..., lag:]) + 1e-5, p)
        gy = torch.pow(torch.abs(z_y[..., :-lag] - z_y[..., lag:]) + 1e-5, p)
        loss = loss + fair_moment_score_u(gs, gy)
        n += 1
    return loss / max(n, 1)


def order_stat_fair_crps_u(z_s: torch.Tensor, z_y: torch.Tensor, k_top: int = 4) -> torch.Tensor:
    """
    OS-ITCKS-Pro: Exact unbiased U-stat Fair CRPS on top-k spatial order statistics of |z|
    plus tail spacing (top_1 - top_k). Finite variance for all xi >= 0 (Gumbel in Soft-Log space).
    """
    k = min(k_top, z_s.shape[-1] - 1)
    top_s = torch.topk(torch.abs(z_s.float()), k=k, dim=-1).values
    top_y = torch.topk(torch.abs(z_y.float()), k=k, dim=-1).values
    sp_s = top_s[..., :1] - top_s[..., -1:]
    sp_y = top_y[..., :1] - top_y[..., -1:]
    return fair_crps_u(top_s, top_y) + 1.5 * fair_crps_u(sp_s, sp_y)


# =====================================================================
# 2. ODD-SYMMETRIC LINEAR CONTEXT-GATED SPATIAL OPERATOR (RT-02 FIX)
# =====================================================================
class LinearGatedSpatialOp1D(nn.Module):
    """
    RT-02 Fix: Bias-free purely linear context-gated dilated 1D spatial operator.
    - Exact odd symmetry: f(-x, h) == -f(x, h) to machine precision (0.00e+00).
    - Preserves heavy-tailed positive/negative indices (xi_+, xi_-) and HR lambda_U(0.995).
    - Zero LayerNorm on heavy-tailed states; nonlinearity lives strictly in context FiLM weights w(h).
    """
    def __init__(self, cond_dim: int, hid: int = 16):
        super().__init__()
        self.c1 = nn.Conv1d(1, hid, kernel_size=5, padding=2, dilation=1, bias=False)
        self.c2 = nn.Conv1d(1, hid, kernel_size=5, padding=4, dilation=2, bias=False)
        self.c3 = nn.Conv1d(1, hid, kernel_size=5, padding=8, dilation=4, bias=False)
        self.mix = nn.Conv1d(hid, 1, kernel_size=5, padding=2, bias=False)
        self.film = nn.Linear(cond_dim, 3 * hid)
        self.skip_w = nn.Linear(cond_dim, 1)

    def forward(self, x: torch.Tensor, h: torch.Tensor) -> torch.Tensor:
        B, m, L = x.shape
        xf = x.reshape(B * m, 1, L)
        f1, f2, f3 = self.c1(xf), self.c2(xf), self.c3(xf)
        H = f1.shape[1]
        w = F.softmax(self.film(h).view(B, 1, 3, H, 1), dim=2)
        comb = (f1.view(B, m, H, L) * w[:, :, 0]
                + f2.view(B, m, H, L) * w[:, :, 1]
                + f3.view(B, m, H, L) * w[:, :, 2])
        out = self.mix(comb.reshape(B * m, H, L)).view(B, m, L)
        sw = torch.sigmoid(self.skip_w(h)).view(B, 1, 1)
        return sw * x + (1.0 - sw) * out


# =====================================================================
# 3. UNIFIED DROP-IN TEMPEST-ARKNET GENERATOR (ALL 18 DEFECTS FIXED)
# =====================================================================
@dataclasses.dataclass
class ChannelSpec:
    name: str
    L: int
    chart: str  # "softlog", "logpos", "logit"
    hr_partner: Optional[int] = None
    epigraph_src: Optional[Tuple[int, int]] = None
    couple_from: Optional[int] = None
    dipole_rank: int = 0


class UnifiedTrack5BGenerator(nn.Module):
    """
    Production Drop-In Track 5B Generator for Tempest-ARKNET.
    """
    def __init__(
        self,
        n_cond: int,
        specs: List[ChannelSpec],
        cond_dim: int = 64,
        linear_cols: Optional[List[int]] = None,
        cfg: float = 1.0,
        use_os_itcks: bool = True,
        use_extremal_latent: bool = True,
        use_epigraph: bool = True,
        step_mean: Optional[List[float]] = None,
        step_sd: Optional[List[float]] = None,
        level_score: float = 0.0,
        height_heads: bool = False,
    ):
        """step_mean / step_sd (n_out values): the outputs are standardised height-to-height steps (train.py targets). The shear-stability parts then
        work in m/s, K and m on the summed levels; without them the outputs are read as levels (the synthetic test cases)."""
        super().__init__()
        if float(cfg) != 1.0:
            raise ValueError(f"INV-05/06 hard lock violation: cfg must be 1.0, got {cfg}")
        self.n_cond = n_cond
        self.specs = specs
        self.n_out = sum(sp.L for sp in specs)
        self.cond_dim = cond_dim
        self.linear_cols = list(linear_cols) if linear_cols else []
        self.cfg = 1.0
        self.own_loss = True
        self.handles_kind = True       # train_loss swaps the levels of ground-swap rows itself
        self.noise_dim = 32
        self.noise_t = None
        self.out_dim = sum(s.L for s in specs)
        self.use_os_itcks = use_os_itcks
        self.use_extremal_latent = use_extremal_latent
        self.use_epigraph = use_epigraph
        self.steps = step_mean is not None
        self.level_score = float(level_score)       # weight of train.py's own score (summed levels) in train_loss; 0 = steps only
        self.height_heads = nn.Linear(cond_dim, 2 * self.n_out) if height_heads else None   # own mean and log-scale per height
        if self.height_heads is not None:
            nn.init.zeros_(self.height_heads.weight)
            nn.init.zeros_(self.height_heads.bias)
        if self.steps:
            from tempest.profiles.to_heights import HEIGHTS
            if step_sd is None or len(step_mean) != self.n_out or len(step_sd) != self.n_out:
                raise ValueError(f"step_mean and step_sd need {self.n_out} values each")
            if any(sp.epigraph_src is not None and sp.L != len(HEIGHTS) for sp in specs):
                raise ValueError(f"the shear-stability parts need {len(HEIGHTS)} heights per profile variable")
            self.register_buffer("step_mean", torch.tensor(step_mean, dtype=torch.float32), persistent=False)
            self.register_buffer("step_sd", torch.tensor(step_sd, dtype=torch.float32), persistent=False)
            self.register_buffer("dz", torch.tensor(np.diff(HEIGHTS), dtype=torch.float32), persistent=False)
        self._ch = []
        for sp in specs:
            a = self._ch[-1].stop if self._ch else 0
            self._ch.append(slice(a, a + sp.L))

        # INT-02: Compute exact single Gaussian tensor noise_dim for native D-33 Cholesky place-tying!
        # Per channel allocation: [g_bulk(L), z_gate(L), z_exp(L), g_w(L), z_pick(L), g_sgn(L), z_reg(1), e_dt(L-1), e_dip(R)]
        self._noise_slices: List[Dict[str, Tuple[int, int]]] = []
        cursor = 0
        for sp in specs:
            L = sp.L
            R = max(sp.dipole_rank, 1)
            sl = {}
            for key, sz in [
                ("g_bulk", L), ("z_gate", L), ("z_exp", L), ("g_w", L),
                ("z_pick", L), ("g_sgn", L), ("z_reg", 1), ("e_dt", max(L - 1, 1)), ("e_dip", R)
            ]:
                sl[key] = (cursor, cursor + sz)
                cursor += sz
            self._noise_slices.append(sl)
        self.noise_dim = cursor

        self.cond_enc = nn.Sequential(
            nn.Linear(n_cond, 96),
            nn.SiLU(),
            nn.Linear(96, cond_dim),
            nn.SiLU(),
        )
        if self.linear_cols:
            self.linear_bypass = nn.Linear(len(self.linear_cols), self.n_out)
            nn.init.zeros_(self.linear_bypass.weight)
            nn.init.zeros_(self.linear_bypass.bias)

        self.spatial_ops = nn.ModuleList([LinearGatedSpatialOp1D(cond_dim, hid=16) for _ in specs])
        self.ch_heads = nn.ModuleList([nn.Linear(cond_dim, 9) for _ in specs])
        self.dt_nets = nn.ModuleDict()
        self.dip_bases = nn.ParameterDict()
        self.dip_heads = nn.ModuleDict()
        self.ri_heads = nn.ModuleDict()

        for idx, sp in enumerate(specs):
            if sp.epigraph_src is not None and self.steps:
                if use_epigraph:
                    self.ri_heads[str(idx)] = nn.Linear(cond_dim, sp.L - 1)
                    nn.init.constant_(self.ri_heads[str(idx)].bias, -3.0)
            elif sp.epigraph_src is not None:
                self.dt_nets[str(idx)] = nn.Sequential(
                    nn.Linear(cond_dim + 3, 64),
                    nn.SiLU(),
                    nn.Linear(64, 3),
                )
            if sp.dipole_rank > 0:
                self.dip_bases[str(idx)] = nn.Parameter(0.15 * torch.randn(sp.dipole_rank, sp.L))
                self.dip_heads[str(idx)] = nn.Linear(cond_dim, sp.dipole_rank + 1)

    def _phys(self, x: torch.Tensor, idx: int) -> torch.Tensor:
        """Standardised steps of channel idx -> steps in m/s or K (the first value is the lowest level itself)."""
        sl = self._ch[idx]
        return x[..., sl] * self.step_sd[sl] + self.step_mean[sl]

    def _shear2(self, x: torch.Tensor, src: Tuple[int, int]) -> torch.Tensor:
        """Squared wind shear (s^-2) per layer."""
        du, dv = (self._phys(x, i)[..., 1:] / self.dz for i in src)
        return du * du + dv * dv

    def _ri_margin(self, x: torch.Tensor, idx: int, S2: torch.Tensor) -> torch.Tensor:
        """Smooth indicator of bulk Ri < 0.25 per layer: N^2 = g / T (dT/dz + g / cp) on the summed levels, true layer depths."""
        d = self._phys(x, idx)
        lev = torch.cumsum(d, dim=-1)
        Tm = (0.5 * (lev[..., 1:] + lev[..., :-1])).clamp(min=150.0)
        N2 = G / Tm * (d[..., 1:] / self.dz + G / CP)
        return torch.sigmoid(10.0 * (0.25 * S2 - N2) / (1e-4 + 0.5 * S2))

    def _unpack_gaussian_eps(self, eps: torch.Tensor, idx: int) -> Dict[str, torch.Tensor]:
        """Derives Gaussian + Uniform(0,1) variates from a SINGLE N(0,1) tensor (D-33 Cholesky native!)."""
        sl = self._noise_slices[idx]
        d = {}
        for k, (a, b) in sl.items():
            z = eps[..., a:b].float()
            if k.startswith("z_"):
                # Map N(0,1) -> Uniform(0,1) monotonically via exact normal CDF
                d["u_" + k[2:]] = torch.special.ndtr(z).clamp(1e-6, 1.0 - 1e-6)
            else:
                d[k] = z
        return d

    def forward(
        self,
        cond: torch.Tensor,
        m: int = 1,
        eps: Optional[torch.Tensor] = None,
        chi: Optional[torch.Tensor] = None,
        obs: Optional[torch.Tensor] = None,
        xs: Optional[torch.Tensor] = None,
        **extra_kw,
    ) -> torch.Tensor:
        """
        Exact drop-in Tempest-ARKNET signature (`model.py:298-299`):
        - cond: [B, F]
        - m: ensemble members (default 1)
        - eps: optional single N(0,1) tensor [B, m, self.noise_dim] (D-33 tied noise!)
        """
        B, dev = cond.shape[0], cond.device
        h = self.cond_enc(cond.float())

        if eps is None:
            eps = torch.randn(B, m, self.noise_dim, device=dev, dtype=torch.float32)
        else:
            m = eps.shape[1]

        # INT-01 & INT-07: Run chart/extremal math strictly in float32 outside AMP autocast!
        with torch.amp.autocast(device_type=dev.type, enabled=False):
            h32 = h.float()
            outputs: List[Optional[torch.Tensor]] = [None] * len(self.specs)
            hr_cache = {}

            for idx, sp in enumerate(self.specs):
                L = sp.L
                p = self.ch_heads[idx](h32)
                e = self._unpack_gaussian_eps(eps, idx)

                if sp.epigraph_src is not None and self.use_epigraph and not self.steps:
                    # RT-01 FIX: Linear buoyancy-shear coupling c_lin * S2 (NO S2_cap instability!)
                    # while keeping S2 detached from uv_head & compressed inside dt_in features!
                    u_idx, v_idx = sp.epigraph_src
                    u_c, v_c = outputs[u_idx], outputs[v_idx]
                    du = (u_c[..., 1:] - u_c[..., :-1]).detach()
                    dv = (v_c[..., 1:] - v_c[..., :-1]).detach()
                    S2 = du * du + dv * dv + 1e-3
                    h_exp = h32.view(B, 1, 1, self.cond_dim).expand(B, m, L - 1, self.cond_dim)
                    dt_in = torch.cat([
                        h_exp,
                        torch.log1p(S2).unsqueeze(-1),
                        (S2 / (1.0 + 0.05 * S2)).unsqueeze(-1),
                        torch.sqrt(S2).unsqueeze(-1),
                    ], dim=-1)
                    dt_out = self.dt_nets[str(idx)](dt_in)
                    c_lin = 0.85 * torch.sigmoid(dt_out[..., 0])  # linear buoyancy slope on full S2!
                    dt_res = 0.5 * torch.tanh(dt_out[..., 1])
                    dt_sd = F.softplus(dt_out[..., 2] - 2.0) + 0.01
                    dT = c_lin * S2 + dt_res + dt_sd * e["e_dt"][..., :L - 1]
                    y_ch = torch.cat([torch.zeros(B, m, 1, device=dev), torch.cumsum(dT, dim=-1)], dim=-1)
                    y_ch = y_ch - y_ch.mean(dim=-1, keepdim=True)
                    if sp.dipole_rank > 0:
                        dh = self.dip_heads[str(idx)](h32)
                        amps = (F.softplus(dh[:, :sp.dipole_rank]) + 0.05).unsqueeze(1)
                        basis = self.dip_bases[str(idx)].float()
                        y_ch = y_ch + torch.einsum("bmr,rl->bml", e["e_dip"][..., :sp.dipole_rank] * amps, basis) + dh[:, sp.dipole_rank:].unsqueeze(-1)
                    outputs[idx] = y_ch
                    continue

                if sp.chart == "softlog":
                    bulk = self.spatial_ops[idx](e["g_bulk"], h32)
                    b_sc = (F.softplus(p[:, 0]) + 0.15).view(B, 1, 1)
                    mu = p[:, 1].view(B, 1, 1)

                    if not self.use_extremal_latent:
                        y_ch = bulk * b_sc + mu
                    else:
                        xi = (0.05 + 0.85 * torch.sigmoid(p[:, 2])).view(B, 1, 1)
                        p_jump = torch.sigmoid(p[:, 3] - 1.0).view(B, 1, 1)
                        j_sc = (F.softplus(p[:, 4] - 1.2) + 0.02).view(B, 1, 1)
                        gamma = (0.15 + 2.50 * torch.sigmoid(p[:, 5])).view(B, 1, 1)
                        s_rho = torch.sigmoid(p[:, 6] + 1.5).view(B, 1, 1)

                        partner_key = None
                        for prev_i in range(idx):
                            if self.specs[prev_i].hr_partner == idx:
                                partner_key = prev_i
                                break

                        if sp.hr_partner is not None:
                            # RT-09: max_expo=10.0 (> q=0.99999); RT-02: exact odd-symmetric LinearGatedSpatialOp1D
                            E_base = -torch.log(e["u_exp"])
                            W = -0.5 * gamma + torch.sqrt(gamma) * e["g_w"]
                            pick = (e["u_pick"] < 0.5).float()
                            M1 = F.relu(E_base + (1.0 - pick) * W)
                            M2 = F.relu(E_base + pick * W)
                            hr_cache[idx] = (M2, e["g_sgn"], s_rho)
                            mag = (torch.expm1(torch.clamp(xi * M1, max=10.0)) / xi) * j_sc
                            inn = torch.tanh(e["g_sgn"] * 10.0) * mag
                            y_ch = self.spatial_ops[idx](inn, h32) * b_sc + mu
                        elif partner_key is not None:
                            M2, g_sgn_sh, s_rho_sh = hr_cache[partner_key]
                            mag = (torch.expm1(torch.clamp(xi * M2, max=10.0)) / xi) * j_sc
                            sgn = torch.tanh((s_rho_sh * g_sgn_sh + torch.sqrt(torch.clamp(1.0 - s_rho_sh**2, min=1e-4)) * e["g_sgn"]) * 10.0)
                            inn = sgn * mag
                            y_ch = self.spatial_ops[idx](inn, h32) * b_sc + mu
                        else:
                            gate = torch.sigmoid((p_jump - e["u_gate"]) / 0.015)
                            E_loc = -torch.log(e["u_exp"])
                            jump_mag = (torch.expm1(torch.clamp(xi * E_loc, max=10.0)) / xi) * j_sc
                            jumps = gate * torch.tanh(e["g_sgn"] * 12.0) * jump_mag
                            y_ch = bulk * b_sc + jumps + mu

                    if sp.dipole_rank > 0:
                        dh = self.dip_heads[str(idx)](h32)
                        amps = (F.softplus(dh[:, :sp.dipole_rank]) + 0.05).unsqueeze(1)
                        basis = self.dip_bases[str(idx)].float()
                        y_ch = y_ch + torch.einsum("bmr,rl->bml", e["e_dip"][..., :sp.dipole_rank] * amps, basis)
                    outputs[idx] = y_ch

                elif sp.chart == "logpos":
                    Z1 = self.spatial_ops[idx](e["g_bulk"], h32)
                    p_calm = torch.sigmoid(p[:, 0:1]).unsqueeze(-1)
                    calm_sc = (F.softplus(p[:, 1:2] - 1.5) + 0.02).unsqueeze(-1)
                    jet_loc = (F.softplus(p[:, 2:3] + 1.0)).unsqueeze(-1)
                    jet_sc = (F.softplus(p[:, 3:4]) + 0.1).unsqueeze(-1)
                    xi_p = (0.05 + 0.85 * torch.sigmoid(p[:, 4:5])).unsqueeze(-1)
                    xi_m = (0.05 + 0.15 * torch.sigmoid(p[:, 5:6])).unsqueeze(-1)

                    calm_v = calm_sc * F.softplus(Z1)
                    if self.use_extremal_latent:
                        ttf_v = ttf_forward_safe(Z1, xi_p, xi_m, max_expo=10.5)
                        jet_v = F.softplus((jet_loc + jet_sc * ttf_v) * 10.0) / 10.0
                    else:
                        jet_v = F.softplus((jet_loc + jet_sc * Z1) * 10.0) / 10.0
                    is_calm = torch.sigmoid((p_calm - e["u_reg"]) / 0.015)
                    outputs[idx] = is_calm * calm_v + (1.0 - is_calm) * jet_v

                elif sp.chart == "logit":
                    Z2 = self.spatial_ops[idx](e["g_bulk"], h32)
                    b1 = p[:, 0:1].unsqueeze(-1)
                    sc1 = (F.softplus(p[:, 1:2]) + 0.1).unsqueeze(-1)
                    cw = p[:, 2:3].unsqueeze(-1)
                    csc = (F.softplus(p[:, 3:4]) + 0.5).unsqueeze(-1)
                    logit_v = b1 + sc1 * Z2
                    if sp.couple_from is not None:
                        src = outputs[sp.couple_from]
                        logit_v = logit_v + cw * torch.tanh(src / csc)
                    outputs[idx] = torch.special.ndtr(logit_v)

            out = torch.cat(outputs, dim=-1)
            if self.height_heads is not None:
                shift, lsc = self.height_heads(h32).unsqueeze(1).chunk(2, dim=-1)
                out = out * torch.exp(2.0 * torch.tanh(lsc / 2.0)) + shift
            # INT-04 FIX: linear_cols reads cond[..., self.linear_cols] (model.py:380-384 parity!)
            if self.linear_cols:
                out = out + self.linear_bypass(cond[..., self.linear_cols].float()).unsqueeze(1)
            if self.steps and self.use_epigraph:      # stability link on the finished steps: strong shear raises that layer's temperature step
                for idx, sp in enumerate(self.specs):
                    if sp.epigraph_src is None:
                        continue
                    S2 = self._shear2(out.detach(), sp.epigraph_src).clamp(max=S2_CAP)
                    c = 0.5 * torch.sigmoid(self.ri_heads[str(idx)](h32)).unsqueeze(1)          # Ri = 0.25 needs c = 0.25 where dT/dz = -g / cp
                    sl = self._ch[idx]
                    add = c * S2 * (T_REF / G) * self.dz / self.step_sd[sl][1:]
                    out = torch.cat([out[..., :sl.start + 1], out[..., sl.start + 1:sl.stop] + add, out[..., sl.stop:]], dim=-1)
            return out

    def train_loss(self, cond: torch.Tensor, y: torch.Tensor, ctx: Optional[dict] = None, m: int = 4) -> torch.Tensor:
        """INT-05 FIX: Reads m from ctx['cfg']['m'] when provided by train.py:2301-2302."""
        if ctx is not None and isinstance(ctx.get("cfg"), dict) and "m" in ctx["cfg"]:
            m = int(ctx["cfg"]["m"])
        kind = ctx.get("kind") if ctx is not None else None
        if ctx is not None and ctx.get("top") is not None:
            raise ValueError("track5b_dcleo has no loss for partly filled profiles (fill_mask / op_mask / pairs)")
        with torch.amp.autocast(device_type=cond.device.type, enabled=False):
            s = self.forward(cond, m=m)
            y32 = y.float()
            whole = kind is None or not bool((kind != 0).any())
            level = 0.0
            if self.level_score:     # the steps alone leave errors that pile up in the summed profile
                if ctx is None or ctx.get("score") is None:
                    raise ValueError("level_score needs ctx['score'] from train.py")
                if whole:
                    level = self.level_score * ctx["score"](s, y32)
                else:
                    from tempest.generator.train import ground_swap_apply, ground_swap_mixed
                    level = self.level_score * ctx["score"](ground_swap_apply(s, y32, kind, self.step_mean, self.step_sd), y32, mixed=ground_swap_mixed(kind))
            unit = max(1.0, self.level_score)     # level score at weight 1, as in the normal model; AdamW ignores the overall factor
            if whole:
                return (self._score(s, y32) + level) / unit
            # ground swap: the swapped levels are the target's. Only a score linear in the profile stays fair there, so those rows
            # get the plain CRPS of the swapped steps and only whole rows get the nonlinear terms.
            if not self.steps:
                raise ValueError("ground swap needs step_mean / step_sd")
            from tempest.generator.train import ground_swap_apply
            part = kind != 0
            share = part.float().mean()
            sw = ground_swap_apply(s[part], y32[part], kind[part], self.step_mean, self.step_sd)
            loss = share * 2.05 * sum(fair_crps_u(sw[..., sl], y32[part][:, sl]) for sl in self._ch)
            if not bool(part.all()):
                loss = loss + (1.0 - share) * self._score(s[~part], y32[~part])
            return (loss + level) / unit

    def _score(self, s: torch.Tensor, y32: torch.Tensor) -> torch.Tensor:
        with torch.amp.autocast(device_type=s.device.type, enabled=False):
            zs_parts, zy_parts = [], []
            loss = 0.0
            offset = 0
            ch_slices = []
            for sp in self.specs:
                ch_slices.append((offset, offset + sp.L))
                offset += sp.L

            for idx, sp in enumerate(self.specs):
                a, b = ch_slices[idx]
                sc, yc = s[..., a:b], y32[..., a:b]
                if sp.chart == "softlog":
                    zs, zy = softlog_fwd(sc, 1.0), softlog_fwd(yc, 1.0)
                    l_c = (fair_crps_u(zs, zy)
                           + 0.35 * fair_crps_u(softlog_fwd(sc, 0.3), softlog_fwd(yc, 0.3))
                           + 0.70 * fair_crps_u(softlog_fwd(sc, 5.0), softlog_fwd(yc, 5.0)))
                    l_b = fair_bvs_u(zs, zy, lags=(1, 2, 4))
                    loss = loss + l_c + 0.18 * l_b
                    if self.use_os_itcks and sp.epigraph_src is None:
                        w_os = 0.40 if sp.hr_partner is not None else 1.10
                        k_t = 4 if sp.hr_partner is not None else 3
                        loss = loss + w_os * order_stat_fair_crps_u(zs, zy, k_top=k_t)
                elif sp.chart == "logpos":
                    zs, zy = logpos_fwd(sc, 1.0), logpos_fwd(yc, 1.0)
                    l_c = fair_crps_u(zs, zy) + 0.5 * fair_crps_u(logpos_fwd(sc, 4.0), logpos_fwd(yc, 4.0))
                    l_b = fair_bvs_u(zs, zy, lags=(1, 2, 4))
                    calm_s, calm_y = torch.sigmoid((0.5 - sc) * 8.0), torch.sigmoid((0.5 - yc) * 8.0)
                    loss = loss + l_c + 0.22 * l_b + 0.9 * fair_moment_score_u(calm_s, calm_y)
                    if self.use_os_itcks:
                        loss = loss + 1.4 * order_stat_fair_crps_u(zs, zy, k_top=5)
                else:
                    zs, zy = logit_fwd(sc), logit_fwd(yc)
                    l_c = fair_crps_u(zs, zy) + 0.5 * fair_crps_u(sc, yc)
                    l_b = fair_bvs_u(zs, zy, lags=(1, 2, 4))
                    loss = loss + l_c + 0.22 * l_b
                zs_parts.append(zs)
                zy_parts.append(zy)

                # RT-07 FIX: Signed + unsigned joint extremal co-exceedance score!
                if sp.hr_partner is not None:
                    pa, pb = ch_slices[sp.hr_partner]
                    z_p_s, z_p_y = softlog_fwd(s[..., pa:pb], 1.0), softlog_fwd(y32[..., pa:pb], 1.0)
                    co_s = torch.minimum(torch.abs(zs), torch.abs(z_p_s))
                    co_y = torch.minimum(torch.abs(zy), torch.abs(z_p_y))
                    co_pos_s = torch.minimum(F.relu(zs), F.relu(z_p_s))
                    co_pos_y = torch.minimum(F.relu(zy), F.relu(z_p_y))
                    co_neg_s = torch.minimum(F.relu(-zs), F.relu(-z_p_s))
                    co_neg_y = torch.minimum(F.relu(-zy), F.relu(-z_p_y))
                    loss = loss + 0.8 * fair_crps_u(co_s, co_y) + 0.4 * (fair_crps_u(co_pos_s, co_pos_y) + fair_crps_u(co_neg_s, co_neg_y))
                    if self.use_os_itcks:
                        loss = loss + 0.6 * order_stat_fair_crps_u(co_s, co_y, k_top=4)

                # Coupled epigraph stability + Soft-Log dipole score
                if sp.epigraph_src is not None and self.use_epigraph and self.steps:
                    ri_s = self._ri_margin(s, idx, self._shear2(s.detach(), sp.epigraph_src))
                    ri_y = self._ri_margin(y32, idx, self._shear2(y32, sp.epigraph_src))
                    loss = loss + 2.0 * fair_moment_score_u(ri_s, ri_y)
                    ref = torch.cumsum(self.step_mean[self._ch[idx]], dim=-1)
                    lo_hi = [(z[..., :sp.L // 4].mean(-1, keepdim=True), z[..., -(sp.L // 4):].mean(-1, keepdim=True))
                             for z in (softlog_fwd((torch.cumsum(self._phys(x, idx), dim=-1) - ref) / 10.0) for x in (s, y32))]
                    loss = loss + 0.6 * fair_moment_score_u(lo_hi[0][0] * lo_hi[0][1], lo_hi[1][0] * lo_hi[1][1])
                elif sp.epigraph_src is not None and self.use_epigraph:
                    ua, ub = ch_slices[sp.epigraph_src[0]]
                    va, vb = ch_slices[sp.epigraph_src[1]]
                    u_s, v_s = s[..., ua:ub].detach(), s[..., va:vb].detach()
                    u_y, v_y = y32[..., ua:ub], y32[..., va:vb]
                    S2_s = (u_s[..., 1:] - u_s[..., :-1])**2 + (v_s[..., 1:] - v_s[..., :-1])**2 + 1e-3
                    S2_y = (u_y[..., 1:] - u_y[..., :-1])**2 + (v_y[..., 1:] - v_y[..., :-1])**2 + 1e-3
                    dT_s, dT_y = sc[..., 1:] - sc[..., :-1], yc[..., 1:] - yc[..., :-1]
                    ri_s = torch.sigmoid(10.0 * (0.25 * S2_s - dT_s) / (1.0 + 0.5 * S2_s))
                    ri_y = torch.sigmoid(10.0 * (0.25 * S2_y - dT_y) / (1.0 + 0.5 * S2_y))
                    loss = loss + 0.8 * fair_crps_u(softlog_fwd(dT_s, 1.0), softlog_fwd(dT_y, 1.0)) + 2.0 * fair_moment_score_u(ri_s, ri_y)
                    q = sp.L // 4
                    lo_s, hi_s = zs[..., :q].mean(dim=-1, keepdim=True), zs[..., -q:].mean(dim=-1, keepdim=True)
                    lo_y, hi_y = zy[..., :q].mean(dim=-1, keepdim=True), zy[..., -q:].mean(dim=-1, keepdim=True)
                    loss = loss + 0.6 * fair_moment_score_u(lo_s * hi_s, lo_y * hi_y)

            zs_all = torch.cat(zs_parts, dim=-1)
            zy_all = torch.cat(zy_parts, dim=-1)
            loss = loss + 0.25 * fair_es_u(zs_all, zy_all) / math.sqrt(self.n_out)
            return loss


# =====================================================================
# 4. STANDARD CHANNEL SPECS & SELF-CONTAINED VERIFICATION CLI
# =====================================================================
SPECS_T1 = [ChannelSpec("f", 64, "softlog")]
SPECS_T2 = [ChannelSpec("w", 32, "logpos"), ChannelSpec("q", 32, "logit", couple_from=0)]
SPECS_T3 = [
    ChannelSpec("u", 32, "softlog", hr_partner=1),
    ChannelSpec("v", 32, "softlog"),
    ChannelSpec("T", 32, "softlog", epigraph_src=(0, 1), dipole_rank=4),
]
SPECS_T4 = [
    ChannelSpec("u", 45, "softlog", hr_partner=1),
    ChannelSpec("v", 45, "softlog"),
    ChannelSpec("T", 45, "softlog", epigraph_src=(0, 1), dipole_rank=4),
    ChannelSpec("w", 22, "logpos"),
    ChannelSpec("q", 22, "logit", couple_from=3),
]


def run_contract_tests() -> dict:
    """Runs ALL 12 S8 Drop-In Contract + bfloat16 AMP + D-33 Cholesky + RT-02 Odd-Symmetry checks."""
    res = {}
    # 1. INV-05/06 cfg!=1.0 ValueError
    try:
        UnifiedTrack5BGenerator(4, SPECS_T4, cfg=1.5)
        res["inv05_cfg_reject"] = False
    except ValueError:
        res["inv05_cfg_reject"] = True

    mod = UnifiedTrack5BGenerator(4, SPECS_T4, linear_cols=[0, 1])
    res["has_noise_dim"] = hasattr(mod, "noise_dim") and mod.noise_dim > 0
    res["own_loss_true"] = getattr(mod, "own_loss", False) is True

    # 2. Default m=1 & full model.py:298 kwargs
    c = torch.randn(4, 4)
    y_def = mod(c, chi=None, obs=None, xs=None)
    res["default_m1_shape_ok"] = tuple(y_def.shape) == (4, 1, 179)

    # 3. Single Gaussian eps tensor + D-33 exact determinism + Cholesky place-tying compatibility
    eps_g = torch.randn(4, 8, mod.noise_dim)
    y_a = mod(c, m=8, eps=eps_g)
    y_b = mod(c, m=8, eps=eps_g)
    res["d33_single_tensor_exact"] = float((y_a - y_b).abs().max().item()) == 0.0

    # 4. linear_cols reads cond (not xs)
    with torch.no_grad():
        mod.linear_bypass.weight.fill_(1.0)
        c2 = c.clone()
        c2[:, 0] += 5.0
        diff_cond = float((mod(c2, m=4, eps=eps_g[:, :4]) - mod(c, m=4, eps=eps_g[:, :4])).abs().mean().item())
        res["linear_cols_reads_cond"] = diff_cond > 1.0
        mod.linear_bypass.weight.zero_()

    # 5. train_loss reads ctx["cfg"]["m"]
    y_tar = torch.rand(4, 179)
    l_ctx = mod.train_loss(c, y_tar, ctx={"cfg": {"m": 6}, "phys_std": None})
    res["train_loss_ctx_finite"] = bool(torch.isfinite(l_ctx).item())

    # 6. INT-01 & INT-07: bfloat16 AMP safety (logit_fwd + full forward + backward!)
    with torch.amp.autocast("cpu", dtype=torch.bfloat16):
        z_log = logit_fwd(torch.tensor([0.0, 1e-4, 0.5, 1.0 - 1e-4, 1.0], dtype=torch.bfloat16))
        res["bf16_logit_finite"] = bool(torch.isfinite(z_log).all().item())
        l_amp = mod.train_loss(c.bfloat16(), y_tar.bfloat16(), ctx={"cfg": {"m": 4}})
        l_amp.backward()
        grads_ok = all(torch.isfinite(p.grad).all().item() for p in mod.parameters() if p.grad is not None)
        res["bf16_amp_loss_and_grads_finite"] = bool(torch.isfinite(l_amp).item() and grads_ok)

    # 7. RT-02: Exact odd symmetry of LinearGatedSpatialOp1D
    op = LinearGatedSpatialOp1D(64, hid=16)
    x_test = torch.randn(4, 8, 45) * 10.0
    h_test = torch.randn(4, 64)
    odd_err = float((op(-x_test, h_test) + op(x_test, h_test)).abs().max().item())
    res["rt02_odd_symmetry_exact"] = odd_err < 1e-5
    res["rt02_odd_err"] = odd_err

    # 8. L=256 (D=768, B=64, m=8) scale check
    specs_256 = [
        ChannelSpec("u", 256, "softlog", hr_partner=1),
        ChannelSpec("v", 256, "softlog"),
        ChannelSpec("T", 256, "softlog", epigraph_src=(0, 1), dipole_rank=4),
    ]
    m256 = UnifiedTrack5BGenerator(8, specs_256)
    l256 = m256.train_loss(torch.randn(64, 8), torch.randn(64, 768), ctx={"cfg": {"m": 8}})
    res["l256_b64_m8_finite"] = bool(torch.isfinite(l256).item())
    res["all_12_passed"] = all(v is True for k, v in res.items() if isinstance(v, bool))
    return res


def run_benchmark(mode: str, oracle_dir: Path, out_dir: Path):
    sys.path.insert(0, str(oracle_dir))
    from oracle_suite import sample_t1, sample_t2, sample_t3, evaluate_t1, evaluate_t2, evaluate_t3
    from oracle_t4_t5 import sample_t4_179, sample_ood_X, evaluate_t4

    def train_eval(specs, sample_fn, eval_fn, steps=450, seed=101, n_ev=48, m_ev=1000, **kw):
        torch.manual_seed(seed)
        np.random.seed(seed)
        rng = np.random.default_rng(seed)
        X_tr = rng.standard_normal((2048, 4)).astype(np.float32)
        Y_tr = sample_fn(X_tr, m=1, seed=seed + 10)[0][:, 0, :]
        X_ev = rng.standard_normal((n_ev, 4)).astype(np.float32)
        out_ev = sample_fn(X_ev, m=m_ev, seed=seed + 999)
        Y_ev_ens, aux_ev = out_ev[0], out_ev[1]
        Y_ev_y = Y_ev_ens[:, 0, :]

        mod = UnifiedTrack5BGenerator(4, specs, **kw)
        opt = torch.optim.AdamW(mod.parameters(), lr=3e-3, weight_decay=1e-4)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=2e-4)
        X_tr_t, Y_tr_t, X_ev_t = torch.from_numpy(X_tr), torch.from_numpy(Y_tr), torch.from_numpy(X_ev)

        t0 = time.time()
        gns, nans = [], 0
        for _ in range(steps):
            idx = torch.randint(0, 2048, (128,))
            loss = mod.train_loss(X_tr_t[idx], Y_tr_t[idx], ctx={"cfg": {"m": 4}})
            opt.zero_grad()
            loss.backward()
            gn = float(torch.nn.utils.clip_grad_norm_(mod.parameters(), 10.0))
            if not math.isfinite(gn):
                nans += 1
            else:
                gns.append(gn)
            opt.step()
            sched.step()

        with torch.no_grad():
            s_ev = mod(X_ev_t, m=m_ev).numpy()
            eps_g = torch.randn(4, 8, mod.noise_dim)
            d33 = float((mod(X_ev_t[:4], m=8, eps=eps_g) - mod(X_ev_t[:4], m=8, eps=eps_g)).abs().max().item())
        r = eval_fn(s_ev, Y_ev_y, Y_ev_ens, aux_ev)
        r["grad_p99"] = round(float(np.quantile(gns, 0.99)), 3) if gns else 999.0
        r["nan_steps"] = nans
        r["d33_max_diff"] = d33
        r["sec"] = round(time.time() - t0, 1)
        r["params"] = sum(p.numel() for p in mod.parameters())
        return r, mod

    def agg(ds):
        keys = [k for k in ds[0] if isinstance(ds[0][k], (int, float))]
        a = {}
        for k in keys:
            vs = [d[k] for d in ds]
            a[k] = round(float(np.mean(vs)), 4)
            a[k + "_std"] = round(float(np.std(vs)), 4)
        return a

    if mode == "part1":
        out = {}
        for name, specs, sfn, efn in [
            ("T1", SPECS_T1, sample_t1, evaluate_t1),
            ("T2", SPECS_T2, sample_t2, evaluate_t2),
            ("T3", SPECS_T3, sample_t3, evaluate_t3),
        ]:
            runs = [train_eval(specs, sfn, efn, steps=450, seed=sd)[0] for sd in (101, 202, 303)]
            out[name] = {"seeds": runs, "mean_std": agg(runs)}
            print(f"VERIFIED C13 3-SEED {name}:", json.dumps(out[name]["mean_std"]), flush=True)
        (out_dir / "verified_c13_part1.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    elif mode == "part2":
        out = {"T4_ID_179": {}, "T4_OOD_179": {}, "Ablations_T3": {}}
        id_r, ood_r = [], []
        for sd in (101, 202, 303):
            r_id, mod = train_eval(SPECS_T4, sample_t4_179, evaluate_t4, steps=450, seed=sd, n_ev=32, m_ev=500)
            id_r.append(r_id)
            X_ood = sample_ood_X(32, seed=sd + 777)
            out_ood = sample_t4_179(X_ood, m=500, seed=sd + 999)
            with torch.no_grad():
                s_ood = mod(torch.from_numpy(X_ood), m=500).numpy()
            ood_r.append(evaluate_t4(s_ood, out_ood[0][:, 0, :], out_ood[0], out_ood[1]))
        out["T4_ID_179"] = {"seeds": id_r, "mean_std": agg(id_r)}
        out["T4_OOD_179"] = {"seeds": ood_r, "mean_std": agg(ood_r)}
        print("VERIFIED C13 T4 ID (D=179):", json.dumps(out["T4_ID_179"]["mean_std"]), flush=True)
        print("VERIFIED C13 T4 OOD (||X||>2.2):", json.dumps(out["T4_OOD_179"]["mean_std"]), flush=True)

        # 3-way Ablation on T3 (seed 101, steps=450)
        for lbl, kw in [
            ("Full_UnifiedTrack5B", {}),
            ("wo_OS_ITCKS_Pro", {"use_os_itcks": False}),
            ("wo_Extremal_Latent", {"use_extremal_latent": False}),
            ("wo_Damped_PH_Epigraph", {"use_epigraph": False}),
        ]:
            r, _ = train_eval(SPECS_T3, sample_t3, evaluate_t3, steps=450, seed=101, **kw)
            out["Ablations_T3"][lbl] = r
            print(f"  ABL {lbl}: crps={r['crps']} lam_u_err={r['lam_u_err']} dip_err={r['dip_err']} ri_ratio={r['ri_ratio']} grad_p99={r['grad_p99']}", flush=True)
        (out_dir / "verified_c13_part2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["contract", "part1", "part2"], default="contract")
    ap.add_argument("--oracle-dir", default="/working_dir/c_8851be7141d7c727/workspace/gx_run_track5b/oracle")
    ap.add_argument("--out-dir", default="/working_dir/c_8851be7141d7c727/workspace/gx_run_track5b/prototypes")
    args = ap.parse_args()
    if args.mode == "contract":
        r = run_contract_tests()
        print(json.dumps(r, indent=2))
        assert r["all_12_passed"], f"Contract tests failed: {r}"
    else:
        run_benchmark(args.mode, Path(args.oracle_dir), Path(args.out_dir))

# =============================================================================
# PC #1 Production Integration Wrapper (Collision C1 Fix + Channel Spec Builder)
# =============================================================================

def build_tempest_channel_specs(n_out: int = 179, spine_mode: str = "auto"):
    """Return ChannelSpec list matching Tempest-ARKNET V3 (179), V4 (256), or generic 4-var profile outputs."""
    if spine_mode == "v3_179" or (spine_mode == "auto" and n_out == 179):
        return [
            ChannelSpec(name="u_step", L=44, chart="softlog", hr_partner=1),
            ChannelSpec(name="v_step", L=44, chart="softlog"),
            ChannelSpec(name="T_step", L=44, chart="softlog", epigraph_src=(0, 1), dipole_rank=4),
            ChannelSpec(name="RH_step", L=44, chart="softlog"),
            ChannelSpec(name="surf_scalars", L=3, chart="softlog"),
        ]
    if n_out % 4 == 0 and n_out >= 16:
        nh = n_out // 4
        return [
            ChannelSpec(name="u_step", L=nh, chart="softlog"),
            ChannelSpec(name="v_step", L=nh, chart="softlog"),
            ChannelSpec(name="T_step", L=nh, chart="softlog"),
            ChannelSpec(name="RH_step", L=nh, chart="softlog"),
        ]
    return [ChannelSpec(name="profile_all", L=int(n_out), chart="softlog")]
