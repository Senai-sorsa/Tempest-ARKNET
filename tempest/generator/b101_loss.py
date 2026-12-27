"""B1-01 joint loss, added to the shipped loss when b101_weight > 0:

    b101_weight * [ w_alpha0 fES_1 / sqrt(D) + w_tf fES_1(T_6dof) + w_gvs fGVS_lin(p = 0.5, up to 16 lags) + w_csig CSig-MMD^2 ]

All pair terms are fair (M - 1), so none of them rewards a wrong spread for a small ensemble. Everything runs in fp32 with autocast off."""
import math

import numpy as np
import torch

from tempest.physics.constants import G0, R_D
from tempest.physics.spine_hydro_ashl import log_mean_t_torch_dw
from tempest.profiles.to_heights import HEIGHTS, PROFILE

V_ASC, V_SFC, H_S = 450.0, 7.0, 8000.0     # m/s boost speed; m/s descent rate at the ground (the brief names it without a value); m scale height
KO_SIGMA = 2.0


def fes1(x, y, eps=1e-12):
    """Fair energy score, exponent 1. x (B, M, D), y (B, D)."""
    M = x.shape[1]
    norm = lambda a: torch.sqrt((a * a).sum(-1) + eps)
    i, j = torch.triu_indices(M, M, 1, device=x.device)
    return (norm(x - y[:, None]).mean(1) - norm(x[:, i] - x[:, j]).mean(1) / 2).mean()


def t_6dof(u, v, T, p0, z):
    """u, v (m/s), T (K) (..., H) at heights z (m), p0 (...,) surface pressure (Pa) -> (..., 3): radial wind drift over ascent and descent (m),
    largest bending proxy q * alpha between 8 and 16 km (kPa deg), density integral of the drag loss (kg m-2)."""
    dz = torch.diff(z)
    T = T.clamp(150.0, 350.0)
    tl = log_mean_t_torch_dw(T[..., :-1], T[..., 1:])
    first = z[:1] / T[..., :1]
    lnp = torch.log(p0)[..., None] - G0 / R_D * torch.cat([first, first + (dz / tl).cumsum(-1)], -1)
    rho = torch.exp(lnp) / (R_D * T)
    mid = lambda a: 0.5 * (a[..., 1:] + a[..., :-1])
    rm_ = mid(rho)
    dt = dz / V_ASC + dz / V_SFC * torch.sqrt(rm_ / rho[..., :1])
    drift = torch.sqrt((mid(u) * dt).sum(-1) ** 2 + (mid(v) * dt).sum(-1) ** 2 + 1e-6)
    zm = mid(z)
    on = (zm >= 8000) & (zm <= 16000)
    du = torch.sqrt(torch.diff(u) ** 2 + torch.diff(v) ** 2 + 1e-8)[..., on]
    bend = (0.5 * rm_[..., on] * V_ASC ** 2 / 1000 * torch.rad2deg(torch.atan(du / V_ASC))).amax(-1)
    return torch.stack([drift, bend, (rm_ * torch.exp(-zm / H_S) * dz).sum(-1)], -1)


def gvs_edges(n_v, n_h, k_lags=16, cross=True):
    """Band graph with O(M |E|) cost: up to k log-spaced vertical lags inside each variable (rounded to levels, repeats dropped; weight 1 / lag) and
    the pairs of variables on one level (weight 1). -> (i, j, w) into the flat (n_v * n_h) profile."""
    lags = sorted({int(round(x)) for x in np.geomspace(1, max(n_h - 1, 1), k_lags)})
    lags = [k for k in lags if 0 < k < n_h]
    e = [(a * n_h + h, a * n_h + h + k, 1.0 / k) for a in range(n_v) for k in lags for h in range(n_h - k)]
    if cross:
        e += [(a * n_h + h, b * n_h + h, 1.0) for a in range(n_v) for b in range(a + 1, n_v) for h in range(n_h)]
    i, j, w = zip(*e)
    return np.array(i), np.array(j), np.array(w)


def fgvs_lin(x, y, i, j, w, p=0.5):
    """x (B, M, D), y (B, D). Mean over edges of w [(gbar - g_y)^2 - s_g^2 / M], g = ((a - b)^2 + 1e-6)^(p/2): the U-statistic over member pairs
    written with mean and variance, so its cost is linear in M."""
    M = x.shape[1]
    g = lambda a: ((a[..., i] - a[..., j]) ** 2 + 1e-6) ** (p / 2)
    gx, gy = g(x), g(y)
    return (w * ((gx.mean(1) - gy) ** 2 - gx.var(1, unbiased=True) / M)).mean()


def fGVS_lin_k16(ens, obs, p=0.5, k_lags=16):
    """ens (B, M, H), obs (B, H): one variable."""
    i, j, w = (torch.as_tensor(a, device=ens.device) for a in gvs_edges(1, ens.shape[-1], k_lags, cross=False))
    return fgvs_lin(ens, obs, i, j, w.to(ens.dtype), p)


def sig_kernel(X, Y, sigma=KO_SIGMA):
    """Signature kernel of the RBF-lifted paths X, Y (N, L, C), by the first-order Goursat scheme: (N,). One cumulative sum per row."""
    d2 = (X * X).sum(-1)[:, :, None] + (Y * Y).sum(-1)[:, None] - 2 * torch.bmm(X, Y.transpose(1, 2))
    G = torch.exp(-d2.clamp_min(0) / (2 * sigma ** 2))
    D = torch.diff(torch.diff(G, dim=1), dim=2)                      # (N, L - 1, L - 1)
    K = torch.ones(len(X), D.shape[2] + 1, dtype=X.dtype, device=X.device)
    for r in range(D.shape[1]):                                      # K[r+1, c+1] - K[r+1, c] = K[r, c+1] - K[r, c] + D K[r, c]
        inc = K[:, 1:] - K[:, :-1] + D[:, r] * K[:, :-1]
        K = torch.cat([torch.ones_like(K[:, :1]), 1 + inc.cumsum(-1)], -1)
    return K[:, -1]


def _windows(x, W, L_w):
    """x (..., L, C) -> (..., W, L_w, C), starts spread evenly over the path."""
    L = x.shape[-2]
    if L < L_w:
        raise ValueError(f"path of {L} points, window {L_w}")
    st = np.round(np.linspace(0, L - L_w, W)).astype(int)
    return torch.stack([x[..., s:s + L_w, :] for s in st], -3)


def csig_mmd2(ens, obs, W=4, L_w=11, clip=False):
    """ens (B, M, L, C), obs (B, L, C) -> mean over cases and windows of E_{m != m'} k + 1 - 2 E k(X, y), k the cosine-normalised signature kernel.
    clip=True holds each window's value in [0, 2]: the reported number. The training loss keeps clip=False: the clipped form is biased and has no
    gradient where the members already fit."""
    with torch.autocast(ens.device.type, enabled=False):
        ens, obs = (a if a.dtype == torch.float64 else a.float() for a in (ens, obs))
        B, M, _, C = ens.shape
        X, Y = _windows(ens, W, L_w), _windows(obs, W, L_w)          # (B, M, W, L_w, C), (B, W, L_w, C)
        i, j = torch.triu_indices(M, M, 1, device=ens.device)
        f = lambda a: a.reshape(-1, L_w, C)
        Ye = Y[:, None].expand(B, M, W, L_w, C)
        sx, sy = sig_kernel(f(X), f(X)).view(B, M, W), sig_kernel(f(Y), f(Y)).view(B, W)
        xx = sig_kernel(f(X[:, i]), f(X[:, j])).view(B, len(i), W)
        xy = sig_kernel(f(X), f(Ye)).view(B, M, W)
        nz = lambda k, a, b: (k / torch.sqrt(a.clamp_min(0) * b.clamp_min(0) + 1e-12)).clamp(-1, 1)
        val = nz(xx, sx[:, i], sx[:, j]).mean(1) + 1 - 2 * nz(xy, sx, sy[:, None]).mean(1)
        return (val.clamp(0, 2) if clip else val).mean()


def ko_cosine_norm_csig_mmd_fp32(ens, obs, W=None, L_w=None):
    """ens (B, M, L), obs (B, L), one channel; height joins as second channel. The reported number, in [0, 2]."""
    L = ens.shape[-1]
    W, L_w = W or (8 if L >= 256 else 4), L_w or (32 if L >= 256 else min(11, L))
    h = torch.linspace(0, 1, L, device=ens.device, dtype=ens.dtype)
    return csig_mmd2(torch.stack([ens, h.expand_as(ens)], -1), torch.stack([obs, h.expand_as(obs)], -1), W, L_w, clip=True)


def make_b101(cfg, tref, norm, device):
    """-> fn(samples, t, s, y) for s25_losses.make_terms (samples, t normalised steps; s, y standardised profiles)."""
    n_h, n_v = len(HEIGHTS), len(PROFILE)
    n_prof = n_h * n_v
    iu, iv, iT = (PROFILE.index(k) for k in ("u", "v", "T"))
    w, wa, wt, wg, wc = (float(cfg[k]) for k in ("b101_weight", "w_alpha0", "w_tf", "w_gvs", "w_csig"))
    rows = int(cfg["b101_csig_rows"])
    if min(w, wa, wt, wg, wc) < 0 or rows < 1:
        raise ValueError("B1-01 weights must be >= 0 and b101_csig_rows >= 1")
    if int(cfg["m"]) < 2:
        raise ValueError("B1-01 needs m >= 2 members in the loss")
    tref = torch.as_tensor(np.asarray(tref), dtype=torch.float32)
    if tref.shape[1] < n_prof + 2:
        raise ValueError("B1-01 needs the surface pressure (Pa) as the second target after the profile")
    # train.py learns sp as the departure from the standard pressure of the grid elevation, and a loss term does not see the elevation. Sea-level
    # pressure is added back for sample and truth alike: density is then off by one factor per row (the same on both sides), so the score stays proper.
    sp0 = 101325.0 if float(tref[:, n_prof + 1].median().abs()) < 2e4 else 0.0
    tm, ts = norm["tm"].to(device).float(), norm["ts"].to(device).float()
    z = torch.tensor(np.asarray(HEIGHTS, float), dtype=torch.float32, device=device)

    def flight(raw, zz):
        lev = raw[..., :n_prof].unflatten(-1, (n_v, n_h)).cumsum(-1)
        return t_6dof(lev[..., iu, :], lev[..., iv, :], lev[..., iT, :], (raw[..., n_prof + 1] + sp0).clamp(3e4, 1.2e5), zz)

    sd = flight(tref, z.cpu()).std(0).clamp_min(1e-3).to(device)
    ei, ej, ew = (torch.as_tensor(a, device=device) for a in gvs_edges(n_v, n_h, int(cfg["gvs_k"])))
    ew = ew.float()
    ht = (z / z[-1])[:, None]

    def path(a):
        q = a[..., :n_prof].unflatten(-1, (n_v, n_h)).transpose(-1, -2)
        return torch.cat([q, ht.expand(*q.shape[:-1], 1)], -1)

    def term(samples, t, s, y):
        with torch.autocast(samples.device.type, enabled=False):
            samples, t, s, y = samples.float(), t.float(), s.float(), y.float()
            out = 0.0
            if wa:
                out = out + wa * fes1(s, y) / math.sqrt(s.shape[-1])
            if wt:
                out = out + wt * fes1(flight(samples * ts + tm, z) / sd, flight(t * ts + tm, z) / sd)
            if wg:
                out = out + wg * fgvs_lin(s, y, ei, ej, ew)
            if wc:                                               # rows of a batch are in random order: the first ones are a random subset
                out = out + wc * csig_mmd2(path(s[:rows]), path(y[:rows]))
            return w * out
    return term
