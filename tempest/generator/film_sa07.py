"""B6-01 / B2-01: scale and shift of the generator's output by the slow drivers, and shear variance tied to stability. Zero-init: at the start both
return their input bit for bit, and no random number is drawn, so a warm start gives the samples of the plain checkpoint."""
import torch
from torch import nn

DRIVERS = ("year", "oni", "wwv", "qbo30", "qbo50", "vf50", "eesc")
A_RI, B_FLOOR = 0.4, 4e-5
G_CP = 9.80665 / 1004.68


def film_columns(names):
    """Condition columns of the seven drivers; the lead time joins when the data has one."""
    miss = [d for d in DRIVERS if d not in names]
    if miss:
        raise ValueError(f"film_sa07 needs the driver columns {miss}")
    return [names.index(d) for d in DRIVERS]


class HeteroFiLM1D(nn.Module):
    """y = y0 * exp(clip(W_s c, -1.5, 1.5)) + W_m c, c = 7 normalised drivers and tau = log(1 + lead in hours) (0 without a lead column).
    kw: cols; lead = [column, mean, sd, hours per unit] or None."""

    def __init__(self, n_ch, kw, clip=1.5):
        super().__init__()
        self.cols, self.lead, self.clip = [int(c) for c in kw["cols"]], kw.get("lead"), clip
        self.ws = nn.Parameter(torch.zeros(n_ch, len(self.cols) + 1))
        self.wm = nn.Parameter(torch.zeros(n_ch, len(self.cols) + 1))

    def code(self, cond):
        c = cond[:, self.cols].float()
        if self.lead:
            i, mu, sd, h = self.lead
            tau = torch.log1p((cond[:, int(i)].float() * sd + mu).clamp_min(0) * h)[:, None]
        else:
            tau = torch.zeros_like(c[:, :1])
        return torch.cat([c, tau], -1)

    def forward(self, x, cond):
        """x (B, m, n_ch), cond (B, F) normalised."""
        with torch.autocast(x.device.type, enabled=False):
            c = self.code(cond)
            return x.float() * torch.exp((c @ self.ws.T).clamp(-self.clip, self.clip))[:, None] + (c @ self.wm.T)[:, None]


class RiShear(nn.Module):
    """Var(dU/dz) = (a sg(max(N^2, 0)) + b) s_theta(z, drivers). The wind steps of a member are scaled by
    ((a N^2 + b) / (a N_ref^2 + b))^(alpha / 2) * exp(clip(W c, -1, 1) / 2): alpha (per layer, 0 at the start) = 1 is that law.
    N^2 comes from the member's own temperature, without gradient. kw: cols (first column of u, v, T), tm, ts, z, ref (mean max(N^2, 0) per layer),
    fcols (driver columns)."""

    def __init__(self, kw):
        super().__init__()
        buf = lambda k, v: self.register_buffer(k, torch.as_tensor(v, dtype=torch.float32), persistent=False)
        self.cols, self.H, self.fcols = [int(c) for c in kw["cols"]], len(kw["z"]), [int(c) for c in kw["fcols"]]
        for k in ("tm", "ts", "z", "ref"):
            buf(k, kw[k])
        self.alpha = nn.Parameter(torch.zeros(self.H - 1))
        self.w = nn.Parameter(torch.zeros(self.H - 1, len(self.fcols)))

    def n2(self, T):
        """T (..., H) K -> N^2 per layer (s-2)."""
        a, b = T[..., :-1], T[..., 1:]
        return 9.80665 * 2 / (a + b) * ((b - a) / torch.diff(self.z) + G_CP)

    def gain(self, T, cond):
        n = self.n2(T.detach().clamp(150, 350)).clamp_min(0)
        r = (A_RI * n + B_FLOOR) / (A_RI * self.ref + B_FLOOR)
        s = (cond[:, self.fcols].float() @ self.w.T).clamp(-1, 1)[:, None]
        return torch.exp(0.5 * (self.alpha * torch.log(r) + s))

    def forward(self, out, cond):
        with torch.autocast(out.device.type, enabled=False):
            out, H = out.float(), self.H
            iu, iv, iT = self.cols
            T = (out[..., iT:iT + H] * self.ts[iT:iT + H] + self.tm[iT:iT + H]).cumsum(-1)
            g = self.gain(T, cond)
            add = torch.zeros_like(out)
            for i in (iu, iv):
                sl = slice(i + 1, i + H)
                add[..., sl] = (g - 1) * (out[..., sl] + self.tm[sl] / self.ts[sl])      # the physical step times g
            return out + add


def ri_shear_var(n2, dz, s_theta=1.0, a=A_RI, b=B_FLOOR):
    """Variance of the wind step over dz (m2 s-2)."""
    return (a * n2.detach().clamp_min(0) + b) * s_theta * dz ** 2
