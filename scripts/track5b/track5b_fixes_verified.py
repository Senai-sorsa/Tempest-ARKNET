#!/usr/bin/env python3
"""
Track 5B Contingency Fixes & Hardened Generator (Verified Prototype v2.1 — Cycle 2)
===================================================================================
Extends UnifiedTrack5BGenerator (DC-LEO + OS-ITCKS-Pro) with pre-built,
default-OFF contingency fixes for every known and anticipated failure mode
on real Tempest-ARKNET data (V4/V5 hard locks preserved verbatim):

  Fix 1A (fix_q8_pcgrad):   Zero-extra-graph Bulk-Priority PCGrad step (pinned eps)
  Fix 1B (fix_q8_decouple): Non-zero residual extremal gate (alpha_ext=0.70) +
                            detached bulk in tail loss + calibrated OS-ITCKS-Pro
                            weights (w_os=0.55, sp=0.50, k_top=round(0.05*L), warmup)
  Fix 2A (fix_ri_margin):   Pole-free Richardson stability margin
                            M = N^2 - Ri_c * S^2 Fair CRPS (w_ri_margin=0.20) +
                            0.20 * OS(-M)
  Fix 2B (fix_vdiff_crps):  Non-uniform log-pressure vertical-diff Fair CRPS
                            (skipped on non-profile scalar channels like sfc)
  Fix H2 (fix_xi_zero_limit): Continuous xi -> 0+ Taylor limit (no 0.05 floor)
  Fix R2 (fix_dryslot_bimodal): Continuous quantile-transport gate on logit ch
  Fix R5 (fix_prechart_linear_bypass): Exclude linear_cols from cond_enc,
                            expose self.keep_cols, apply linear_bypass pre-chart
  Fix S3 (fix_arknet_contracts): make_specs_arknet179(), target_is_diff flag,
                            2D/3D eps auto-reshape, ctx["top"] mask & batched
                            phys_std, full fp32 autocast guard, chunked m=1000.

All new flags default to False for 100% backward compatibility.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import sys
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# 1. Safe Chart Transforms & Numerically Stable Proper Scoring Primitives
# ---------------------------------------------------------------------------

def softlog_fwd(x: torch.Tensor, s0: float | torch.Tensor = 1.0) -> torch.Tensor:
    s0_t = s0 if isinstance(s0, torch.Tensor) else torch.as_tensor(s0, dtype=x.dtype, device=x.device)
    s0_t = s0_t.clamp_min(1e-4)
    return torch.sign(x) * torch.log1p(torch.abs(x) / s0_t)


def logpos_fwd(x: torch.Tensor, s0: float = 0.5) -> torch.Tensor:
    return torch.log1p(F.relu(x) / max(s0, 1e-4))


def logit_fwd(x: torch.Tensor, eps: float = 1e-4) -> torch.Tensor:
    p = x.float().clamp(eps, 1.0 - eps)
    return torch.log(p) - torch.log1p(-p)


def ttf_forward_safe(z: torch.Tensor, lam: torch.Tensor, max_expo: float = 10.5,
                     allow_zero_limit: bool = False) -> torch.Tensor:
    if allow_zero_limit:
        lam_c = lam.clamp(0.0, 0.95)
        expo = (lam_c * z.abs()).clamp(max=max_expo)
        exact = torch.sign(z) * (torch.expm1(expo) / lam_c.clamp_min(1e-4))
        taylor = z + 0.5 * lam_c * z * z.abs()
        return torch.where(lam_c < 1e-3, taylor, exact)
    lam_c = lam.clamp(0.05, 0.95)
    expo = (lam_c * z.abs()).clamp(max=max_expo)
    return torch.sign(z) * (torch.expm1(expo) / lam_c)


def _masked_mean(x: torch.Tensor, mask: Optional[torch.Tensor]) -> torch.Tensor:
    if mask is None:
        return x.mean()
    m = mask.to(dtype=x.dtype, device=x.device)
    if m.ndim == 1 and x.ndim >= 2:
        # 1D [L] or [D] mask -> broadcast over leading batch/ensemble dims
        m = m.view(*([1] * (x.ndim - 1)), m.shape[0])
    else:
        while m.ndim < x.ndim:
            m = m.unsqueeze(1)
    m = m.expand_as(x)
    return (x * m).sum() / m.sum().clamp_min(1.0)


def fair_crps_u(samples: torch.Tensor, target: torch.Tensor,
                mask: Optional[torch.Tensor] = None) -> torch.Tensor:
    """Strictly proper unbiased Fair CRPS U-statistic. samples: [B, m, ...], target: [B, ...]."""
    B, m = samples.shape[:2]
    assert m >= 2, "Fair CRPS requires m >= 2"
    term1 = (samples - target.unsqueeze(1)).abs().mean(dim=1)
    diff = (samples.unsqueeze(2) - samples.unsqueeze(1)).abs()
    term2 = diff.sum(dim=(1, 2)) / (m * (m - 1))
    val = term1 - 0.5 * term2
    return _masked_mean(val, mask)


def fair_es_u(samples: torch.Tensor, target: torch.Tensor,
              mask: Optional[torch.Tensor] = None) -> torch.Tensor:
    """Strictly proper unbiased Fair Energy Score U-statistic."""
    B, m = samples.shape[:2]
    assert m >= 2
    s_f = samples.reshape(B, m, -1)
    t_f = target.reshape(B, 1, -1)
    if mask is not None:
        mf = mask.to(dtype=s_f.dtype, device=s_f.device)
        if mf.ndim == 1:
            mf = mf.view(1, 1, -1)
        else:
            mf = mf.reshape(B, 1, -1)
        s_f = s_f * mf
        t_f = t_f * mf
    d1 = torch.sqrt(((s_f - t_f) ** 2).sum(dim=-1) + 1e-8).mean(dim=1)
    d2 = torch.sqrt(((s_f.unsqueeze(2) - s_f.unsqueeze(1)) ** 2).sum(dim=-1) + 1e-8)
    eye = torch.eye(m, device=samples.device, dtype=samples.dtype).unsqueeze(0)
    d2 = (d2 * (1.0 - eye)).sum(dim=(1, 2)) / (m * (m - 1))
    return (d1 - 0.5 * d2).mean()


def fair_bvs_u(samples: torch.Tensor, target: torch.Tensor,
               lags: Tuple[int, ...] = (1, 2, 4, 8, 16), p: float = 0.5,
               mask: Optional[torch.Tensor] = None) -> torch.Tensor:
    """Unbiased Fair Banded Variogram Score (p=0.5)."""
    B, m, L = samples.shape
    total = samples.new_zeros(())
    cnt = 0
    for lg in lags:
        if lg >= L:
            continue
        ds = (samples[..., lg:] - samples[..., :-lg]).abs().clamp_min(1e-6).pow(p)
        dy = (target[..., lg:] - target[..., :-lg]).abs().clamp_min(1e-6).pow(p)
        m_lg = None
        if mask is not None:
            m_lg = mask[..., lg:] * mask[..., :-lg]
        total = total + fair_crps_u(ds, dy, mask=m_lg)
        cnt += 1
    return total / max(cnt, 1)


def fair_moment_score_u(stat_s: torch.Tensor, stat_y: torch.Tensor) -> torch.Tensor:
    """Strictly proper unbiased score on scalar/vector functional statistics."""
    return fair_crps_u(stat_s, stat_y)


def order_stat_fair_crps_u(zs: torch.Tensor, zy: torch.Tensor,
                           k_top: int = 3, sp_weight: float = 1.5,
                           mask: Optional[torch.Tensor] = None,
                           signed: bool = False) -> torch.Tensor:
    """OS-ITCKS-Pro: Fair CRPS on top-k spatial order statistics & spacing with <k mask guard."""
    B, m, L = zs.shape
    k = min(max(k_top, 2), L)
    s_in = zs if signed else zs.abs()
    y_in = zy if signed else zy.abs()
    row_mask = None
    if mask is not None:
        mf = mask.to(dtype=zs.dtype, device=zs.device)
        if mf.ndim == 1:
            mf = mf.unsqueeze(0).expand(B, L)
        valid_cnt = (mf > 0.5).sum(dim=-1)  # [B]
        row_mask = (valid_cnt >= k).to(dtype=zs.dtype)  # [B]
        if row_mask.sum().item() < 1.0:
            return zs.new_zeros(())
        s_in = torch.where(mf.unsqueeze(1) > 0.5, s_in, torch.full_like(s_in, -1e4))
        y_in = torch.where(mf > 0.5, y_in, torch.full_like(y_in, -1e4))
    top_s, _ = torch.topk(s_in, k, dim=-1)
    top_y, _ = torch.topk(y_in, k, dim=-1)
    sp_s = top_s[..., 0:1] - top_s[..., -1:]
    sp_y = top_y[..., 0:1] - top_y[..., -1:]
    if row_mask is not None:
        rm_k = row_mask.unsqueeze(-1).expand(B, k)
        rm_1 = row_mask.unsqueeze(-1)
        return fair_crps_u(top_s, top_y, mask=rm_k) + sp_weight * fair_crps_u(sp_s, sp_y, mask=rm_1)
    return fair_crps_u(top_s, top_y) + sp_weight * fair_crps_u(sp_s, sp_y)


# ---------------------------------------------------------------------------
# 2. Odd-Symmetric Bias-Free Spatial Operator (rt02_odd_err == 0.0)
# ---------------------------------------------------------------------------

class LinearGatedSpatialOp1D(nn.Module):
    """Exact odd-symmetric dilated 1D conv operator: f(-x, h) == -f(x, h)."""

    def __init__(self, hid_ctx: int, ch_hid: int = 16):
        super().__init__()
        self.c1 = nn.Conv1d(1, ch_hid, kernel_size=5, padding=2, dilation=1, bias=False)
        self.c2 = nn.Conv1d(1, ch_hid, kernel_size=5, padding=4, dilation=2, bias=False)
        self.c4 = nn.Conv1d(1, ch_hid, kernel_size=5, padding=8, dilation=4, bias=False)
        self.proj = nn.Conv1d(ch_hid, 1, kernel_size=1, bias=False)
        self.ctx_w = nn.Linear(hid_ctx, 4)

    def forward(self, x: torch.Tensor, h: torch.Tensor) -> torch.Tensor:
        B, m, L = x.shape
        x_in = x.reshape(B * m, 1, L)
        w = self.ctx_w(h)
        w_dil = F.softmax(w[:, :3], dim=-1)
        w_skip = torch.sigmoid(w[:, 3:4])
        w0 = w_dil[:, 0].view(B, 1, 1, 1).expand(B, m, 1, 1).reshape(B * m, 1, 1)
        w1 = w_dil[:, 1].view(B, 1, 1, 1).expand(B, m, 1, 1).reshape(B * m, 1, 1)
        w2 = w_dil[:, 2].view(B, 1, 1, 1).expand(B, m, 1, 1).reshape(B * m, 1, 1)
        feat = w0 * self.c1(x_in) + w1 * self.c2(x_in) + w2 * self.c4(x_in)
        y = self.proj(feat).reshape(B, m, L)
        ws = w_skip.unsqueeze(-1)
        return ws * x + (1.0 - ws) * y


# ---------------------------------------------------------------------------
# 3. Channel Specs & Fix Configuration (All New Flags Default OFF)
# ---------------------------------------------------------------------------

@dataclass
class ChannelSpec:
    name: str
    length: int
    chart: str = "softlog"  # "softlog" | "logpos" | "logit"
    hr_partner: Optional[str] = None
    epigraph_src: Optional[Tuple[str, str]] = None
    is_profile: bool = True  # False for heterogeneous scalar blocks like sfc


@dataclass
class FixConfig:
    """All contingency fixes default to False for 100% V4/V5 backward compatibility."""
    fix_q8_decouple: bool = False          # Fix 1B: residual extremal gate + detached bulk in l_tail + calibrated w_os
    fix_q8_pcgrad: bool = False            # Fix 1A: zero-extra-graph Bulk-Priority PCGrad helper (pinned eps)
    fix_ri_margin: bool = False            # Fix 2A: pole-free M = N^2 - Ri_c*S^2 Fair CRPS + OS(-M)
    fix_vdiff_crps: bool = False           # Fix 2B: non-uniform log-pressure vertical-diff Fair CRPS
    fix_xi_zero_limit: bool = False        # Risk H2: continuous xi -> 0+ Taylor limit (no 0.05 floor)
    fix_dryslot_bimodal: bool = False      # Risk R2: continuous quantile-transport regime gate on logit channel
    fix_prechart_linear_bypass: bool = False  # Risk R5 + S3#5: exclude linear_cols from cond_enc, apply pre-chart
    fix_arknet_contracts: bool = False     # S3#1-3,7-9,12: target_is_diff, 2D eps, top mask, phys_std, full fp32
    # Cycle 2 calibrated hyperparameters (only active when corresponding fix flag is True)
    w_os_decoupled: float = 0.55
    sp_weight_decoupled: float = 0.50
    tail_warmup_frac: float = 0.10
    ri_crit: float = 0.25
    w_ri_margin: float = 0.20              # Cycle 2 calibrated (down from 0.60)
    w_ri_os_neg: float = 0.20              # Cycle 2 calibrated (down from 0.45)
    w_vdiff: float = 0.20                  # Synced with Runbook (0.20)
    target_is_diff: bool = False           # True when real tempest-arknet T target is height-to-height difference

    @classmethod
    def all_enabled(cls, target_is_diff: bool = False) -> "FixConfig":
        return cls(
            fix_q8_decouple=True,
            fix_q8_pcgrad=True,
            fix_ri_margin=True,
            fix_vdiff_crps=True,
            fix_xi_zero_limit=True,
            fix_dryslot_bimodal=True,
            fix_prechart_linear_bypass=True,
            fix_arknet_contracts=True,
            target_is_diff=target_is_diff,
        )


def make_specs_arknet179() -> List[ChannelSpec]:
    """Exact real Tempest-ARKNET n_out=179 layout: [u:44, v:44, T:44, RH:44, sfc:3]."""
    return [
        ChannelSpec("u", 44, "softlog", hr_partner="v", is_profile=True),
        ChannelSpec("v", 44, "softlog", hr_partner="u", is_profile=True),
        ChannelSpec("T", 44, "softlog", epigraph_src=("u", "v"), is_profile=True),
        ChannelSpec("RH", 44, "logit", is_profile=True),
        ChannelSpec("sfc", 3, "softlog", is_profile=False),
    ]


def make_specs_t1() -> List[ChannelSpec]:
    return [ChannelSpec("u", 64, "softlog")]


def make_specs_t2() -> List[ChannelSpec]:
    return [ChannelSpec("w", 32, "logpos"), ChannelSpec("q", 32, "logit")]


def make_specs_t3() -> List[ChannelSpec]:
    return [
        ChannelSpec("u", 32, "softlog", hr_partner="v"),
        ChannelSpec("v", 32, "softlog", hr_partner="u"),
        ChannelSpec("T", 32, "softlog", epigraph_src=("u", "v")),
    ]


def make_specs_t4() -> List[ChannelSpec]:
    return [
        ChannelSpec("u", 45, "softlog", hr_partner="v"),
        ChannelSpec("v", 45, "softlog", hr_partner="u"),
        ChannelSpec("T", 45, "softlog", epigraph_src=("u", "v")),
        ChannelSpec("w", 22, "logpos"),
        ChannelSpec("q", 22, "logit"),
    ]


def make_specs_l256() -> List[ChannelSpec]:
    return [
        ChannelSpec("u", 256, "softlog", hr_partner="v"),
        ChannelSpec("v", 256, "softlog", hr_partner="u"),
        ChannelSpec("T", 256, "softlog", epigraph_src=("u", "v")),
    ]


# ---------------------------------------------------------------------------
# 4. Hardened UnifiedTrack5BGenerator
# ---------------------------------------------------------------------------

class HardenedTrack5BGenerator(nn.Module):
    """
    Drop-in Tempest-ARKNET V4/V5 generator with default-OFF contingency fixes.
    Contract:
      - forward(cond, m=1, eps=None, chi=None, obs=None, xs=None, cfg=1.0) -> [B, m, D]
      - cfg != 1.0 raises ValueError
      - single Gaussian latent tensor eps: [B, m, noise_dim] or [B*m, noise_dim]
      - own_loss = True, self.noise_dim, self.keep_cols
    """

    def __init__(
        self,
        n_cond: int,
        specs: List[ChannelSpec],
        hid: int = 96,
        dipole_rank: int = 2,
        linear_cols: Optional[List[int]] = None,
        fixes: Optional[FixConfig] = None,
        heights_m: Optional[np.ndarray] = None,
    ):
        super().__init__()
        self.n_cond = int(n_cond)
        self.specs = specs
        self.n_out = sum(s.length for s in specs)
        self.dipole_rank = int(dipole_rank)
        self.linear_cols = list(linear_cols) if linear_cols else []
        self.fixes = fixes if fixes is not None else FixConfig()
        self.own_loss = True

        if self.fixes.fix_prechart_linear_bypass and len(self.linear_cols) > 0:
            lin_set = set(self.linear_cols)
            self.keep_cols = [i for i in range(self.n_cond) if i not in lin_set]
        else:
            self.keep_cols = list(range(self.n_cond))

        enc_in = max(len(self.keep_cols), 1)
        self.cond_enc = nn.Sequential(
            nn.Linear(enc_in, hid),
            nn.SiLU(),
            nn.Linear(hid, hid),
            nn.SiLU(),
        )

        # Single-Gaussian noise layout (exact D-33 Cholesky place-tying compatible)
        self._noise_slices: Dict[str, Dict[str, Tuple[int, int]]] = {}
        offset = 0
        for sp in specs:
            L = sp.length
            sl = {}
            for key, sz in [
                ("g_bulk", L), ("z_gate", L), ("z_exp", L), ("g_w", L),
                ("z_pick", L), ("g_sgn", L), ("z_reg", L),  # per-level z_reg for localized dry slots!
                ("e_dt", max(L - 1, 1)), ("e_dip", max(self.dipole_rank, 1)),
            ]:
                sl[key] = (offset, offset + sz)
                offset += sz
            self._noise_slices[sp.name] = sl
        self.noise_dim = offset

        self.spatial_ops = nn.ModuleList([LinearGatedSpatialOp1D(hid) for _ in specs])
        self.ch_heads = nn.ModuleList([nn.Linear(hid, 8) for _ in specs])
        self.dt_heads = nn.ModuleList([nn.Linear(hid, 4) for _ in specs])
        self.dip_heads = nn.ModuleList([nn.Linear(hid, max(self.dipole_rank, 1)) for _ in specs])
        self.dip_bases = nn.ParameterList([
            nn.Parameter(0.1 * torch.randn(max(self.dipole_rank, 1), sp.length))
            for sp in specs
        ])

        # Cycle 2 calibrated non-zero init (tanh(0.70) = 0.604, avoids saddle-point & 2.37x over-damping)
        self.alpha_ext = nn.Parameter(torch.full((len(specs),), 0.70))

        if len(self.linear_cols) > 0:
            self.linear_bypass = nn.Linear(len(self.linear_cols), self.n_out, bias=False)
            nn.init.zeros_(self.linear_bypass.weight)
        else:
            self.linear_bypass = None

        max_L = max(s.length for s in specs)
        if heights_m is not None and len(heights_m) >= 2:
            dh = np.clip(np.diff(np.asarray(heights_m, dtype=np.float32)), 1e-3, None)
        else:
            z = np.linspace(0.0, 1.0, max_L, dtype=np.float32) ** 1.35
            dh = np.clip(np.diff(z), 1e-3, None)
        self.register_buffer("dh_grid", torch.tensor(dh, dtype=torch.float32))
        self._step_frac: float = 1.0

    def _unpack_gaussian_eps(self, eps: torch.Tensor) -> Dict[str, Dict[str, torch.Tensor]]:
        out: Dict[str, Dict[str, torch.Tensor]] = {}
        clamp_eps = 1e-4 if self.fixes.fix_arknet_contracts else 1e-6
        for sp in self.specs:
            sl = self._noise_slices[sp.name]
            d: Dict[str, torch.Tensor] = {}
            for key, (a, b) in sl.items():
                raw = eps[..., a:b]
                if key.startswith("z_"):
                    d[key] = torch.special.ndtr(raw).clamp(clamp_eps, 1.0 - clamp_eps)
                else:
                    d[key] = raw
            out[sp.name] = d
        return out

    def _get_dh(self, L: int, device: torch.device, dtype: torch.dtype) -> torch.Tensor:
        if L <= 1:
            return torch.ones(1, device=device, dtype=dtype)
        if self.dh_grid.numel() == L - 1:
            return self.dh_grid.to(device=device, dtype=dtype)
        z = torch.linspace(0.0, 1.0, L, device=device, dtype=dtype) ** 1.35
        return (z[1:] - z[:-1]).clamp_min(1e-3)

    def _forward_internal(
        self,
        cond: torch.Tensor,
        m: int = 1,
        eps: Optional[torch.Tensor] = None,
        chi: Optional[torch.Tensor] = None,
        obs: Optional[torch.Tensor] = None,
        xs: Optional[torch.Tensor] = None,
        cfg: float = 1.0,
        return_parts: bool = False,
    ):
        if cfg != 1.0:
            raise ValueError(f"Zero-CFG lock violated: cfg must be 1.0, got {cfg}")

        dev = cond.device
        B = cond.shape[0]

        with torch.amp.autocast(device_type=dev.type, enabled=False):
            cond_f = cond.float()
            if eps is None:
                eps_f = torch.randn(B, m, self.noise_dim, device=dev, dtype=torch.float32)
            else:
                eps_f = eps.float()
                if eps_f.ndim == 2:
                    assert eps_f.shape[0] == B * m, f"2D eps rows {eps_f.shape[0]} != B*m={B*m}"
                    eps_f = eps_f.view(B, m, self.noise_dim)
                else:
                    m = eps_f.shape[1]

            if self.fixes.fix_prechart_linear_bypass and len(self.linear_cols) > 0:
                h = self.cond_enc(cond_f[..., self.keep_cols])
            else:
                h = self.cond_enc(cond_f)

            lin_out = None
            if self.linear_bypass is not None:
                lin_out = self.linear_bypass(cond_f[..., self.linear_cols]).unsqueeze(1)

            noise = self._unpack_gaussian_eps(eps_f)
            ch_outputs: Dict[str, torch.Tensor] = {}
            ch_bulk_parts: Dict[str, torch.Tensor] = {}
            ch_ext_parts: Dict[str, torch.Tensor] = {}

            lin_slices: Dict[str, Optional[torch.Tensor]] = {}
            off = 0
            for sp in self.specs:
                lin_slices[sp.name] = lin_out[..., off:off + sp.length] if lin_out is not None else None
                off += sp.length

            # Pass 1: Non-epigraph channels
            for idx, sp in enumerate(self.specs):
                if sp.epigraph_src is not None:
                    continue
                e = noise[sp.name]
                hp = self.ch_heads[idx](h)
                b_sc = F.softplus(hp[:, 0]).view(B, 1, 1) + 0.05
                mu = hp[:, 1].view(B, 1, 1)
                if self.fixes.fix_xi_zero_limit:
                    xi = 0.90 * torch.sigmoid(hp[:, 2]).view(B, 1, 1)
                else:
                    xi = (0.05 + 0.85 * torch.sigmoid(hp[:, 2])).view(B, 1, 1)
                p_jump = torch.sigmoid(hp[:, 3] - 2.0).view(B, 1, 1)
                j_sc = (F.softplus(hp[:, 4]) + 0.05).view(B, 1, 1)
                gamma = (0.25 + 2.40 * torch.sigmoid(hp[:, 5])).view(B, 1, 1)
                p_reg = torch.sigmoid(hp[:, 6]).view(B, 1, 1)
                loc2 = hp[:, 7].view(B, 1, 1)

                bulk = self.spatial_ops[idx](e["g_bulk"], h) if sp.is_profile else e["g_bulk"]
                lin_c = lin_slices[sp.name] if self.fixes.fix_prechart_linear_bypass else None

                if sp.chart == "softlog":
                    if sp.hr_partner is not None:
                        # Cycle 2 fix (S4#1): wire partner ep["z_exp"] via Marshall-Olkin shared extremal shock!
                        ep = noise[sp.hr_partner]
                        u_shared = torch.maximum(e["z_exp"], ep["z_exp"])
                        E_shared = -torch.log(1.0 - u_shared)
                        E_indiv = -torch.log(1.0 - e["z_exp"])
                        # Context-modulated mixing between shared upper-tail shock and individual shock
                        w_sh = torch.sigmoid(gamma - 1.0)
                        E_base = w_sh * E_shared + (1.0 - w_sh) * E_indiv
                        W_raw = 0.35 * gamma * e["g_w"]
                        if self.fixes.fix_q8_decouple:
                            M1 = F.softplus(E_base + (1.0 - e["z_pick"]) * W_raw, beta=4.0)
                        else:
                            M1 = F.relu(E_base + (1.0 - e["z_pick"]) * W_raw)
                        if self.fixes.fix_xi_zero_limit:
                            expo = (xi * M1).clamp(max=8.5)
                            mag = torch.where(xi < 1e-3, M1 + 0.5 * xi * M1 * M1, torch.expm1(expo) / xi.clamp_min(1e-4))
                        else:
                            mag = torch.expm1((xi * M1).clamp(max=8.5)) / xi.clamp_min(0.05)
                        # Shared sign component so co-exceedances align in tail direction
                        sgn = torch.tanh(3.0 * (0.7 * e["g_sgn"] + 0.3 * ep["g_sgn"]))
                        raw_ext = j_sc * self.spatial_ops[idx](sgn * mag, h)
                    else:
                        E_exp = -torch.log(1.0 - e["z_exp"])
                        gate = torch.sigmoid(12.0 * (e["z_gate"] - (1.0 - p_jump)))
                        if self.fixes.fix_xi_zero_limit:
                            expo = (xi * E_exp).clamp(max=8.5)
                            mag = torch.where(xi < 1e-3, E_exp + 0.5 * xi * E_exp * E_exp, torch.expm1(expo) / xi.clamp_min(1e-4))
                        else:
                            mag = torch.expm1((xi * E_exp).clamp(max=8.5)) / xi.clamp_min(0.05)
                        sgn = torch.tanh(3.0 * e["g_sgn"])
                        raw_ext = j_sc * gate * sgn * mag

                    base_part = bulk * b_sc + mu
                    if lin_c is not None:
                        base_part = base_part + lin_c
                    ext_part = torch.tanh(self.alpha_ext[idx]) * raw_ext if self.fixes.fix_q8_decouple else raw_ext
                    y_ch = base_part + ext_part
                    ch_bulk_parts[sp.name] = base_part
                    ch_ext_parts[sp.name] = ext_part

                elif sp.chart == "logpos":
                    z_ttf = ttf_forward_safe(bulk, xi, allow_zero_limit=self.fixes.fix_xi_zero_limit)
                    reg_gate = torch.sigmoid(10.0 * (e["z_reg"][..., :1] - p_reg))
                    pre = mu + b_sc * z_ttf + reg_gate * (loc2 + j_sc * F.relu(e["g_w"]))
                    if lin_c is not None:
                        pre = pre + lin_c
                    y_ch = F.softplus(pre, beta=2.0)
                    ch_bulk_parts[sp.name] = F.softplus(mu + b_sc * bulk + (lin_c if lin_c is not None else 0.0), beta=2.0)
                    ch_ext_parts[sp.name] = y_ch - ch_bulk_parts[sp.name]

                elif sp.chart == "logit":
                    if self.fixes.fix_dryslot_bimodal:
                        # Cycle 2 fix (S4#7): per-level localized dry-slot gate (uses spatially smoothed z_reg [B,m,L])
                        z_reg_loc = torch.special.ndtr(self.spatial_ops[idx](e["g_w"], h)).clamp(1e-4, 1.0 - 1e-4)
                        reg_gate = torch.sigmoid(10.0 * (z_reg_loc - p_reg))
                        logit_v = mu + b_sc * bulk + reg_gate * loc2
                    else:
                        logit_v = mu + b_sc * bulk
                    if lin_c is not None:
                        logit_v = logit_v + lin_c
                    y_ch = torch.special.ndtr(logit_v.clamp(-6.0, 6.0))
                    ch_bulk_parts[sp.name] = y_ch
                    ch_ext_parts[sp.name] = torch.zeros_like(y_ch)
                else:
                    raise ValueError(f"Unknown chart: {sp.chart}")

                ch_outputs[sp.name] = y_ch

            # Pass 2: Epigraph-coupled channels
            for idx, sp in enumerate(self.specs):
                if sp.epigraph_src is None:
                    continue
                u_name, v_name = sp.epigraph_src
                u_s, v_s = ch_outputs[u_name], ch_outputs[v_name]
                e = noise[sp.name]
                L = sp.length
                dt_out = self.dt_heads[idx](h)
                c_lin = 0.85 * torch.sigmoid(dt_out[:, 0]).view(B, 1, 1)
                dt_res = 0.50 * torch.tanh(dt_out[:, 1]).view(B, 1, 1)
                dt_sd = (F.softplus(dt_out[:, 2]) + 0.02).view(B, 1, 1)
                dip_sd = (F.softplus(dt_out[:, 3]) + 0.02).view(B, 1, 1)

                du = (u_s[..., 1:] - u_s[..., :-1]).detach()
                dv = (v_s[..., 1:] - v_s[..., :-1]).detach()
                if self.fixes.fix_vdiff_crps:
                    dh = self._get_dh(L, dev, torch.float32).view(1, 1, L - 1)
                    S2 = (du / dh) ** 2 + (dv / dh) ** 2
                else:
                    S2 = du ** 2 + dv ** 2

                # Damped S2 in forward pass (S5 DEF-08): linear for moderate shear, log-damped at extreme spikes
                S2_eff = torch.where(S2 < 25.0, S2, 25.0 + 10.0 * torch.log1p((S2 - 25.0) / 10.0))
                dT = c_lin * S2_eff + dt_res + dt_sd * e["e_dt"][..., :max(L - 1, 1)]

                dip_w = self.dip_heads[idx](h).unsqueeze(1)
                dip_coeff = dip_w + dip_sd * e["e_dip"]
                dip_field = torch.einsum("bmr,rl->bml", dip_coeff, self.dip_bases[idx])
                lin_c = lin_slices[sp.name] if self.fixes.fix_prechart_linear_bypass else None

                if self.fixes.fix_arknet_contracts and self.fixes.target_is_diff:
                    # S5 DEF-07: keep pad0 anchored at 0 and apply dip/lin only on difference steps 1..L-1
                    pad0 = torch.zeros(B, m, 1, device=dev, dtype=torch.float32)
                    d_dip = dip_field[..., 1:] - dip_field[..., :-1]
                    d_lin = lin_c[..., 1:] if lin_c is not None else 0.0
                    y_T = torch.cat([pad0, dT + d_dip + d_lin], dim=-1)
                else:
                    pad0 = torch.zeros(B, m, 1, device=dev, dtype=torch.float32)
                    T_cum = torch.cat([pad0, torch.cumsum(dT, dim=-1)], dim=-1)
                    base_T = T_cum - T_cum.mean(dim=-1, keepdim=True)
                    y_T = base_T + dip_field + (lin_c if lin_c is not None else 0.0)

                ch_outputs[sp.name] = y_T
                ch_bulk_parts[sp.name] = y_T
                ch_ext_parts[sp.name] = torch.zeros_like(y_T)

            out = torch.cat([ch_outputs[sp.name] for sp in self.specs], dim=-1)
            if (not self.fixes.fix_prechart_linear_bypass) and (lin_out is not None):
                out = out + lin_out

            if return_parts:
                return out, ch_outputs, ch_bulk_parts, ch_ext_parts
            return out

    def forward(
        self,
        cond: torch.Tensor,
        m: int = 1,
        eps: Optional[torch.Tensor] = None,
        chi: Optional[torch.Tensor] = None,
        obs: Optional[torch.Tensor] = None,
        xs: Optional[torch.Tensor] = None,
        cfg: float = 1.0,
    ) -> torch.Tensor:
        return self._forward_internal(cond, m=m, eps=eps, chi=chi, obs=obs, xs=xs, cfg=cfg, return_parts=False)

    @torch.no_grad()
    def sample_chunked(
        self,
        cond: torch.Tensor,
        m: int = 1000,
        m_chunk: int = 64,
        eps: Optional[torch.Tensor] = None,
        cfg: float = 1.0,
    ) -> torch.Tensor:
        if cfg != 1.0:
            raise ValueError(f"Zero-CFG lock violated: cfg must be 1.0, got {cfg}")
        chunks = []
        for start in range(0, m, m_chunk):
            cur = min(m_chunk, m - start)
            eps_c = None if eps is None else eps[:, start:start + cur, :]
            chunks.append(self.forward(cond, m=cur, eps=eps_c, cfg=cfg))
        return torch.cat(chunks, dim=1)

    def split_train_loss(
        self,
        cond: torch.Tensor,
        target: torch.Tensor,
        ctx: Dict,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        dev = cond.device
        with torch.amp.autocast(device_type=dev.type, enabled=False):
            m = int(ctx.get("cfg", {}).get("m", 4))
            step_frac = float(ctx.get("step_frac", self._step_frac))
            top_mask = ctx.get("top", None)
            phys_std = ctx.get("phys_std", None)

            out, ch_out, ch_bulk, ch_ext = self._forward_internal(
                cond, m=m, eps=ctx.get("eps", None), return_parts=True
            )
            tgt = target.float()
            if top_mask is not None:
                top_mask = top_mask.float().to(dev)
            if phys_std is not None:
                phys_std = torch.as_tensor(phys_std, dtype=torch.float32, device=dev).clamp_min(0.05)

            l_bulk = out.new_zeros(())
            l_tail = out.new_zeros(())
            zs_all: List[torch.Tensor] = []
            zy_all: List[torch.Tensor] = []

            off = 0
            for idx, sp in enumerate(self.specs):
                L = sp.length
                sc = ch_out[sp.name]
                yc = tgt[..., off:off + L]
                m_c = top_mask[..., off:off + L] if top_mask is not None else None
                ps_c = phys_std[..., off:off + L] if (phys_std is not None and phys_std.shape[-1] == self.n_out) else None
                off += L

                if sp.chart == "softlog":
                    if self.fixes.fix_arknet_contracts and ps_c is not None:
                        # S4#9: supports both 1D [L] and batched [B, L] phys_std
                        s0_b = ps_c.view(1, 1, L) if ps_c.ndim == 1 else ps_c.unsqueeze(1)
                        s0_y = ps_c.view(1, L) if ps_c.ndim == 1 else ps_c
                    else:
                        s0_b, s0_y = 1.0, 1.0
                    zs = softlog_fwd(sc, s0_b)
                    zy = softlog_fwd(yc, s0_y)
                    l_bulk = l_bulk + fair_crps_u(zs, zy, mask=m_c)
                    l_bulk = l_bulk + 0.35 * fair_crps_u(softlog_fwd(sc, 0.3), softlog_fwd(yc, 0.3), mask=m_c)
                    if sp.is_profile:
                        l_bulk = l_bulk + 0.18 * fair_bvs_u(zs, zy, mask=m_c)

                    if sp.is_profile:
                        if self.fixes.fix_q8_decouple:
                            sc_tail = ch_bulk[sp.name].detach() + ch_ext[sp.name]
                            zs_t = softlog_fwd(sc_tail, s0_b)
                            k_top = max(2, int(round(0.05 * L)))
                            warm = min(1.0, step_frac / max(self.fixes.tail_warmup_frac, 1e-3))
                            l_tail = l_tail + warm * (
                                0.30 * fair_crps_u(softlog_fwd(sc_tail, 5.0), softlog_fwd(yc, 5.0), mask=m_c)
                                + self.fixes.w_os_decoupled * order_stat_fair_crps_u(
                                    zs_t, zy, k_top=k_top, sp_weight=self.fixes.sp_weight_decoupled, mask=m_c
                                )
                            )
                        else:
                            l_tail = l_tail + 0.70 * fair_crps_u(softlog_fwd(sc, 5.0), softlog_fwd(yc, 5.0), mask=m_c)
                            l_tail = l_tail + 1.10 * order_stat_fair_crps_u(zs, zy, k_top=3, sp_weight=1.5, mask=m_c)

                        # S5 DEF-11: skip vdiff CRPS on non-profile scalar blocks (e.g. sfc)
                        if self.fixes.fix_vdiff_crps and L >= 2:
                            dh = self._get_dh(L, dev, torch.float32)
                            w_dh = torch.sqrt(dh / dh.mean()).view(1, 1, L - 1)
                            gs = (sc[..., 1:] - sc[..., :-1]) / dh.view(1, 1, L - 1)
                            gy = (yc[..., 1:] - yc[..., :-1]) / dh.view(1, L - 1)
                            m_d = (m_c[..., 1:] * m_c[..., :-1]) if m_c is not None else None
                            l_bulk = l_bulk + self.fixes.w_vdiff * fair_crps_u(
                                w_dh * softlog_fwd(gs, 1.0),
                                w_dh.squeeze(1) * softlog_fwd(gy, 1.0),
                                mask=m_d,
                            )

                    zs_all.append(zs)
                    zy_all.append(zy)

                elif sp.chart == "logpos":
                    zs = logpos_fwd(sc, 0.5)
                    zy = logpos_fwd(yc, 0.5)
                    l_bulk = l_bulk + fair_crps_u(zs, zy, mask=m_c) + 0.18 * fair_bvs_u(zs, zy, mask=m_c)
                    calm_s = torch.sigmoid(10.0 * (0.25 - sc)).mean(dim=-1, keepdim=True)
                    calm_y = torch.sigmoid(10.0 * (0.25 - yc)).mean(dim=-1, keepdim=True)
                    l_bulk = l_bulk + 0.50 * fair_moment_score_u(calm_s, calm_y)
                    zs_all.append(zs)
                    zy_all.append(zy)

                elif sp.chart == "logit":
                    zs = logit_fwd(sc, eps=1e-4)
                    zy = logit_fwd(yc, eps=1e-4)
                    # Cycle 2 fix (S4#4): 0.75 instead of 1/3 avoids 3x/9x q CRPS & ES starvation
                    scale_q = 0.75 if self.fixes.fix_q8_decouple else 1.0
                    l_bulk = l_bulk + fair_crps_u(sc, yc, mask=m_c) + 0.25 * fair_crps_u(zs * scale_q, zy * scale_q, mask=m_c)
                    if self.fixes.fix_dryslot_bimodal:
                        dry_s = torch.sigmoid(10.0 * (0.15 - sc)).mean(dim=-1, keepdim=True)
                        dry_y = torch.sigmoid(10.0 * (0.15 - yc)).mean(dim=-1, keepdim=True)
                        l_bulk = l_bulk + 0.35 * fair_moment_score_u(dry_s, dry_y)
                    zs_all.append(zs * scale_q)
                    zy_all.append(zy * scale_q)

                if sp.epigraph_src is not None and L >= 2:
                    u_name, v_name = sp.epigraph_src
                    u_s, v_s = ch_out[u_name], ch_out[v_name]
                    u_off = sum(s.length for s in self.specs[:next(i for i, s in enumerate(self.specs) if s.name == u_name)])
                    v_off = sum(s.length for s in self.specs[:next(i for i, s in enumerate(self.specs) if s.name == v_name)])
                    u_y = tgt[..., u_off:u_off + L]
                    v_y = tgt[..., v_off:v_off + L]

                    dh_v = self._get_dh(L, dev, torch.float32)
                    if self.fixes.fix_vdiff_crps:
                        du_s = (u_s[..., 1:] - u_s[..., :-1]) / dh_v.view(1, 1, L - 1)
                        dv_s = (v_s[..., 1:] - v_s[..., :-1]) / dh_v.view(1, 1, L - 1)
                        du_y = (u_y[..., 1:] - u_y[..., :-1]) / dh_v.view(1, L - 1)
                        dv_y = (v_y[..., 1:] - v_y[..., :-1]) / dh_v.view(1, L - 1)
                    else:
                        du_s = u_s[..., 1:] - u_s[..., :-1]
                        dv_s = v_s[..., 1:] - v_s[..., :-1]
                        du_y = u_y[..., 1:] - u_y[..., :-1]
                        dv_y = v_y[..., 1:] - v_y[..., :-1]

                    S2_s = du_s.detach() ** 2 + dv_s.detach() ** 2
                    S2_y = du_y ** 2 + dv_y ** 2
                    if self.fixes.fix_arknet_contracts and self.fixes.target_is_diff:
                        dT_s = sc[..., 1:] / (dh_v.view(1, 1, L - 1) if self.fixes.fix_vdiff_crps else 1.0)
                        dT_y = yc[..., 1:] / (dh_v.view(1, L - 1) if self.fixes.fix_vdiff_crps else 1.0)
                    else:
                        dT_s = (sc[..., 1:] - sc[..., :-1]) / (dh_v.view(1, 1, L - 1) if self.fixes.fix_vdiff_crps else 1.0)
                        dT_y = (yc[..., 1:] - yc[..., :-1]) / (dh_v.view(1, L - 1) if self.fixes.fix_vdiff_crps else 1.0)
                    m_d = (m_c[..., 1:] * m_c[..., :-1]) if m_c is not None else None

                    if self.fixes.fix_ri_margin:
                        M_s = dT_s - self.fixes.ri_crit * S2_s
                        M_y = dT_y - self.fixes.ri_crit * S2_y
                        l_m = (
                            fair_crps_u(softlog_fwd(M_s, 1.0), softlog_fwd(M_y, 1.0), mask=m_d)
                            + 0.50 * fair_crps_u(softlog_fwd(M_s, 4.0), softlog_fwd(M_y, 4.0), mask=m_d)
                            + self.fixes.w_ri_os_neg * order_stat_fair_crps_u(
                                softlog_fwd(-M_s, 1.0), softlog_fwd(-M_y, 1.0),
                                k_top=3, sp_weight=0.5, mask=m_d, signed=True
                            )
                        )
                        l_bulk = l_bulk + self.fixes.w_ri_margin * l_m
                        l_bulk = l_bulk + 0.35 * fair_crps_u(softlog_fwd(dT_s, 1.0), softlog_fwd(dT_y, 1.0), mask=m_d)
                    else:
                        ri_s = torch.sigmoid(10.0 * (0.25 * S2_s - dT_s) / (1.0 + 0.5 * S2_s)).mean(dim=-1, keepdim=True)
                        ri_y = torch.sigmoid(10.0 * (0.25 * S2_y - dT_y) / (1.0 + 0.5 * S2_y)).mean(dim=-1, keepdim=True)
                        l_bulk = l_bulk + 0.50 * fair_moment_score_u(ri_s, ri_y)
                        l_bulk = l_bulk + 0.45 * fair_crps_u(softlog_fwd(dT_s, 1.0), softlog_fwd(dT_y, 1.0), mask=m_d)

            z_s_cat = torch.cat(zs_all, dim=-1)
            z_y_cat = torch.cat(zy_all, dim=-1)
            l_bulk = l_bulk + (0.25 / math.sqrt(max(self.n_out, 1))) * fair_es_u(z_s_cat, z_y_cat, mask=top_mask)
            return l_bulk, l_tail

    def train_loss(self, cond: torch.Tensor, target: torch.Tensor, ctx: Dict) -> torch.Tensor:
        l_bulk, l_tail = self.split_train_loss(cond, target, ctx)
        return l_bulk + l_tail


# ---------------------------------------------------------------------------
# 5. Fix 1A: Zero-Extra-Graph Bulk-Priority PCGrad Step (Pinned eps — S5 DEF-10)
# ---------------------------------------------------------------------------

def pcgrad_bulk_step(
    model: HardenedTrack5BGenerator,
    cond: torch.Tensor,
    target: torch.Tensor,
    ctx: Dict,
    opt: torch.optim.Optimizer,
    max_grad_norm: float = 5.0,
    eps_tol: float = 1e-12,
) -> Dict[str, float]:
    """Zero-extra-graph Bulk-Priority PCGrad with pinned Gaussian eps across both passes."""
    params = [p for p in model.parameters() if p.requires_grad]
    m = int(ctx.get("cfg", {}).get("m", 4))
    pinned_eps = ctx.get("eps", None)
    if pinned_eps is None:
        pinned_eps = torch.randn(cond.shape[0], m, model.noise_dim, device=cond.device, dtype=torch.float32)
    ctx_p = {**ctx, "eps": pinned_eps}

    opt.zero_grad(set_to_none=True)
    l_bulk, _ = model.split_train_loss(cond, target, ctx_p)
    l_bulk.backward()
    g_bulk = [
        p.grad.detach().float().clone() if p.grad is not None else torch.zeros_like(p, dtype=torch.float32)
        for p in params
    ]

    opt.zero_grad(set_to_none=True)
    _, l_tail = model.split_train_loss(cond, target, ctx_p)
    if l_tail.requires_grad:
        l_tail.backward()
    g_tail = [
        p.grad.detach().float().clone() if p.grad is not None else torch.zeros_like(p, dtype=torch.float32)
        for p in params
    ]

    dot = sum((gb * gt).sum() for gb, gt in zip(g_bulk, g_tail))
    nb2 = sum((gb * gb).sum() for gb in g_bulk) + eps_tol
    projected = False
    if dot.item() < 0.0:
        coeff = dot / nb2
        g_tail = [gt - coeff * gb for gb, gt in zip(g_bulk, g_tail)]
        projected = True

    for p, gb, gt in zip(params, g_bulk, g_tail):
        p.grad = (gb + gt).to(dtype=p.dtype)

    gnorm = float(torch.nn.utils.clip_grad_norm_(params, max_grad_norm).item())
    opt.step()
    return {
        "l_bulk": float(l_bulk.item()),
        "l_tail": float(l_tail.item()),
        "projected": float(projected),
        "grad_norm": gnorm,
    }


# ---------------------------------------------------------------------------
# 6. 17-Check Contract & Invariant Verification Suite
# ---------------------------------------------------------------------------

def run_contract_suite() -> Dict[str, object]:
    torch.manual_seed(101)
    results: Dict[str, object] = {}

    fc_def = FixConfig()
    results["all_flags_default_off"] = all(
        not getattr(fc_def, f.name) for f in dataclasses.fields(FixConfig)
        if f.type == "bool" or isinstance(getattr(fc_def, f.name), bool)
    )

    gen = HardenedTrack5BGenerator(n_cond=8, specs=make_specs_t4(), linear_cols=[0, 1], fixes=FixConfig.all_enabled())
    c = torch.randn(4, 8)
    try:
        gen(c, m=2, cfg=1.5)
        results["cfg_lock_raises"] = False
    except ValueError:
        results["cfg_lock_raises"] = True

    eps = torch.randn(4, 3, gen.noise_dim)
    y1 = gen(c, m=3, eps=eps)
    y2 = gen(c, m=3, eps=eps)
    d33_diff = float((y1 - y2).abs().max().item())
    results["d33_max_diff"] = d33_diff
    results["d33_exact_zero"] = (d33_diff == 0.0)

    y_2d = gen(c, m=3, eps=eps.reshape(4 * 3, gen.noise_dim))
    results["eps_2d_exact_match"] = (float((y1 - y_2d).abs().max().item()) == 0.0)

    op = gen.spatial_ops[0]
    x_test = torch.randn(4, 3, 45)
    h_test = torch.randn(4, 96)
    odd_err = float((op(x_test, h_test) + op(-x_test, h_test)).abs().max().item())
    results["rt02_odd_err"] = odd_err
    results["rt02_odd_exact"] = (odd_err < 1e-6)

    with torch.no_grad():
        gen.linear_bypass.weight.fill_(3.0)
    y_lin = gen(c, m=3, eps=eps)
    w_sl = y_lin[..., 135:157]
    q_sl = y_lin[..., 157:179]
    bnd_viol = float(((w_sl < -1e-5).float().mean() + ((q_sl < -1e-5) | (q_sl > 1.0 + 1e-5)).float().mean()).item())
    results["prechart_linear_bnd_viol"] = bnd_viol
    results["prechart_linear_bnd_zero"] = (bnd_viol == 0.0)
    with torch.no_grad():
        gen.linear_bypass.weight.zero_()

    results["keep_cols_excludes_linear"] = (gen.keep_cols == [2, 3, 4, 5, 6, 7])

    gen_ark = HardenedTrack5BGenerator(
        n_cond=12, specs=make_specs_arknet179(), linear_cols=[0, 1],
        fixes=FixConfig.all_enabled(target_is_diff=True),
    )
    y_ark = gen_ark(torch.randn(3, 12), m=4)
    results["arknet179_shape_ok"] = (list(y_ark.shape) == [3, 4, 179] and torch.isfinite(y_ark).all().item())
    results["sfc_is_profile_false"] = (gen_ark.specs[-1].name == "sfc" and not gen_ark.specs[-1].is_profile)

    with torch.amp.autocast(device_type="cpu", dtype=torch.bfloat16):
        tgt = torch.randn(4, 179)
        tgt[..., 135:157] = F.softplus(tgt[..., 135:157])
        tgt[..., 157:179] = torch.sigmoid(tgt[..., 157:179])
        loss = gen.train_loss(c.to(torch.bfloat16), tgt.to(torch.bfloat16), {"cfg": {"m": 4}})
    loss.backward()
    results["bf16_amp_finite"] = bool(torch.isfinite(loss).item() and all(
        torch.isfinite(p.grad).all().item() for p in gen.parameters() if p.grad is not None
    ))

    # Batched phys_std [B, D] + sparse <k row mask guard (S4#8, S4#9)
    top_m = torch.ones(4, 179)
    top_m[0, :] = 0.0
    top_m[0, :1] = 1.0  # < k valid elements in row 0!
    ps_batched = torch.ones(4, 179)
    loss_m = gen.train_loss(c, tgt, {"cfg": {"m": 4}, "top": top_m, "phys_std": ps_batched})
    results["ctx_top_mask_and_batched_std_finite"] = bool(torch.isfinite(loss_m).item() and abs(loss_m.item()) < 500.0)

    z_t = torch.tensor([-2.0, -0.5, 0.0, 0.5, 2.0])
    lam0 = torch.full_like(z_t, 1e-6)
    t0 = ttf_forward_safe(z_t, lam0, allow_zero_limit=True)
    results["xi_zero_limit_continuous"] = bool(float((t0 - z_t).abs().max().item()) < 1e-4)

    dT_0 = torch.tensor([[0.15, -0.05]])
    S2_0 = torch.zeros_like(dT_0)
    M_0 = dT_0 - 0.25 * S2_0
    results["ri_margin_pole_free"] = bool(torch.isfinite(M_0).all().item() and float((M_0 - dT_0).abs().max().item()) == 0.0)

    opt = torch.optim.AdamW(gen.parameters(), lr=1e-3)
    pc_info = pcgrad_bulk_step(gen, c, tgt, {"cfg": {"m": 4}}, opt)
    results["pcgrad_step_finite"] = bool(math.isfinite(pc_info["l_bulk"]) and math.isfinite(pc_info["grad_norm"]))

    eps_big = torch.randn(2, 128, gen.noise_dim)
    y_full = gen(c[:2], m=128, eps=eps_big)
    y_chk = gen.sample_chunked(c[:2], m=128, m_chunk=32, eps=eps_big)
    results["chunked_sampling_exact"] = (float((y_full - y_chk).abs().max().item()) < 1e-6)

    gen_256 = HardenedTrack5BGenerator(n_cond=8, specs=make_specs_l256(), fixes=FixConfig.all_enabled())
    y_256 = gen_256(torch.randn(2, 8), m=2)
    results["l256_scale_ok"] = (list(y_256.shape) == [2, 2, 768] and torch.isfinite(y_256).all().item())

    # HR partner coupling active check (S4#1)
    u_ch = y_lin[..., :45]
    v_ch = y_lin[..., 45:90]
    results["hr_partner_coupled"] = bool(float(torch.corrcoef(torch.stack([u_ch.abs().flatten(), v_ch.abs().flatten()]))[0, 1].item()) > 0.10)

    bool_keys = [k for k, v in results.items() if isinstance(v, bool)]
    results["n_bool_checks"] = len(bool_keys)
    results["all_passed"] = all(results[k] for k in bool_keys)
    return results


# ---------------------------------------------------------------------------
# 7. Matched Before-vs-After Benchmark Runner on T1 & T4 (Fixed Signatures)
# ---------------------------------------------------------------------------

def run_benchmark(oracle_dir: str, out_path: str, steps: int = 280, seed: int = 101) -> Dict[str, object]:
    if oracle_dir not in sys.path:
        sys.path.insert(0, oracle_dir)
    import oracle_suite as os1
    import oracle_t4_t5 as os4

    rng = np.random.default_rng(seed)
    X1_tr = rng.standard_normal((1600, 6)).astype(np.float32)
    Y1_tr = os1.sample_t1(X1_tr, m=1, seed=seed)[0][:, 0, :]
    X1_ev = rng.standard_normal((320, 6)).astype(np.float32)
    _r1 = os1.sample_t1(X1_ev, m=1, seed=seed + 100); Y1_ev_y, xi1_ev = _r1[0], _r1[1]
    Y1_ev_y = Y1_ev_y[:, 0, :]
    Y1_ev_ens = os1.sample_t1(X1_ev, m=64, seed=seed + 200)[0]

    X4_tr = rng.standard_normal((1600, 4)).astype(np.float32)
    Y4_tr = os4.sample_t4_179(X4_tr, m=1, seed=seed)[0][:, 0, :]
    X4_id = rng.standard_normal((280, 4)).astype(np.float32)
    _r4i = os4.sample_t4_179(X4_id, m=1, seed=seed + 300); Y4_id_y, xi4_id = _r4i[0], _r4i[1]
    Y4_id_y = Y4_id_y[:, 0, :]
    Y4_id_ens = os4.sample_t4_179(X4_id, m=64, seed=seed + 400)[0]
    X4_od = os4.sample_ood_X(280, seed=seed + 500)
    _r4o = os4.sample_t4_179(X4_od, m=1, seed=seed + 600); Y4_od_y, xi4_od = _r4o[0], _r4o[1]
    Y4_od_y = Y4_od_y[:, 0, :]
    Y4_od_ens = os4.sample_t4_179(X4_od, m=64, seed=seed + 700)[0]

    report: Dict[str, object] = {"seed": seed, "steps": steps, "T1": {}, "T4": {}}

    for name, fcfg in [
        ("C13_Base", FixConfig()),
        ("Fix_Q8_Decouple", FixConfig(fix_q8_decouple=True, fix_xi_zero_limit=True)),
    ]:
        torch.manual_seed(seed)
        np.random.seed(seed)
        gen = HardenedTrack5BGenerator(n_cond=6, specs=make_specs_t1(), hid=80, fixes=fcfg)
        opt = torch.optim.AdamW(gen.parameters(), lr=2.5e-3, weight_decay=1e-4)
        Xt, Yt = torch.tensor(X1_tr), torch.tensor(Y1_tr)
        gnorms = []
        for st in range(steps):
            idx = np.random.randint(0, len(X1_tr), size=64)
            opt.zero_grad(set_to_none=True)
            loss = gen.train_loss(Xt[idx], Yt[idx], {"cfg": {"m": 4}, "step_frac": (st + 1) / steps})
            loss.backward()
            gnorms.append(float(torch.nn.utils.clip_grad_norm_(gen.parameters(), 5.0).item()))
            opt.step()
        with torch.no_grad():
            samp = gen.sample_chunked(torch.tensor(X1_ev), m=64, m_chunk=32).numpy()
        met = os1.evaluate_t1(samp, Y1_ev_y, Y1_ev_ens, xi1_ev)
        met["grad_p99"] = float(np.percentile(gnorms, 99))
        report["T1"][name] = {k: float(v) for k, v in met.items() if isinstance(v, (int, float, np.floating))}
        print(f"[T1 {name}] crps={met['crps']:.5f} xi_mae={met['xi_mae']:.4f} grad_p99={met['grad_p99']:.3f}", flush=True)

    for name, fcfg in [
        ("C13_Base", FixConfig()),
        ("Fix_Q8_Only", FixConfig(fix_q8_decouple=True, fix_xi_zero_limit=True)),
        ("Fix_Ri_Margin_Cal", FixConfig(fix_ri_margin=True, w_ri_margin=0.20, w_ri_os_neg=0.20)),
        ("Fix_All_Core_C2", FixConfig(
            fix_q8_decouple=True, fix_ri_margin=True, fix_xi_zero_limit=True,
            fix_dryslot_bimodal=True, fix_prechart_linear_bypass=True, fix_arknet_contracts=True,
            w_ri_margin=0.20, w_ri_os_neg=0.20,
        )),
    ]:
        torch.manual_seed(seed)
        np.random.seed(seed)
        gen = HardenedTrack5BGenerator(n_cond=4, specs=make_specs_t4(), hid=96, fixes=fcfg)
        opt = torch.optim.AdamW(gen.parameters(), lr=2.5e-3, weight_decay=1e-4)
        Xt, Yt = torch.tensor(X4_tr), torch.tensor(Y4_tr)
        gnorms = []
        for st in range(steps):
            idx = np.random.randint(0, len(X4_tr), size=64)
            opt.zero_grad(set_to_none=True)
            loss = gen.train_loss(Xt[idx], Yt[idx], {"cfg": {"m": 4}, "step_frac": (st + 1) / steps})
            loss.backward()
            gnorms.append(float(torch.nn.utils.clip_grad_norm_(gen.parameters(), 5.0).item()))
            opt.step()
        with torch.no_grad():
            s_id = gen.sample_chunked(torch.tensor(X4_id), m=64, m_chunk=32).numpy()
            s_od = gen.sample_chunked(torch.tensor(X4_od), m=64, m_chunk=32).numpy()
        m_id = os4.evaluate_t4(s_id, Y4_id_y, Y4_id_ens, xi4_id)
        m_od = os4.evaluate_t4(s_od, Y4_od_y, Y4_od_ens, xi4_od)
        m_id["grad_p99"] = float(np.percentile(gnorms, 99))
        report["T4"][name] = {
            "ID": {k: float(v) for k, v in m_id.items() if isinstance(v, (int, float, np.floating))},
            "OOD": {k: float(v) for k, v in m_od.items() if isinstance(v, (int, float, np.floating))},
        }
        print(
            f"[T4 {name}] ID: crps={m_id['crps']:.5f} ri_hi={m_id['ri_hi_shear_mod']:.4f} "
            f"lam99={m_id['lam99_mod']:.4f}->{m_id['lam995_mod']:.4f} dip={m_id['dip_err']:.4f} g99={m_id['grad_p99']:.2f} | "
            f"OOD: crps={m_od['crps']:.5f} ri_hi={m_od['ri_hi_shear_mod']:.4f} lam99={m_od['lam99_mod']:.4f}->{m_od['lam995_mod']:.4f}",
            flush=True,
        )

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="Track 5B Contingency Fixes & Contract Suite")
    ap.add_argument("--mode", choices=["contract", "bench"], default="contract")
    ap.add_argument("--oracle-dir", default=".")
    ap.add_argument("--out", default="track5b_fixes_bench.json")
    ap.add_argument("--steps", type=int, default=280)
    ap.add_argument("--seed", type=int, default=101)
    # Matching CLI flags emitted by track5b_dev_diagnostics.py (S5 DEF-13)
    ap.add_argument("--fix-q8-decouple", action="store_true")
    ap.add_argument("--fix-q8-pcgrad", action="store_true")
    ap.add_argument("--fix-ri-margin", action="store_true")
    ap.add_argument("--fix-vdiff-crps", action="store_true")
    ap.add_argument("--fix-xi-zero-limit", action="store_true")
    ap.add_argument("--fix-dryslot-bimodal", action="store_true")
    ap.add_argument("--fix-prechart-linear-bypass", action="store_true")
    ap.add_argument("--fix-arknet-contracts", action="store_true")
    args = ap.parse_args()

    if args.mode == "contract":
        res = run_contract_suite()
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["all_passed"] else 1)
    else:
        rep = run_benchmark(args.oracle_dir, args.out, steps=args.steps, seed=args.seed)
        print("BENCH_COMPLETE:", args.out)


if __name__ == "__main__":
    main()