"""B5-01 local head: a deterministic, zero-init residual of the boundary layer from place, daylight and ground, the same for every member of a row.

    in    Sobolev-shrunk harmonics (sh_proj), solar clock, season, ground columns, ln z0 at the point, optional SatCLIP embedding
    out   one residual per level and variable (physical level units, times w_abl(z)), one per surface target, one boundary-layer depth
The level residual is differenced before it is added, because the targets are height steps. sh_proj.weight must sit in an AdamW group without weight
decay; train.py shrinks it after every step (tempest/geo/sh.py sobolev_shrink_). The grids are buffers, so a checkpoint needs no outside file.
Columns in kw["mask"] (inputs the start model never saw) reach this head only.
"""
import torch
import torch.nn as nn

from tempest.geo.sh import sh_batched
from tempest.geo.solar import solar_clock
from tempest.physics.abl import DELTA, h_bl_softplus, w_abl

STATICS = ("elev_site", "elev_grid", "oro_m", "sdor", "slor", "anor", "lsm", "coast_km", "tpi_m")
CLOCK = ("lat", "lon", "doy_sin", "doy_cos", "hour_sin", "hour_cos")
LATLON_SD = 100.0                         # scale of lat / lon in the store when the start model ignored them


class LocHead(nn.Module):
    """kw: L, cols {name: [column, mean, sd]} for CLOCK, statics [columns], n_prof, z [m], ts (n_prof), mask [columns], rough {shape, at} or None,
    satclip {shape, at} or None (at = lat0, lon0, dlat, dlon), delta."""

    def __init__(self, n_cond, n_out, kw, hidden=160, d_sh=64, d_clip=16):
        super().__init__()
        self.L, self.cols, self.statics = int(kw["L"]), {k: list(v) for k, v in kw["cols"].items()}, list(kw["statics"])
        self.n_prof, self.nh, self.delta = int(kw["n_prof"]), len(kw["z"]), float(kw.get("delta", DELTA))
        self.at = {k: tuple(kw[k]["at"]) for k in ("rough", "satclip") if kw.get(k)}
        with torch.random.fork_rng(devices=[]):          # the random stream after this module stays as without it
            self.sh_proj = nn.Linear((self.L + 1) ** 2, d_sh, bias=False)
            self.clip_proj = nn.Linear(int(kw["satclip"]["shape"][-1]), d_clip) if "satclip" in self.at else None
            n_in = d_sh + 5 + 2 + len(self.statics) + ("rough" in self.at) + (d_clip if self.clip_proj is not None else 0)
            self.net = nn.Sequential(nn.Linear(n_in, hidden), nn.SiLU(), nn.Linear(hidden, hidden), nn.SiLU(), nn.Linear(hidden, n_out + 1))
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)
        for k in self.at:
            self.register_buffer(f"{k}_grid", torch.zeros([int(i) for i in kw[k]["shape"]], dtype=torch.float16))
        ts = torch.tensor(kw["ts"], dtype=torch.float32).view(-1, self.nh)
        keep = torch.ones(n_cond)
        keep[list(kw.get("mask", []))] = 0
        for k, v in (("ts", ts), ("sd", ts[:, :1].clone()), ("z", torch.tensor(kw["z"], dtype=torch.float32)), ("keep", keep)):
            self.register_buffer(k, v, persistent=False)      # sd: the spread of the lowest level is the unit of the residual

    def set_grids(self, rough=None, satclip=None):
        """numpy grids in the shapes given in kw. Call before the EMA copy."""
        for k, v in (("rough", rough), ("satclip", satclip)):
            if (v is not None) != (k in self.at):
                raise ValueError(f"loc_head: grid {k} {'not declared' if v is not None else 'missing'}")
            if v is not None:
                b = getattr(self, f"{k}_grid")
                if tuple(v.shape) != tuple(b.shape):
                    raise ValueError(f"loc_head: grid {k} {tuple(v.shape)} != {tuple(b.shape)}")
                b.copy_(torch.as_tensor(v).to(b))

    def hide(self, cond):
        """The conditions as the rest of the model sees them."""
        return cond * self.keep

    def _at(self, k, lat, lon):
        g, (la0, lo0, dla, dlo) = getattr(self, f"{k}_grid"), self.at[k]
        i = torch.round((lat - la0) / dla).long().clamp(0, g.shape[0] - 1)
        j = torch.round(torch.remainder(lon - lo0, 360) / dlo).long() % g.shape[1]
        return g[i, j].float()

    def features(self, cond):
        v = {k: cond[:, i].float() * s + m for k, (i, m, s) in self.cols.items()}
        x = [self.sh_proj(sh_batched(v["lat"], v["lon"], self.L)), solar_clock(v["lat"], v["doy_sin"], v["doy_cos"], v["hour_sin"], v["hour_cos"]),
             torch.stack([v["doy_sin"], v["doy_cos"]], -1), cond[:, self.statics].float()]
        if "rough" in self.at:
            x.append(self._at("rough", v["lat"], v["lon"])[:, None] / 4 + 1)      # ln z0 runs from -8.5 to 0
        if self.clip_proj is not None:
            x.append(self.clip_proj(self._at("satclip", v["lat"], v["lon"])))
        return torch.cat(x, -1)

    def forward(self, cond):
        """(B, n_cond) normalised -> residual (B, n_out) in normalised target units, depth (B,) m."""
        with torch.autocast(cond.device.type, enabled=False):
            y = self.net(self.features(cond))
            h = h_bl_softplus(y[:, -1])
            lev = y[:, :self.n_prof].reshape(len(y), -1, self.nh) * self.sd * w_abl(self.z, h[:, None], self.delta)[:, None]
            step = torch.diff(lev, dim=-1, prepend=torch.zeros_like(lev[..., :1])) / self.ts
            return torch.cat([step.flatten(1), y[:, self.n_prof:-1]], -1), h


def abl_depth_loss(h, target):
    """Smooth L1 on ln depth; rows without a finite target depth are left out."""
    ok = torch.isfinite(target)
    if not ok.any():
        return h.sum() * 0
    return nn.functional.smooth_l1_loss(torch.log(h[ok]), torch.log(target[ok].clamp_min(50.0)))
