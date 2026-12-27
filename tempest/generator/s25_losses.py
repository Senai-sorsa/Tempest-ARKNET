"""New_Plan section 25 loss terms (GF1 b-d, GX2, GX1, MF1). Every term is off unless its train.py weight is set; with all of
them at their DEFAULTS train.py never imports this module's terms into the loss (tests/test_s25.py checks byte identity).

    es_beta              GF1b: energy-score exponent (1 = the shipped energy_score; the beta path is only taken when != 1)
    vario_weight, vario_p  GF1c: vertical variogram score per variable, pair weight 1 / separation (L3-13 / IL-47)
    shear_vec_es_weight  GF1d / IL-62: energy score on each layer's (du, dv) shear vector
    twes_weight, twes_q, twes_top_m, twes_tau  GX2: threshold-weighted energy score on the 0-twes_top_m (u, v) profile
    sig_weight, sig_stride GX1: energy score on depth-2 path signatures along height (every sig_stride-th height)
    cross_vario_weight   GX22: variogram score only on the pairs (source band, 14-18 km) per variable (u, v: 5-12 km; T: 1-5 km),
                         the cross-height coupling PX3 / PX4 found missing (MASTER_PLAN 0j0-0j6); uses vario_p / vario_fair
    cross_corr_weight    GX22b: on the same pairs, squared gap between the batch correlation of member deviations and that of the
                         obs residuals (obs - ensemble mean, detached), the quantity PX4 matched; GX22 v1 left the coupling unmoved (0ja)
"""
import math

import numpy as np
import torch

from tempest.generator.model import energy_score, pair_list
from tempest.profiles.to_heights import HEIGHTS, PROFILE


def _norm(x):
    return torch.sqrt(x.pow(2).sum(-1) + 1e-12)        # smooth at 0 (a plain norm has a NaN gradient for equal samples)


def energy_score_beta(samples, y, beta):
    """Energy score with exponent beta in (0, 2) (proper for every such beta): E|X - y|^b - 1/2 E|X - X'|^b, mean over the batch."""
    assert 0 < beta < 2, beta
    m = samples.shape[1]
    fit = _norm(samples - y.unsqueeze(1)).pow(beta).mean(1)
    pr = pair_list(m)
    spread = sum(_norm(samples[:, i] - samples[:, j]).pow(beta) for i, j in pr)
    return (fit - spread / len(pr) / 2).mean()


def variogram_score(s, y, n_v, n_h, p=0.5, fair=False, z_km=None, floor_km=0.0, var_w=None, eps=1e-8):
    """Variogram score of order p (Scheuerer and Hamill 2015) along height, per variable, pair weight 1 / separation (normalised
    to sum 1). s (B, m, D), y (B, D): standardised profiles whose first n_v * n_h columns are the profiles. Mean over batch and variables.
    var_w (V3 E3b, opt-in): (n_v,) variable weights, weighted mean over variables; None = plain mean (shipped).
    eps (V3 s1.17, opt-in): smoothing in (d^2 + eps)^(p/2); 1e-8 = shipped, 1e-4 for fp16 / bf16 runs."""
    B, m = s.shape[:2]
    sp = s[..., :n_v * n_h].reshape(B, m, n_v, n_h)
    yp = y[..., :n_v * n_h].reshape(B, n_v, n_h)
    i, j = torch.triu_indices(n_h, n_h, 1, device=s.device)
    if z_km is None or floor_km <= 0:   # default: 1 / index separation (bit-for-bit with the shipped term)
        w = 1.0 / (j - i).float()
    else:   # GX5 (INNOV-3): 1 / physical separation in km, floored so the 40 m surface pair cannot dominate
        z = torch.as_tensor(z_km, dtype=torch.float32, device=s.device)
        w = 1.0 / (z[j] - z[i]).clamp_min(floor_km)
    w = w / w.sum()
    pw = lambda d: (d.pow(2) + eps).pow(p / 2)         # |d|^p with a finite gradient at 0
    ds = pw(sp[..., i] - sp[..., j]).mean(1)           # (B, n_v, P) ensemble mean of |X_i - X_j|^p
    dy = pw(yp[..., i] - yp[..., j])
    loss = (dy - ds).pow(2)
    if fair:   # blueprint A-17: the m-member mean ds adds Var(ds) = var_members / m to E[loss], which rewards narrow spread; remove it
        loss = loss - pw(sp[..., i] - sp[..., j]).var(1) / m
    if var_w is None:
        return (loss * w).sum(-1).mean()
    vw = torch.as_tensor(var_w, dtype=loss.dtype, device=loss.device)
    return ((loss * w).sum(-1) * vw).sum(-1).mean() / vw.sum()


CROSS_BANDS = {"u": (5000.0, 12000.0), "v": (5000.0, 12000.0), "T": (1000.0, 5000.0)}   # GX22 source bands (PX4)
CROSS_DST = (14000.0, 18000.0)                                                           # 12-14 km left out: the jet (0j4)
CROSS_LOW_BANDS = {"u": (0.0, 1000.0), "v": (0.0, 1000.0)}                                   # GX22j: v 0-1/1-5 member corr 0.56 vs obs 0.66
CROSS_LOW_DST = (1000.0, 5000.0)


def cross_pairs(n_h=None, vars=None, bands=None, dst_band=None):
    """GX22: column pairs (i, j) of the standardised profile, i in a variable's source band and j in CROSS_DST of the same variable.
    GX22j, opt-in: bands / dst_band replace CROSS_BANDS / CROSS_DST (None = as before)."""
    H = np.asarray(HEIGHTS, float); n_h = n_h or len(H)
    bands, (d0, d1) = bands or CROSS_BANDS, dst_band or CROSS_DST
    dst = np.flatnonzero((H >= d0) & (H <= d1))
    pr = [(PROFILE.index(k) * n_h + i, PROFILE.index(k) * n_h + j)
          for k, (lo, hi) in bands.items() if vars is None or k in vars for i in np.flatnonzero((H >= lo) & (H < hi)) for j in dst]
    return np.array(pr, int).T


def cross_variogram_score(s, y, ci, cj, p=0.5, fair=False, eps=1e-8):
    """GX22: variogram score of order p on the given column pairs only, equal pair weights. s (B, m, D), y (B, D)."""
    pw = lambda d: (d.pow(2) + eps).pow(p / 2)         # |d|^p with a finite gradient at 0, as variogram_score
    dm = pw(s[..., ci] - s[..., cj])                   # (B, m, P)
    loss = (pw(y[..., ci] - y[..., cj]) - dm.mean(1)).pow(2)
    if fair:
        loss = loss - dm.var(1) / s.shape[1]
    return loss.mean()


# dr.37: (variable, band) pairs whose band means are tied; v is counted poleward
CROSS_TIE = (("v", (0.0, 1000.0), "T", (0.0, 1000.0)), ("v", (1000.0, 5000.0), "T", (0.0, 1000.0)), ("u", (5000.0, 12000.0), "T", (1000.0, 5000.0)),
             ("u", (5000.0, 12000.0), "v", (5000.0, 12000.0)), ("u", (0.0, 1000.0), "v", (0.0, 1000.0)))


def tie_bands(x, sgn, n_h):
    """dr.37: standardised profiles (B, ..., D) -> the two sides of every CROSS_TIE pair as band means (B, ..., n_pairs), v times the hemisphere sign (B,)."""
    H = np.asarray(HEIGHTS, float); sg = sgn.to(x.dtype).reshape(-1, *[1] * (x.dim() - 2))
    def bm(k, lo, hi):
        j = PROFILE.index(k) * n_h + np.flatnonzero((H >= lo) & (H <= hi))
        m = x[..., int(j[0]):int(j[-1]) + 1].mean(-1)
        return m * sg if k == "v" else m
    return (torch.stack([bm(a, *b) for a, b, _, _ in CROSS_TIE], -1), torch.stack([bm(c, *d) for _, _, c, d in CROSS_TIE], -1))


def cross_tie_loss(s, y, sgn, n_h):
    """dr.37: cross_corr_loss on the CROSS_TIE band means. s (B, m, D), y (B, D), sgn (B,)."""
    n = len(CROSS_TIE); i = torch.arange(n, device=s.device)
    return cross_corr_loss(torch.cat(tie_bands(s, sgn, n_h), -1), torch.cat(tie_bands(y, sgn, n_h), -1), i, i + n)


def _ydata(ref, y):
    """GX22c: the pre-splice data target when train.py set one for this batch (same shape), else y (as before)."""
    yd = None if ref is None else ref.get("y")
    return y if yd is None or yd.shape != y.shape else yd


def cross_corr_loss(s, y, ci, cj):
    """GX22b: mean over pairs of (corr of member deviations - corr of obs residuals)^2, both pooled over the batch. s (B, m, D), y (B, D).
    The obs side is the target (detached); member correlations pool every case and member around each case's ensemble mean."""
    mu = s.mean(1, keepdim=True)
    d = (s - mu).flatten(0, 1)                                  # (B m, D) member deviations
    r = (y - mu[:, 0]).detach()                                 # (B, D) obs residuals
    def corr(a, b):
        a, b = a - a.mean(0), b - b.mean(0)
        return (a * b).mean(0) / ((a.pow(2).mean(0) * b.pow(2).mean(0)).sqrt() + 1e-6)
    return (corr(d[:, ci], d[:, cj]) - corr(r[:, ci], r[:, cj])).pow(2).mean()


def shear_vec_es(du_s, dv_s, du_y, dv_y):
    """IL-62: energy score of each layer's 2-D shear vector, mean over layers and batch. du_s (B, m, L), du_y (B, L), already scaled."""
    B, m, L = du_s.shape
    x = torch.stack([du_s, dv_s], -1).permute(0, 2, 1, 3).reshape(B * L, m, 2)
    return energy_score_beta(x, torch.stack([du_y, dv_y], -1).reshape(B * L, 2), 1.0)


def twes(xs, xy, ms, my, thr, tau):
    """GX2: threshold-weighted energy score (Allen et al. 2023) with chaining function v(x) = x * sigmoid((maxshear(x) - thr) / tau).
    xs (B, m, K) standardised (u, v) profile samples, xy (B, K) truth, ms (B, m) / my (B,) their max shear. Proper because v is a fixed map."""
    vs = xs * torch.sigmoid((ms - thr) / tau).unsqueeze(-1)
    vy = xy * torch.sigmoid((my - thr) / tau).unsqueeze(-1)
    return energy_score_beta(vs, vy, 1.0) / math.sqrt(xs.shape[-1])


def signature2(path):
    """Depth-2 truncated signature of a piecewise-linear path. path (..., N, c) -> (..., c + c*c): level 1 = total increment,
    level 2 = sum_k (x_{k-1} - x_0) (x) dx_k + 1/2 dx_k (x) dx_k.
    shortcut: depth-2 truncation scored with an energy score, not the full signature-kernel PDE score of arXiv 2510.19110; upgrade if GX1 moves shape."""
    dx = path[..., 1:, :] - path[..., :-1, :]
    rel = path[..., :-1, :] - path[..., :1, :]
    s1 = path[..., -1, :] - path[..., 0, :]
    s2 = torch.einsum("...ka,...kb->...ab", rel, dx) + 0.5 * torch.einsum("...ka,...kb->...ab", dx, dx)
    return torch.cat([s1, s2.flatten(-2)], -1)


def energy_distance(s, t):
    """MF1: energy distance between student samples s (B, m, D) and teacher samples t (B, k, D), without the constant teacher-teacher term:
    E|S - T| - 1/2 E|S - S'|, mean over the batch."""
    m = s.shape[1]
    cross = _norm(s.unsqueeze(2) - t.unsqueeze(1)).mean((1, 2))
    spread = sum(_norm(s[:, i] - s[:, j]) for i in range(m) for j in range(i + 1, m)) / (m * (m - 1) / 2)
    return (cross - spread / 2).mean()


def ssr_loss(s, y, eps=1e-6):
    """GX22g, opt-in: per-column squared log spread-skill ratio. s (B, m, C) members, y (B, C) target.
    Fair spread (unbiased member variance x (1 + 1/m)) vs the batch MSE of the member mean; the skill side is detached, so only the spread moves."""
    m = s.shape[1]
    var = s.var(1, unbiased=True).mean(0) * (1 + 1 / m)
    mse = (s.mean(1) - y).pow(2).mean(0).detach()
    return (torch.log(var + eps) - torch.log(mse + eps)).pow(2).mean()


def make_terms(cfg, tref, norm, device, ps=None, data_ref=None):
    """-> fn(samples, t, s, y) adding every switched-on term, or None. tref: raw training target sample (N, D) in difference space;
    norm: train.py's cm / cs / tm / ts. samples / t are normalised differences, s / y standardised profiles (as in train.score).
    ps: per-column physical sd of the standardised profiles (train.py), needed only by vario_phys.
    data_ref: GX22c (cross_on_data): a dict whose "y", when set by train.py, is the standardised data target before the ft_anchor splice;
    the cross terms score against it (the splice puts an independent init-model draw above the seam, which has no cross-seam coupling)."""
    n_h, n_v = len(HEIGHTS), len(PROFILE)
    n_prof = n_h * n_v
    iu, iv = PROFILE.index("u"), PROFILE.index("v")
    tm_d, ts_d = norm["tm"].to(device), norm["ts"].to(device)
    dz = np.diff(HEIGHTS) / 1000.0
    dref = tref[:, :n_prof].reshape(len(tref), n_v, n_h)[..., 1:]
    out = []

    def diffs(x):                                       # normalised diffs -> raw layer steps (..., n_v, n_h - 1)
        return (x[..., :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).reshape(*x.shape[:-1], n_v, n_h)[..., 1:]

    if cfg.get("vario_weight"):
        w, p, fair = float(cfg["vario_weight"]), float(cfg.get("vario_p", 0.5)), bool(cfg.get("vario_fair", False))
        fl = float(cfg.get("vario_floor_km", 0.0)); zk = np.asarray(HEIGHTS, float) / 1000.0
        ve = float(cfg.get("vario_eps", 1e-8))   # V3 s1.17, opt-in: 1e-4 for fp16 / bf16; 1e-8 = shipped
        vvw = cfg.get("vario_var_weight")   # V3 E3b, opt-in: {var: weight}, unnamed variables 1; None = equal (shipped)
        if vvw is not None:
            bad = set(vvw) - set(PROFILE)
            if bad:
                raise ValueError(f"vario_var_weight: unknown variables {sorted(bad)}")
            vvw = [float(vvw.get(k, 1.0)) for k in PROFILE]
        if cfg.get("vario_phys"):   # GX5 v3, opt-in: pair differences in physical units / the variable's mean level sd (as the t46 score sees them)
            g = torch.as_tensor(ps, dtype=torch.float32, device=device)[:n_prof].reshape(n_v, n_h)
            sc = (g / g.mean(-1, keepdim=True)).reshape(-1)
            out.append(lambda samples, t, s, y: w * variogram_score(s[..., :n_prof] * sc, y[..., :n_prof] * sc, n_v, n_h, p, fair, zk, fl, vvw, ve))
        else:
            out.append(lambda samples, t, s, y: w * variogram_score(s, y, n_v, n_h, p, fair, zk, fl, vvw, ve))
    if cfg.get("cross_vario_weight"):   # GX22, opt-in
        wc, pc, fc = float(cfg["cross_vario_weight"]), float(cfg.get("vario_p", 0.5)), bool(cfg.get("vario_fair", False))
        ci, cj = (torch.as_tensor(a, device=device) for a in cross_pairs(n_h))
        vec = float(cfg.get("vario_eps", 1e-8))
        out.append(lambda samples, t, s, y: wc * cross_variogram_score(s, _ydata(data_ref, y), ci, cj, pc, fc, vec))
    if cfg.get("cross_corr_weight"):   # GX22b, opt-in
        wr = float(cfg["cross_corr_weight"])
        ri, rj = (torch.as_tensor(a, device=device) for a in cross_pairs(n_h, cfg.get("cross_vars")))   # GX22e: cross_vars None = u, v, T
        out.append(lambda samples, t, s, y: wr * cross_corr_loss(s, _ydata(data_ref, y), ri, rj))
    if cfg.get("cross_low_weight"):   # GX22j, opt-in: the cross_corr term on boundary-layer pairs, u/v 0-1 km x 1-5 km
        wl = float(cfg["cross_low_weight"])
        li, lj = (torch.as_tensor(a, device=device) for a in cross_pairs(n_h, None, CROSS_LOW_BANDS, CROSS_LOW_DST))
        out.append(lambda samples, t, s, y: wl * cross_corr_loss(s, _ydata(data_ref, y), li, lj))
    if cfg.get("cross_tie_weight"):   # dr.37, opt-in; no hemisphere sign set (validation) = no term
        wt = float(cfg["cross_tie_weight"])
        def tie(samples, t, s, y):
            sg = None if data_ref is None else data_ref.get("sgn")
            return s.new_zeros(()) if sg is None else wt * cross_tie_loss(s, _ydata(data_ref, y), sg, n_h)
        out.append(tie)
    if cfg.get("ssr_weight"):   # GX22g, opt-in: hold member spread at the ensemble-mean error (counterweight to the cross term's widening)
        wq = float(cfg["ssr_weight"])
        out.append(lambda samples, t, s, y: wq * ssr_loss(s, y))
    if cfg.get("shear_vec_es_weight"):
        w = float(cfg["shear_vec_es_weight"])
        sc = torch.tensor(np.sqrt((dref[:, iu].std(0) ** 2 + dref[:, iv].std(0) ** 2) / 2) + 1e-6, dtype=torch.float32, device=device)

        def sv(samples, t, s, y):
            a, b = diffs(samples), diffs(t)
            return w * shear_vec_es(a[..., iu, :] / sc, a[..., iv, :] / sc, b[..., iu, :] / sc, b[..., iv, :] / sc)
        out.append(sv)
    if cfg.get("twes_weight"):
        w = float(cfg["twes_weight"])
        top = np.flatnonzero(np.asarray(HEIGHTS) <= float(cfg.get("twes_top_m", 18000.0)))
        lay = top[1:] - 1                               # layers fully inside 0-top
        mref = (np.hypot(dref[:, iu], dref[:, iv]) / dz)[:, lay].max(1)
        thr = float(np.quantile(mref, float(cfg.get("twes_q", 0.9))))
        tau = float(cfg.get("twes_tau", 0.1)) * thr
        cols = torch.tensor(np.concatenate([iu * n_h + top, iv * n_h + top]), device=device)
        lay_t, dz_t = torch.tensor(lay, device=device), torch.tensor(dz, dtype=torch.float32, device=device)

        def maxshear(x):
            d = diffs(x)
            return (torch.hypot(d[..., iu, :], d[..., iv, :]) / dz_t)[..., lay_t].amax(-1)

        out.append(lambda samples, t, s, y: w * twes(s[..., cols], y[..., cols], maxshear(samples), maxshear(t), thr, tau))
    if cfg.get("sig_weight"):
        w, st = float(cfg["sig_weight"]), int(cfg.get("sig_stride", 1))
        hz = torch.tensor(np.asarray(HEIGHTS, float)[::st] / float(HEIGHTS[-1]), dtype=torch.float32, device=device)

        def sig(samples, t, s, y):
            def path(x):                                # (..., D) -> (..., N, n_v + 1): the 4 standardised profiles plus height as the time channel
                p = x[..., :n_prof].reshape(*x.shape[:-1], n_v, n_h)[..., ::st].transpose(-1, -2)
                return torch.cat([p, hz.view(*([1] * (p.dim() - 2)), -1, 1).expand(*p.shape[:-1], 1)], -1)
            fs, fy = signature2(path(s)), signature2(path(y))
            return w * energy_score_beta(fs, fy, 1.0) / math.sqrt(fs.shape[-1])
        out.append(sig)
    if cfg.get("b101_weight"):                          # V4 B1-01; score() multiplies the sum by data_weight, which must not touch this term
        from tempest.generator.b101_loss import make_b101
        b101, dw = make_b101(cfg, tref, norm, device), float(cfg.get("data_weight", 1.0))
        out.append(b101 if dw == 1.0 else lambda samples, t, s, y: b101(samples, t, s, y) / dw)
    if not out:
        return None
    return lambda samples, t, s, y: sum(f(samples, t, s, y) for f in out)
