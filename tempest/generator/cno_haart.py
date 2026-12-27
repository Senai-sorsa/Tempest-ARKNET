"""B2-01, arch `cno_unet_1d_haart`: an EDM-style denoiser on the standardised 44-level profiles.

Net: 1-D U-Net at L, L/2, L/4, L/8 (L = 44 padded to 48). Every activation runs at twice the grid between 12-tap Hamming-sinc filters (CNO), and the same
filters change the resolution, which keeps aliasing between levels small. GroupNorm without weights; the conditions enter as scale and shift per block.
Noise: an Ornstein-Uhlenbeck column (2.5 km) in place of white noise, whose two finest orthonormal Haar bands are bounded Student-t draws (nu 3.75).
Sampler: Heun, 20 levels, rho = -10, no churn: 39 network calls. There is no classifier-free guidance: `cfg` other than 1.0 is refused, because guidance
narrows the ensemble."""
import math

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torch.utils.checkpoint import checkpoint

from tempest.generator.film_sa07 import HeteroFiLM1D, RiShear
from tempest.generator.s25_models import N_H, N_PROF, N_V, Space, Tables, _ac, tau_embed
from tempest.profiles.to_heights import HEIGHTS

DEFAULTS = dict(base_ch=128, cfg=1.0, sampler="heun", sampler_steps=20, sigma_max=341.565, sigma_min=0.002, rho=-10.0, nu=3.75, max_mult=20.0, cap=25.0,
                lz=2500.0, p_mean=-0.4, p_std=1.4, p_uniform=0.2, score_weight=0.0, score_rows=256, score_steps=3, grad_ckpt=False)


def check_cfg(v):
    if float(v) != 1.0:
        raise ValueError(f"cfg = {v}: guidance is locked at 1.0 (it narrows the ensemble)")
    return 1.0


def sinc12(cutoff):
    """12-tap Hamming-windowed sinc, cutoff in cycles per sample, unit sum."""
    n = torch.arange(12, dtype=torch.float64) - 5.5
    h = 2 * cutoff * torch.sinc(2 * cutoff * n) * (0.54 + 0.46 * torch.cos(2 * math.pi * n / 12))
    return (h / h.sum()).float()


class Resample(nn.Module):
    """x2 up (zeros between samples, filter with gain 2) and x2 down (filter, every second sample). 12 taps shift by half a fine sample; up and down
    shift in opposite directions, so a pair of them is centred."""

    def __init__(self):
        super().__init__()
        self.register_buffer("h", sinc12(1 / (2 * 2.0001))[None, None], persistent=False)       # s / 2.0001 of the coarse grid s, on the fine grid 2 s

    def up(self, x):
        B, C, L = x.shape
        x = F.pad(x, (3, 3), mode="replicate")
        z = torch.stack([x, torch.zeros_like(x)], -1).reshape(B, C, 2 * (L + 6))
        return 2 * F.conv1d(z, self.h.to(x.dtype).expand(C, 1, 12), groups=C)[..., :2 * L]

    def down(self, x):
        C = x.shape[1]
        return F.conv1d(F.pad(x, (5, 5), mode="replicate"), self.h.to(x.dtype).expand(C, 1, 12), stride=2, groups=C)


class Block(nn.Module):
    def __init__(self, ci, co, ce, rs):
        super().__init__()
        self.rs = [rs]                                           # shared, registered once by the U-Net
        self.n1, self.n2 = nn.GroupNorm(8, ci, affine=False), nn.GroupNorm(8, co, affine=False)
        self.c1, self.c2 = nn.Conv1d(ci, co, 5, padding=2), nn.Conv1d(co, co, 5, padding=2)
        self.emb = nn.Linear(ce, 2 * co)
        self.skip = nn.Conv1d(ci, co, 1) if ci != co else nn.Identity()
        nn.init.zeros_(self.c2.weight)
        nn.init.zeros_(self.c2.bias)

    def act(self, x):
        return self.rs[0].down(F.silu(self.rs[0].up(x)))

    def forward(self, x, e):
        h = self.c1(self.act(self.n1(x)))
        a, b = self.emb(e)[..., None].chunk(2, 1)
        return self.skip(x) + self.c2(self.act(self.n2(h) * (1 + a) + b))


class CnoUNet1D(nn.Module):
    """(B, ci, L) -> (B, co, L), conditioned on e (B, ce); four resolutions, L padded to a multiple of 8."""

    def __init__(self, ci, co, ce, ch=128, mult=(1, 1, 2, 2), ckpt=False):
        super().__init__()
        self.rs, self.ckpt = Resample(), ckpt
        w = [ch * m for m in mult]
        self.inp = nn.Conv1d(ci, w[0], 5, padding=2)
        self.enc = nn.ModuleList(Block(w[max(k - 1, 0)], w[k], ce, self.rs) for k in range(4))
        self.mid = Block(w[3], w[3], ce, self.rs)
        self.dec = nn.ModuleList(Block(w[min(k + 1, 3)] + w[k], w[k], ce, self.rs) for k in reversed(range(4)))
        self.out = nn.Conv1d(w[0], co, 5, padding=2)

    def run(self, blk, x, e):
        return checkpoint(blk, x, e, use_reentrant=False) if self.ckpt and torch.is_grad_enabled() else blk(x, e)

    def forward(self, x, e):
        L = x.shape[-1]
        x = self.inp(F.pad(x, (0, -L % 8), mode="replicate"))
        hs = []
        for k, b in enumerate(self.enc):
            x = self.run(b, x if k == 0 else self.rs.down(x), e)
            hs.append(x)
        x = self.run(self.mid, x, e)
        for k, b in enumerate(self.dec):
            x = self.run(b, torch.cat([x if k == 0 else self.rs.up(x), hs[3 - k]], 1), e)
        return self.out(F.silu(x))[..., :L]


def haar2(x):
    """Orthonormal Haar analysis, two levels, along the last axis (a multiple of 4): (approximation, detail 1, detail 0 = finest)."""
    r = math.sqrt(0.5)
    a, b = x[..., ::2], x[..., 1::2]
    a1, d0 = (a + b) * r, (a - b) * r
    return (a1[..., ::2] + a1[..., 1::2]) * r, (a1[..., ::2] - a1[..., 1::2]) * r, d0


def ihaar2(a, d1, d0):
    r = math.sqrt(0.5)
    a1 = torch.stack([(a + d1) * r, (a - d1) * r], -1).flatten(-2)
    return torch.stack([(a1 + d0) * r, (a1 - d0) * r], -1).flatten(-2)


def student_t_bounded(shape, nu=3.75, max_mult=20.0, cap=25.0, device=None):
    """25 tanh(sqrt((nu - 2) / nu) eps m / 25), m = min(1 / sqrt(kappa / nu), max_mult): about unit variance, |t| <= cap for certain."""
    k = torch.distributions.Chi2(torch.tensor(float(nu), device=device)).sample(shape)
    m = (1 / torch.sqrt(k / nu).clamp_min(1e-12)).clamp_max(max_mult)
    return cap * torch.tanh(math.sqrt((nu - 2) / nu) * torch.randn(shape, device=device) * m / cap)


class CnoHaarT(Tables):
    """kw cno: the DEFAULTS above. kw film_sa07 / ri_shear / chart: the same output stages as in the mlp generator, on the finished sample."""
    own_loss = True

    def __init__(self, n_cond, n_out, noise_dim=32, width=512, depth=4, cno=None, film_sa07=None, ri_shear=None, chart=None, linear_cols=None,
                 loc_head=None, obs_tok=None, **other):
        super().__init__()
        if any(bool(v) for v in other.values()):
            raise ValueError(f"cno_unet_1d_haart does not support {sorted(k for k, v in other.items() if v)}")
        # the slow drivers stay out of the net (it would learn single months by heart); they act through film_sa07 alone
        self.keep_cols = list(range(n_cond))
        see = torch.ones(n_cond)
        see[list(linear_cols or [])] = 0
        see[list((loc_head or {}).get("mask", []))] = 0
        self.register_buffer("see", see, persistent=False)
        self.o = o = {**DEFAULTS, **(cno or {})}
        if set(o) - set(DEFAULTS):
            raise ValueError(f"unknown cno options {sorted(set(o) - set(DEFAULTS))}")
        check_cfg(o["cfg"])
        if o["sampler"] != "heun":
            raise ValueError(f"sampler {o['sampler']!r}: only heun")
        if int(o["sampler_steps"]) < 2 or int(o["score_steps"]) < 2:
            raise ValueError("sampler_steps and score_steps must be >= 2")
        self.n_out, self.noise_dim, self.n_s = n_out, noise_dim, n_out - N_PROF
        ce = 2 * int(o["base_ch"])
        self.space = Space(n_out)
        self.cemb = nn.Sequential(nn.Linear(n_cond + 64, ce), nn.SiLU(), nn.Linear(ce, ce), nn.SiLU())
        self.net = CnoUNet1D(N_V + self.n_s + 1, N_V + self.n_s, ce, int(o["base_ch"]), ckpt=bool(o["grad_ckpt"]))
        z = np.asarray(HEIGHTS, float)
        self.register_buffer("hc", torch.tensor(2 * z / z[-1] - 1, dtype=torch.float32), persistent=False)
        zp = np.r_[z, z[-1] + 500.0 * np.arange(1, -len(z) % 8 + 1)]
        C = torch.tensor(np.exp(-np.abs(zp[:, None] - zp[None]) / float(o["lz"])) + 1e-9 * np.eye(len(zp)))
        ou = torch.linalg.cholesky(C)
        a, d1, d0 = haar2(ou.T)                                  # columns: loads of each Haar coefficient on the white draws
        s1, s0 = d1.pow(2).sum(0).sqrt(), d0.pow(2).sum(0).sqrt()
        zero = lambda n, m: torch.zeros(n, m, dtype=ou.dtype)
        # the t bands are independent draws with the OU band sd: rescale each height so that the sum has unit variance again
        loads = torch.cat([ihaar2(a, zero(*d1.shape), zero(*d0.shape)), ihaar2(zero(len(s1), a.shape[1]), torch.diag(s1), zero(len(s1), len(s0))),
                           ihaar2(zero(len(s0), a.shape[1]), zero(len(s0), len(s1)), torch.diag(s0))])
        for k, v in (("ou", ou), ("ou_s1", s1), ("ou_s0", s0), ("ou_sd", loads.pow(2).sum(0).sqrt())):
            self.register_buffer(k, v.float(), persistent=False)
        self.film_sa07 = HeteroFiLM1D(n_out, film_sa07) if film_sa07 else None
        self.chart = None
        if chart:
            from tempest.generator.ashl import ThermoChart
            self.chart = ThermoChart(ce, chart)
        self.ri_shear = RiShear(ri_shear) if ri_shear else None
        self.loc_head = self.obs_tok = None
        if loc_head:
            from tempest.generator.loc_head import LocHead
            self.loc_head = LocHead(n_cond, n_out, loc_head)
        if obs_tok:
            from tempest.generator.obs_tokens import ObsTokenEncoder
            self.obs_tok = ObsTokenEncoder(n_cond, obs_tok)

    def widen_state(self, st, n_old):
        """Start weights of the same net with n_old conditions: the new columns come after the old ones, before the noise-level code, with weight 0."""
        w, k = st["cemb.0.weight"], self.cemb[0].in_features - 64 - n_old
        if k < 0 or w.shape[1] != n_old + 64:
            raise ValueError(f"init_widen: {tuple(w.shape)} does not fit {n_old} old conditions")
        return {**st, "cemb.0.weight": torch.cat([w[:, :n_old], w.new_zeros(len(w), k), w[:, n_old:]], 1)}

    def noise(self, n, device):
        """(n, n_out) unit-variance noise; profile part OU with Student-t fine bands, surface part white."""
        o = self.o
        a, d1, d0 = haar2(torch.randn(n, N_V, len(self.ou), device=device) @ self.ou.T)
        t = lambda like: student_t_bounded(like.shape, float(o["nu"]), float(o["max_mult"]), float(o["cap"]), device)
        x = ihaar2(a, t(d1) * self.ou_s1, t(d0) * self.ou_s0) / self.ou_sd
        return torch.cat([x[..., :N_H].reshape(n, N_PROF), torch.randn(n, self.n_s, device=device)], -1)

    def denoise(self, x, sig, c):
        """D(x; sigma), data variance 1."""
        s = sig.view(-1, 1)
        e = self.cemb(torch.cat([c * self.see, tau_embed(sig / (1 + sig), 64).to(c.dtype)], -1))
        xi = x / torch.sqrt(1 + s ** 2)
        f = torch.cat([xi[:, :N_PROF].view(-1, N_V, N_H), xi[:, N_PROF:, None].expand(-1, -1, N_H), self.hc.expand(len(x), 1, N_H)], 1)
        with _ac(c):
            r = self.net(f, e)
        r = r.float()
        return x / (1 + s ** 2) + s / torch.sqrt(1 + s ** 2) * torch.cat([r[:, :N_V].reshape(-1, N_PROF), r[:, N_V:].mean(-1)], -1)

    def sigmas(self, n, device=None):
        """n levels from sigma_max down to sigma_min, then 0."""
        lo, hi, r = float(self.o["sigma_min"]), float(self.o["sigma_max"]), float(self.o["rho"])
        s = (hi ** (1 / r) + torch.linspace(0, 1, n, dtype=torch.float64) * (lo ** (1 / r) - hi ** (1 / r))) ** r
        return torch.cat([s, s.new_zeros(1)]).to(device=device, dtype=torch.float32)

    def sample_std(self, c, n_steps=None):
        """One standardised profile per row of c: 2 n - 1 network calls."""
        S = self.sigmas(int(n_steps or self.o["sampler_steps"]), c.device)
        x = self.noise(len(c), c.device) * S[0]
        for k in range(len(S) - 1):
            a, b = S[k], S[k + 1]
            d = (x - self.denoise(x, a.expand(len(c)), c)) / a
            x1 = x + (b - a) * d
            if k < len(S) - 2:
                x1 = x + (b - a) * 0.5 * (d + (x1 - self.denoise(x1, b.expand(len(c)), c)) / b)
            x = x1
        return x

    def finish(self, P, cond, m):
        """Standardised profiles (B m, D) -> normalised steps (B, m, D) through the output stages."""
        out, raw = self.space.from_std(P).view(len(cond), m, -1), cond
        if self.loc_head is not None:
            cond = self.loc_head.hide(cond)
        if self.film_sa07 is not None:
            out = self.film_sa07(out, cond)
        if self.chart is not None:
            hn = self.cemb(torch.cat([cond * self.see, cond.new_zeros(len(cond), 64)], -1))
            out = self.chart(out, hn[:, None].expand(-1, m, -1), cond)
        if self.ri_shear is not None:
            out = self.ri_shear(out, cond)
        if self.loc_head is not None:
            out = out + self.loc_head(raw)[0][:, None]
        return out

    def forward(self, cond, m=1, eps=None):
        if eps is not None:
            raise ValueError("cno_unet_1d_haart draws its own noise: eps is not supported")
        return self.finish(self.sample_std(cond.repeat_interleave(m, 0)), cond, m)

    def train_loss(self, c, t, ctx):
        """Denoising loss, weight (1 + s^2) / s^2; sigma log-normal, and for a share p_uniform of the rows log-uniform over the whole sampler range
        (the log-normal alone never visits the first sampler levels). score_weight > 0 adds train.py's ensemble score (with every term that is on) on
        score_rows rows sampled in score_steps differentiable steps: the only path that trains the output stages."""
        # B5-01: the net learns the data minus the local residual (a shift, unit Jacobian), so the residual gets a gradient from every row
        o, y, n = self.o, self.space.to_std(t.float() if self.loc_head is None else t.float() - self.loc_head(c)[0]), len(t)
        lo, hi = math.log(float(o["sigma_min"])), math.log(float(o["sigma_max"]))
        ls = (float(o["p_mean"]) + float(o["p_std"]) * torch.randn(n, device=t.device)).clamp(lo, hi)
        ls = torch.where(torch.rand(n, device=t.device) < float(o["p_uniform"]), lo + (hi - lo) * torch.rand(n, device=t.device), ls)
        sig = torch.exp(ls)
        D = self.denoise(y + sig[:, None] * self.noise(n, t.device), sig, c)
        loss = ((1 + sig ** 2) / sig ** 2 * (D - y).pow(2).mean(-1)).mean()
        if o["score_weight"]:
            r, m = min(int(o["score_rows"]), n), int(ctx["cfg"]["m"])
            P = self.sample_std(c[:r].repeat_interleave(m, 0), int(o["score_steps"]))
            top = ctx["top"]
            loss = loss + float(o["score_weight"]) * ctx["score"](self.finish(P, c[:r], m), t[:r], None if top is None else top[:r])
        return loss
