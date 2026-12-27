"""B6-01, sampling side: input-group dropout, latitude-damped thermal wind and a Kalman update in observation space.

SimformerDropoutScheduler is used in training (train.py `simformer_dropout`). The other two act on finished members: a single training column has no
horizontal temperature gradient and the S2 cases carry no observation, so neither can enter the training loss."""
import math

import torch

from tempest.physics.constants import G0, OMEGA

F_REF = 2 * OMEGA * math.sin(math.radians(15.0))
GROUPS = {"climatology": ("clim_",), "pad_history": ("pad_", "hist_"), "sounding_t2h": ("snd_", "prev_")}


def group_columns(names, groups=GROUPS):
    """{group: condition columns}; groups without a column in this data set are left out."""
    g = {k: [i for i, n in enumerate(names) if n.startswith(p)] for k, p in groups.items()}
    return {k: v for k, v in g.items() if v}


class SimformerDropoutScheduler:
    """Hides whole input groups per row (the normalised columns become 0 = the training mean) with probability p, reached linearly over `ramp` steps."""

    def __init__(self, names, p, ramp=0, groups=GROUPS):
        if not 0 < p < 1:
            raise ValueError(f"simformer_dropout must lie in (0, 1), got {p}")
        self.cols, self.p, self.ramp = group_columns(names, groups), float(p), int(ramp)
        if not self.cols:
            raise ValueError("simformer_dropout: this data set has none of the input groups")

    def prob(self, step):
        return self.p * min(1.0, step / self.ramp) if self.ramp else self.p

    def __call__(self, c, step):
        c = c.clone()
        for cols in self.cols.values():
            hide = torch.rand(len(c), 1, device=c.device) < self.prob(step)
            c[:, cols] = torch.where(hide, torch.zeros((), dtype=c.dtype, device=c.device), c[:, cols])
        return c


def lat_damp(lat_deg):
    """w = f / sqrt(f^2 + f_ref^2), f_ref at 15 deg: 0 at the equator, sign of the hemisphere, -> 1 / sqrt(1 + 0.067) at the pole."""
    f = 2 * OMEGA * torch.sin(torch.deg2rad(torch.as_tensor(lat_deg, dtype=torch.float64)))
    return f / torch.sqrt(f ** 2 + F_REF ** 2)


def thermal_wind_shear(dTdx, dTdy, T, lat_deg):
    """(du/dz, dv/dz) in s-1 from horizontal gradients (K m-1). 1 / f is replaced by f / (f^2 + f_ref^2) = w / sqrt(f^2 + f_ref^2), bounded everywhere."""
    f = 2 * OMEGA * torch.sin(torch.deg2rad(torch.as_tensor(lat_deg, dtype=torch.float64)))
    k = G0 / T * (lat_damp(lat_deg) / torch.sqrt(f ** 2 + F_REF ** 2))
    return -k * dTdy, k * dTdx


class ObsSpaceKalmanSDA_Joseph:
    """Linear update of a column with the levels that were observed. S = H P H' + R, K = P H' S^-1, P+ = (I - K H) P (I - K H)' + K R K'.
    `top` (index) localises: rows of K from it up are 0, so levels above the sounding keep their prior mean and variance exactly
    (top_var_ratio = 1); the Joseph form stays a valid covariance for that gain, which the short form (I - K H) P does not."""

    def __init__(self, dim, top=None):
        self.dim, self.top = int(dim), None if top is None else int(top)

    def update(self, P, obs_ix, R, mu=None, y=None):
        """P (L, L), obs_ix (M,) observed levels, R scalar, (M,) or (M, M). -> (P+, K, mu+); mu (..., L), y (..., M)."""
        P = P.double()
        L = P.shape[0]
        if L != self.dim:
            raise ValueError(f"P is {L} wide, asked {self.dim}")
        ix = torch.as_tensor(obs_ix, device=P.device).long()
        R = torch.as_tensor(R, dtype=P.dtype, device=P.device)
        R = torch.diag(R.expand(len(ix))) if R.dim() < 2 else R
        PH = P[:, ix]
        K = torch.linalg.solve(PH[ix] + R, PH.T).T
        if self.top is not None:
            K = torch.where((torch.arange(L, device=P.device) < self.top)[:, None], K, torch.zeros_like(K))
        A = torch.eye(L, dtype=P.dtype, device=P.device)
        A[:, ix] -= K
        P2 = A @ P @ A.T + K @ R @ K.T
        P2 = 0.5 * (P2 + P2.T)
        if self.top is not None:
            P2[self.top:, self.top:] = P[self.top:, self.top:]        # identity there in exact arithmetic too
        return P2, K, None if mu is None else mu.double() + (y.double() - mu.double()[..., ix]) @ K.T

    def posterior_diag_var(self, prior_var, obs_mask, r=None):
        """Diagonal prior: posterior variance per level (R = r, default a tenth of the prior variance)."""
        v = torch.as_tensor(prior_var).double()
        ix = torch.nonzero(torch.as_tensor(obs_mask)).flatten()
        return torch.diagonal(self.update(torch.diag(v), ix, 0.1 * v[ix] if r is None else r)[0])

    def update_members(self, x, obs_ix, y, R, generator=None):
        """Members x (M, L) with their own sample covariance and perturbed observations: the ensemble follows mu+, P+."""
        x = x.double()
        P = torch.cov(x.T) + 1e-9 * torch.eye(x.shape[1], dtype=x.dtype, device=x.device)
        R = torch.as_tensor(R, dtype=x.dtype, device=x.device).expand(len(obs_ix))
        _, K, _ = self.update(P, obs_ix, R)
        e = torch.randn(len(x), len(obs_ix), dtype=x.dtype, device=x.device, generator=generator) * R.sqrt()
        return x + (torch.as_tensor(y, dtype=x.dtype, device=x.device) + e - x[:, torch.as_tensor(obs_ix).long()]) @ K.T
