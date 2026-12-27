"""ASH-L chart of the temperature profile and the N-scaled shear (PC2 dossiers W2-02 and W2-03), opt-in (train.py `ashl`, `nshear`).

Static energy over cp, sigma = T + GAMMA_D * Z with Z the geopotential height, grows with height in a statically stable profile.
The chart holds sigma at a few anchor heights and one number per layer s = asinh(D / 2 DELTA), D = sigma_top - sigma_bottom.
Between two anchors the layer numbers must add up to the anchors' difference; one shift lam per anchor interval, added to all its s,
does that in closed form (no iteration, no parameter):
    P = sum e^s, N = sum e^-s, C = (difference of the anchors) / 2 DELTA  ->  lam = asinh(C / sqrt(P N)) - ln(P / N) / 2
On a chart encoded from a profile lam = 0 and decode(encode(T)) = T.

ThermoChart is the last step of the generator. It reads the network's own normalised T steps as the chart, adds zero-initialised
corrections to the anchors and to s, and writes normalised T steps back, so a warm start from any plain checkpoint gives the same
samples (to float32 rounding). The N-scaled shear multiplies each wind step (u and v alike) above zmin by
    g = sqrt(1 + a (n - 1)), n = max(N^2, 0) / its training mean, |a| <= 1 - floor learned per layer, start 0 (g = 1);
this is Var(dU) = (a N^2 + b) scale with b = 1 - a >= floor. N^2 is detached: the wind loss never moves T through it.
"""
import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from tempest.profiles.thermo import CP, G0, R_EARTH, RD
from tempest.profiles.to_heights import HEIGHTS

DELTA = 0.1                          # K, half-width of the linear part of asinh
GAMMA_D = G0 / CP                    # K per geopotential metre (9.768 K/km)
ANCHORS = (10, 200, 1000, 3000, 6000, 9000, 12000, 15000, 18000)   # m above ground


def anchor_index(heights=HEIGHTS):
    h = [float(x) for x in heights]
    ix = [h.index(float(a)) for a in ANCHORS]
    assert ix[0] == 0 and ix[-1] == len(h) - 1, "the first and last height must be anchors"
    return ix


def geopotential_z(z_agl, h_s=0.0):
    """Geopotential height (m) of z_agl (H,) over a surface at h_s (m above sea level; a number or a tensor (...))."""
    if torch.is_tensor(h_s):
        h_s = h_s[..., None]
    z = z_agl + h_s
    return R_EARTH * z / (R_EARTH + z)


def closure(s, C, ix):
    """lam (..., len(ix) - 1): the shift of s in every anchor interval that makes sum sinh(s + lam) = C."""
    lp = torch.stack([torch.logsumexp(s[..., a:b], -1) for a, b in zip(ix[:-1], ix[1:])], -1)
    ln = torch.stack([torch.logsumexp(-s[..., a:b], -1) for a, b in zip(ix[:-1], ix[1:])], -1)
    return torch.asinh(C * torch.exp(-0.5 * (lp + ln))) - 0.5 * (lp - ln)


def _spread(lam, ix):
    return torch.repeat_interleave(lam, torch.tensor([b - a for a, b in zip(ix[:-1], ix[1:])], device=lam.device), dim=-1)


def encode(T, Z, ix=None):
    """T (..., H) K, Z (..., H) -> (anchor T (..., A), s (..., H - 1))."""
    ix = ix or anchor_index()
    return T[..., ix], torch.asinh(torch.diff(T + GAMMA_D * Z, dim=-1) / (2 * DELTA))


def decode(Ta, s, Z, ix=None):
    """(anchor T, any s) -> (T (..., H), lam (..., A - 1)). The anchors are met exactly whatever s is."""
    ix = ix or anchor_index()
    sig = Ta + GAMMA_D * Z[..., ix]
    lam = closure(s, torch.diff(sig, dim=-1) / (2 * DELTA), ix)
    D = 2 * DELTA * torch.sinh(s + _spread(lam, ix))
    return torch.cat([sig[..., :1], sig[..., :1] + D.cumsum(-1)], -1) - GAMMA_D * Z, lam


def log_mean(a, b):
    """Logarithmic mean (a - b) / ln(a / b), a and b > 0; a = b allowed."""
    x = (a - b) / (a + b)
    x2 = x * x
    small = x.abs() < 1e-2
    xs = torch.where(small, torch.full_like(x, 0.5), x)
    return 0.5 * (a + b) / torch.where(small, 1 + x2 / 3 + x2 * x2 / 5 + x2 * x2 * x2 / 7, torch.atanh(xs) / xs)


def ln_pressure(Tv, Z, lnp0):
    """ln p (..., H) from virtual temperature (T when humidity is missing) at geopotential heights Z: exact for Tv linear in Z."""
    d = -G0 * torch.diff(Z, dim=-1) / (RD * log_mean(Tv[..., 1:], Tv[..., :-1]))
    return torch.cat([lnp0[..., None], lnp0[..., None] + d.cumsum(-1)], -1)


def n2(T0, T1, dT, dz):
    """Brunt-Vaisala frequency squared (1/s2) of layers dz (m), as in train.py ri_loss."""
    return G0 / (0.5 * (T0 + T1)) * (dT / dz + G0 / CP)


def stable_law(D, dz, ix, d=1.0, a=0.02, n=8):
    """One-sided law of the layer margin D (K over dz m): slope a below neutral, 1 well above (d K/km wide); one shift per anchor
    block (n Newton steps) keeps the thickness of every block."""
    z = 1000 * D / dz
    f = lambda x: a * x + (1 - a) * d * F.softplus(x / d)
    lam = torch.zeros_like(z)
    for _ in range(n):
        x = z + lam
        r, g = (z - f(x)) * dz, (a + (1 - a) * torch.sigmoid(x / d)) * dz
        lam = lam + torch.cat([(r[..., i:j].sum(-1, keepdim=True) / g[..., i:j].sum(-1, keepdim=True)).expand(*z.shape[:-1], j - i)
                               for i, j in zip(ix[:-1], ix[1:])], -1)
    return f(z + lam) * dz / 1000


class ThermoChart(nn.Module):
    """kw: cols = first column of u, v, T; tm, ts (n_v * H) normalisation of the profile steps; elev = [cond column, mean, sd] or None;
    ashl = dict(sd=[A] training sd of T at the anchors) or absent; nshear = dict(ref=[H - 1] mean max(N^2, 0), zmin, floor, cap) or absent;
    stable = True: stable_law on the T steps above 1 km (layers below are often truly unstable and stay as they are)."""

    def __init__(self, width, kw):
        super().__init__()
        buf = lambda k, v: self.register_buffer(k, torch.as_tensor(v, dtype=torch.float32), persistent=False)
        self.H, self.cols, self.elev = len(HEIGHTS), [int(c) for c in kw["cols"]], kw.get("elev")
        self.ix, self.ashl, self.nshear = anchor_index(), kw.get("ashl"), kw.get("nshear")
        self.clamp = float((self.ashl or {}).get("clamp", 15))     # bound of |s|; V4 B4-01 sets 7.5
        self.stable = bool(kw.get("stable"))
        if not (self.ashl or self.nshear or self.stable):
            raise ValueError("chart needs ashl, nshear or stable")
        buf("z", HEIGHTS)
        buf("tm", kw["tm"])
        buf("ts", kw["ts"])
        # plain zeros, not nn.Linear: no random numbers are used, so the training noise stays the one of the run without the chart
        if self.ashl:
            buf("sd_a", self.ashl["sd"])
            self.w = nn.Parameter(torch.zeros(len(self.ix) + self.H - 1, width))
            self.b = nn.Parameter(torch.zeros(len(self.ix) + self.H - 1))
        if self.nshear:
            if not 0 < float(self.nshear["floor"]) < 1:
                raise ValueError("nshear floor must lie in (0, 1)")
            buf("ref", self.nshear["ref"])
            buf("on", [float(h >= float(self.nshear["zmin"])) for h in HEIGHTS[:-1]])
            self.a = nn.Parameter(torch.zeros(self.H - 1))
        self.lam_sd = None              # monitor: sd of lam in the last call (dossier target < 0.2)

    def shear_gain(self, n2_):
        q = self.nshear
        n = (n2_.detach().clamp_min(0) / self.ref).clamp(max=float(q["cap"]))
        a = (1 - float(q["floor"])) * torch.tanh(self.a) * self.on
        return (1 + a * (n - 1)).clamp_min(float(q["floor"])).sqrt()

    def forward(self, out, hn, cond):
        """out (B, m, D) normalised steps, hn (B, m, width) the head's input, cond (B, F) normalised."""
        with torch.autocast(out.device.type, enabled=False):
            out, hn, H = out.float(), hn.float(), self.H
            iu, iv, iT = self.cols
            t_, s_ = self.tm[iT:iT + H], self.ts[iT:iT + H]
            T = out[..., iT:iT + H] * s_ + t_                         # T at 10 m, then the T steps
            new = {}
            if self.ashl:
                h_s = cond[:, self.elev[0]].float() * self.elev[2] + self.elev[1] if self.elev else out.new_zeros(out.shape[0])
                gz = GAMMA_D * torch.diff(geopotential_z(self.z, h_s), dim=-1)[:, None]
                c = hn @ self.w.T + self.b
                dA, ds = c[..., :len(self.ix)] * self.sd_a, c[..., len(self.ix):]
                D = T[..., 1:] + gz
                s = (torch.asinh(D / (2 * DELTA)) + ds).clamp(-self.clamp, self.clamp)
                C = torch.stack([D[..., a:b].sum(-1) for a, b in zip(self.ix[:-1], self.ix[1:])], -1) + torch.diff(dA, dim=-1)
                lam = closure(s, C / (2 * DELTA), self.ix)
                self.lam_sd = lam.detach().std()
                T = torch.cat([T[..., :1] + dA[..., :1], 2 * DELTA * torch.sinh(s + _spread(lam, self.ix)) - gz], -1)
                new[iT] = (T - t_) / s_
            if self.stable:
                k = self.ix[ANCHORS.index(1000)]
                dz = torch.diff(self.z)[k:]
                up = stable_law(T[..., k + 1:] + GAMMA_D * dz, dz, [i - k for i in self.ix if i >= k]) - GAMMA_D * dz
                T = torch.cat([T[..., :k + 1], up], -1)
                new[iT] = torch.cat([new.get(iT, out[..., iT:iT + H])[..., :k + 1], (up - t_[k + 1:]) / s_[k + 1:]], -1)
            if self.nshear:
                lev = T.detach().cumsum(-1).clamp(150, 350)
                g = self.shear_gain(n2(lev[..., :-1], lev[..., 1:], T[..., 1:].detach(), torch.diff(self.z)))
                g = torch.cat([torch.ones_like(g[..., :1]), g], -1)   # the 10 m wind itself is no shear
                for i in (iu, iv):
                    x = out[..., i:i + H]
                    new[i] = x + (g - 1) * (x + self.tm[i:i + H] / self.ts[i:i + H])   # the physical step times g; exactly x at g = 1
            parts, at = [], 0
            for i in sorted(new):
                parts += [out[..., at:i], new[i]]
                at = i + H
            return torch.cat(parts + [out[..., at:]], -1)


def chart_loss(ds_s, ds_y, sgz, crps, dequant=0.05, keep=None):
    """Mean CRPS of asinh(D / 2 DELTA) per layer. ds_s (B, m, H), ds_y (B, H): T at 10 m and T steps (K); sgz (H - 1,) = GAMMA_D dZ.
    The truth lies on a 0.1 K lattice, so its levels get U(-dequant, dequant) first. keep (B, H - 1): layers with both levels observed;
    the others give no loss."""
    e = (torch.rand_like(ds_y) * 2 - 1) * dequant
    y = torch.asinh((ds_y[..., 1:] + torch.diff(e, dim=-1) + sgz) / (2 * DELTA))
    s = torch.asinh((ds_s[..., 1:] + sgz) / (2 * DELTA))
    if keep is not None:
        s = torch.where(keep[:, None], s, y[:, None])
    return crps(s, y)


class JointLoss:
    """T2 (PC2 dossier W2-01 change 2): terms that see the joint of u, v and T, which level, step and spectral CRPS leave free.
    es: energy score of (u, v, T) at every level and of (du, dv, dT) in every layer, / sqrt(3)
    slices: CRPS of fixed sums and differences: two variables at one level, two in one layer, two neighbouring steps of one variable,
            two (variable, height band) means. Random directions would only repeat the energy score.
    vs: variogram score p = 0.5 between columns of different variables, with the m-member bias removed (a U-statistic; needs m >= 2).
    z_ref, d_ref (N, V, H): standardised levels and normalised steps of training rows, used only for the slice sds."""
    BANDS = ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18001))

    def __init__(self, var_idx, z_ref, d_ref, device):
        self.vi, H = list(var_idx), len(HEIGHTS)
        w = torch.tensor([[float(lo <= h < hi) for h in HEIGHTS] for lo, hi in self.BANDS])
        self.band = (w / w.sum(1, keepdim=True)).to(device)
        i, j = torch.triu_indices(3 * len(self.BANDS), 3 * len(self.BANDS), 1)
        self.bi, self.bj = i.to(device), j.to(device)
        two = ((0, 1), (0, 2), (1, 2))
        lev = [(a * H + k, b * H + k) for a, b in two for k in range(H)]
        far = [(a * H + k, b * H + n) for a, b in two for k in range(0, H, 4) for n in range(0, H, 4) if k != n]
        self.ci, self.cj = torch.tensor(lev + far, device=device).T
        self.sd = None
        z, d = (torch.as_tensor(x, dtype=torch.float32)[:, self.vi].to(device) for x in (z_ref, d_ref))
        sd = self._slices(z, d).std(0)
        self.sd = torch.where(sd > 1e-6, sd, torch.ones_like(sd))

    def _slices(self, z, d):
        """(..., 3, H) standardised levels z and normalised steps d -> (..., K) slices in units of their training sd."""
        out = []
        for a, b in ((0, 1), (0, 2), (1, 2)):
            for x in (z, d[..., 1:]):
                out += [x[..., a, :] + x[..., b, :], x[..., a, :] - x[..., b, :]]
        for x in (d[..., 1:-1] + d[..., 2:], d[..., 1:-1] - d[..., 2:]):
            out.append(x.flatten(-2))
        q = (z @ self.band.T).flatten(-2)
        out += [q[..., self.bi] + q[..., self.bj], q[..., self.bi] - q[..., self.bj]]
        r = torch.cat(out, -1)
        return r if self.sd is None else r / self.sd

    def terms(self, s, y, ds, dy, crps, energy_score, w_es, w_slice, w_vs):
        """s (B, m, V, H), y (B, V, H) standardised levels; ds, dy the normalised steps. Returns the weighted sum."""
        s, y, ds, dy = s[:, :, self.vi], y[:, self.vi], ds[:, :, self.vi], dy[:, self.vi]
        m = s.shape[1]
        loss = s.new_zeros(())
        if w_es:
            es = lambda a, b: energy_score(a.permute(0, 3, 1, 2).flatten(0, 1), b.permute(0, 2, 1).flatten(0, 1)) / math.sqrt(3)
            loss = loss + w_es * 0.5 * (es(s, y) + es(ds[..., 1:], dy[..., 1:]))
        if w_slice:
            loss = loss + w_slice * crps(self._slices(s, ds), self._slices(y, dy))
        if w_vs:
            if m < 2:
                raise ValueError("the fair variogram score needs m >= 2")
            from tempest.generator.s25_losses import cross_variogram_score
            loss = loss + w_vs * cross_variogram_score(s.flatten(-2), y.flatten(-2), self.ci, self.cj, 0.5, True, 1e-4)
        return loss
