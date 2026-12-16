"""G3 global-style Mode F (GLOBAL_PLAN G3): one forecast corrector for every place and lead.

    python -m tempest.forecast.modeF_global rows  --out data/train/modeF_global_na.npz --box 15 75 -170 -50 [--points 300]
    python -m tempest.forecast.modeF_global train --rows data/train/modeF_global_na.npz --out results/G3/modeF_global.pt
    python -m tempest.forecast.modeF_global score --rows data/train/modeF_global_na.npz --model results/G3/modeF_global.pt \
        --out results/G3/modeF_global_score.csv [--box 31 37 -109 -101]

Rows: WeatherBench2 HRES (data/raw/wb2_hres_global, 2016-2022, levels flipped to the store's 1000 -> 50 hPa order, q -> RH)
at store points whose valid time is the store's hour of that day, against the ERA5 store profile (truth). Each HRES
record is one start / lead; the forecast profile is built with tempest.geo.global_store.profiles (100 m wind = 1.4 x
10 m wind, 2 m dew point from the RH of the lowest level above ground, as tempest.forecast.modeF DEFAULT_BL).
Network: input = DeepSets summary of the M forecast members (member mean, member std, log M; HRES has M = 1 so std = 0
and log M = 0, IFS-ENS M = 51 uses the same weights), the lead (hours / 240), season, solar hour, sin(lat), surface
height, and the climatology prior (tempest.geo.clim_global mean and spread at the place and time, optional).
Output: a Gaussian per column (mean shift of the residual ERA5 - forecast, log spread), trained on the closed-form
Gaussian CRPS. Years: train 2016-2020, validation 2021, score 2022 (G stages never read 2026).
Shipped 2026-12-01 as global mode F (gate PASS): model chosen here (do01, results/MF_global/v4p300_do01.pt), evaluation
and export in tempest.forecast.modeF_global_eval -> models/global/modeF_v1, runtime tempest.output.global_forecast
(docs/results/GLOBAL_MODEF.md).
"""
import argparse
import os

import numpy as np

from tempest.profiles.to_heights import HEIGHTS, PROFILE

D = len(PROFILE) * len(HEIGHTS)
TRAIN, VAL, TEST = (2016, 2020), (2021, 2021), (2022, 2022)
RATIO_100M = 1.4                                    # tempest.forecast.modeF DEFAULT_BL: neutral log law
# BR12 (opt-in ratio100='binned'): ERA5 2019 median |V100|/|V10| by dT = T(300 m AGL) - T(10 m) bin (edges K); 2020 RMSE 1.63 -> 1.25 m/s
R100_EDGES = np.array([-1.0, 0.0, 1.0, 3.0])
R100_BINNED = np.array([1.14, 1.41, 1.49, 1.53, 1.48])


def load_ck(path):
    """audit S2-14: torch.load with weights_only=True; the checkpoints hold tensors, primitives and numpy arrays, so only those numpy globals are allowed."""
    import torch
    from numpy._core.multiarray import _reconstruct
    with torch.serialization.safe_globals([_reconstruct, np.ndarray, np.dtype] + [type(np.dtype(c)) for c in "?bhilqBHILQefdgFDGUSOMm"]):
        return torch.load(path, map_location="cpu", weights_only=True)


def ratio100(m, oro):
    """BR12: stability-binned 100 m / 10 m wind ratio (time, point) from the store-like dict's levels and t2m."""
    from tempest.profiles.to_heights import geometric_height, interp_columns
    agl = geometric_height(m["z"]) - geometric_height(oro * 9.80665)[None, None, :]
    ht = np.concatenate([np.full(agl[:, :1].shape, 2.0), np.where(agl > 0, agl, np.nan)], 1)
    x = np.concatenate([m["t2m"][:, None], m["t"]], 1)
    tt = interp_columns(np.moveaxis(ht, 1, -1), np.moveaxis(x, 1, -1), np.array([10.0, 300.0]))  # (time, point, 2)
    return R100_BINNED[np.digitize(np.nan_to_num(tt[..., 1] - tt[..., 0], nan=-2.0), R100_EDGES)]


def hres_month(h, pts, fix_rh=False, ratio100_mode=None):
    """Decoded HRES month (tempest.geo.global_store.hres) -> store-like dict: levels 1000 -> 50 hPa, z in m2/s2, RH (%).
    fix_rh (blueprint A-1, opt-in): RH over the water/ice mix, so profiles_from_levels' liquid_rh is not applied on top of
    a liquid RH (default False = the double conversion modeF_v1 was trained on; use True at the next Mode F retrain).
    ratio100_mode (BR12, opt-in): 'binned' = stability-binned 100 m wind ratio; None = 1.4 (what modeF_v1 was trained on)."""
    from tempest.geo.global_store import q_to_rh
    from tempest.geo.statics import statics
    lev = np.asarray(h["level"], float)
    o = np.argsort(-lev)                                                              # HRES files run 50 -> 1000 hPa
    t = np.asarray(h["t"])[:, o]
    r = q_to_rh(np.asarray(h["q"])[:, o], t, lev[o][None, :, None], mixed=fix_rh)
    oro = statics(pts["lat"], pts["lon"])["oro_m"]
    return levels_to_store(lev, h["u"], h["v"], h["t"], None, h["z"], h, oro, r_sorted=r, r_mixed=fix_rh, ratio100_mode=ratio100_mode), oro


def levels_to_store(level, u, v, t, r, z, sfc, oro, r_sorted=None, r_mixed=False, ratio100_mode=None):
    """Pressure-level forecast (time, level, point) in any level order + surface dict (u10, v10, t2m, sp; time, point)
    -> store-like dict (levels 1000 -> 50 hPa, z in m2/s2, RH %, u100 = 1.4 x u10, d2m from the lowest level above ground).
    One conversion for the archive rows (hres_month) and a live forecast (R7: the same numbers in both)."""
    lev = np.asarray(level, float)
    o = np.argsort(-lev)
    m = {k: np.asarray(a)[:, o] for k, a in (("u", u), ("v", v), ("t", t), ("z", z))}
    m["r"] = np.asarray(r)[:, o] if r_sorted is None else r_sorted
    m["level"] = lev[o]
    for k in ("u10", "v10", "t2m", "sp"):
        m[k] = np.asarray(sfc[k])
    k = RATIO_100M if ratio100_mode is None else ratio100(m, oro)
    m["u100"], m["v100"] = k * m["u10"], k * m["v10"]
    # 2 m dew point: the dew point depression of the lowest level above ground, put on t2m (DEFAULT_BL dpd_a 0, b 1)
    from tempest.forecast.modeF import _td_from_rh
    agl = m["z"] / 9.80665 - oro[None, None, :]
    low = np.where(agl > 0, agl, np.inf).argmin(1)                                   # (n, P)
    tl = np.take_along_axis(m["t"], low[:, None], 1)[:, 0]
    rl = np.take_along_axis(m["r"], low[:, None], 1)[:, 0]
    if r_mixed:                                                                      # audit D1-002: a water/ice RH (fix_rh) must go liquid before the Magnus (liquid) dew point
        from tempest.profiles.to_heights import liquid_rh
        rl = liquid_rh(tl, rl)
    m["d2m"] = m["t2m"] - np.clip(tl - _td_from_rh(tl, rl), 0.0, 60.0)
    return m


def rows(first=2016, last=2022, box=None, points=300, seed=0, hres_store=None, store=None, log=print, fix_rh=False, ratio100_mode=None,
         lag=False, lag_h=None):
    """-> dict(fc (n, D), obs (n, D), lead_h, valid, lat, lon, oro, year) for random store points per matched record.
    lag (BR13, opt-in): also fc_lag (n, D) = the previous run (start - 12 h, lead + 12 h, same valid time and points, same month file)
    and has_lag; where that run is missing or not finite fc_lag = fc and has_lag = False. Same records and rng draws as lag=False.
    lag_h (BR13c, opt-in): run spacing in hours for the lag lookup (None = LAG_H = 12; 24 = the run a day earlier)."""
    from tempest.geo import global_store as gs
    from tempest.geo import points as gp
    hres_store, store = hres_store or gs.HRES, store or gs.STORE
    pts = gs.points(store)
    with np.load(os.path.join(hres_store, "points.npz")) as d:
        if not (np.allclose(d["lat"], pts["lat"]) and np.allclose(d["lon"], pts["lon"])):
            raise ValueError("HRES and ERA5 global stores hold different point sets")
    idx = gp.select(pts, tuple(box) if box else None)
    rng = np.random.default_rng(seed)
    out, cache = [], {}
    for f in sorted(os.listdir(hres_store)):
        if len(f) != 10 or not f[:6].isdigit() or not first <= int(f[:4]) <= last:
            continue
        h = gs.hres(f[:6], hres_store)
        m, oro = hres_month(h, pts, fix_rh, ratio100_mode)
        runs = {(s_, l_): k for k, (s_, l_) in enumerate(zip(np.asarray(h["start"], "datetime64[h]").tolist(), np.asarray(h["lead_h"]).tolist()))}
        for i, vt in enumerate(np.asarray(h["valid"], "datetime64[h]")):
            name = str(vt.astype("datetime64[M]"))
            if name not in cache:
                cache.clear()
                p = os.path.join(store, f"{name}.npz")
                cache[name] = gs.month(name, store, clip_rh=not fix_rh) if os.path.exists(p) else None   # fix_rh: both sides on one RH convention (blueprint A-1 + A-4)
            e = cache[name]
            if e is None:
                continue
            j = np.flatnonzero(np.asarray(e["valid_time"], "datetime64[h]") == vt)
            if not len(j):
                continue                                                              # the store holds another hour that day
            p = rng.choice(idx, min(points, len(idx)), replace=False)
            fc, _ = gs.profiles(m, pts, p, t=slice(i, i + 1), oro_m=oro[p])
            ob, _ = gs.profiles(e, pts, p, t=slice(j[0], j[0] + 1), oro_m=oro[p])
            out.append(dict(fc=np.concatenate([fc[v][0] for v in PROFILE], -1), obs=np.concatenate([ob[v][0] for v in PROFILE], -1),
                            lead_h=np.full(len(p), h["lead_h"][i], np.int16), valid=np.full(len(p), vt),
                            lat=pts["lat"][p], lon=pts["lon"][p], oro=oro[p]))
            if lag:
                LH = LAG_H if lag_h is None else int(lag_h)
                k = runs.get(((np.datetime64(h["start"][i], "h") - np.timedelta64(LH, "h")).tolist(), int(h["lead_h"][i]) + LH))
                fl = out[-1]["fc"]
                if k is not None:
                    pl, _ = gs.profiles(m, pts, p, t=slice(k, k + 1), oro_m=oro[p])
                    fl = np.concatenate([pl[v][0] for v in PROFILE], -1)
                hl = np.isfinite(fl).all(1) & (k is not None)
                out[-1].update(fc_lag=np.where(hl[:, None], fl, out[-1]["fc"]), has_lag=hl)
        log(f"{f[:6]}: {sum(len(q['lat']) for q in out):,} rows")
    if not out:
        raise FileNotFoundError(f"no HRES record in {hres_store} matches a store hour in {first}-{last}")
    r = {k: np.concatenate([q[k] for q in out]) for k in out[0]}
    ok = np.isfinite(r["fc"]).all(1) & np.isfinite(r["obs"]).all(1)
    r = {k: v[ok] for k, v in r.items()}
    r["year"] = r["valid"].astype("datetime64[Y]").astype(int) + 1970
    return r


LAG_H = 12                                               # BR13: HRES runs every 12 h (start spacing in the WB2 archive)


def members_of(r, lag=False):
    """BR13: (n, 2, D) members [fc, fc_lag] for a lag checkpoint, None (= the single forecast) otherwise."""
    if not lag:
        return None
    if "fc_lag" not in r:
        raise ValueError("a lag checkpoint (BR13) needs rows built with --lag (fc_lag)")
    return np.stack([r["fc"], r["fc_lag"]], 1)


def lag_inputs(r, lag=False, clim=None, lead_basis=()):
    """BR13 inputs. lag False / True: inputs() on members_of (True = BR13a two-member summary). lag "delta" (BR13b, opt-in):
    the one-member inputs plus the signed previous-run change fc_lag - fc (0 where no lag run), so fc itself stays visible
    (BR13a hid it in the member mean while the target is obs - fc: +4 % CRPS on val 2021).
    lead_basis (A1, opt-in): time scales T (h); appends 1 - exp(-lead / T) per T, a bounded lead code that saturates past ~3T
    (the plain lead / 240 is unbounded in spirit). () = the original inputs."""
    X = inputs(r, members_of(r, lag), clim=clim) if lag != "delta" else \
        np.concatenate([inputs(r, clim=clim), members_of(r, True)[:, 1] - r["fc"]], 1).astype(np.float32)
    return np.concatenate([X, lead_feats(r["lead_h"], lead_basis)], 1) if lead_basis else X


def lead_feats(lead_h, basis):
    """A1: (n, len(basis)) bounded lead basis 1 - exp(-lead_h / T)."""
    L = np.asarray(lead_h, np.float32)[:, None]
    return (1.0 - np.exp(-L / np.asarray(basis, np.float32)[None])).astype(np.float32)


def summary(members):
    """(n, M, F) forecast members -> (n, 2F + 1) DeepSets summary: member mean, member std, log M (M = 1 -> std 0)."""
    x = np.asarray(members, np.float32)
    return np.concatenate([x.mean(1), x.std(1), np.full((len(x), 1), np.log(x.shape[1]), np.float32)], 1)


def inputs(r, members=None, clim=None, chunk=200_000):
    """Network inputs. members (n, M, D) defaults to the single HRES forecast r["fc"].
    T58: built in row chunks into one float32 array. Every column is row-wise, so this equals the one-shot build (checked bit-for-bit);
    the one-shot build of p300 + clim needed ~10 GB of temporaries."""
    n = len(r["lat"])
    if n <= chunk:
        return _inputs(r, members, clim)
    out = None
    for i in range(0, n, chunk):
        s = slice(i, i + chunk)
        x = _inputs({k: r[k][s] for k in ("valid", "lat", "lon", "lead_h", "oro", "fc")}, None if members is None else members[s], clim)
        if out is None:
            out = np.empty((n, x.shape[1]), np.float32)
        out[s] = x
    return out


def _inputs(r, members=None, clim=None):
    t = np.asarray(r["valid"], "datetime64[h]")
    doy = (t - t.astype("datetime64[Y]")).astype("timedelta64[D]").astype(float)
    sh = (t.astype(np.int64) % 24 + np.asarray(r["lon"], float) / 15.0) % 24
    a, b = 2 * np.pi * doy / 365.25, 2 * np.pi * sh / 24
    head = np.stack([np.asarray(r["lead_h"], float) / 240.0, np.sin(a), np.cos(a), np.sin(b), np.cos(b),
                     np.sin(np.radians(r["lat"])), np.asarray(r["oro"], float) / 1e3], 1)
    parts = [head, summary(r["fc"][:, None] if members is None else members)]
    if clim is not None:
        from tempest.geo import clim_global as cg
        mu, sd = cg.predict(clim, r["lat"], r["lon"], t)
        k = len(PROFILE) * len(HEIGHTS)                                              # the profile columns; t2m / sp / rh2m not used
        parts += [mu[:, :k], np.log(np.maximum(sd[:, :k], 1e-3))]
    return np.concatenate(parts, 1).astype(np.float32)


def crps_gauss(mu, sd, y):
    """Closed-form CRPS of N(mu, sd^2) at y (numpy or torch)."""
    if isinstance(mu, np.ndarray):
        from scipy.stats import norm
        z = (y - mu) / sd
        return sd * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))
    import torch
    z = (y - mu) / sd
    n = torch.distributions.Normal(0.0, 1.0)
    return sd * (z * (2 * n.cdf(z) - 1) + 2 * torch.exp(n.log_prob(z)) - 1 / np.sqrt(np.pi))


def crps_cgauss(mu, sd, y, lo, hi):
    """B4: closed-form CRPS of N(mu, sd^2) censored to [lo, hi] (point masses at the bounds) at y in [lo, hi] (numpy or torch).
    CRPS / sd = G(z) - G(a) + G(-z) - G(-b), G(s) = s Phi(s)^2 + 2 phi(s) Phi(s) - Phi(s sqrt 2) / sqrt(pi); lo, hi = -inf, inf gives crps_gauss."""
    if isinstance(mu, np.ndarray):
        from scipy.stats import norm
        cdf, pdf, mx, mn = norm.cdf, norm.pdf, np.maximum, np.minimum
    else:
        import torch
        cdf, pdf = torch.special.ndtr, lambda t: torch.exp(-0.5 * t * t) / np.sqrt(2 * np.pi)
        mx, mn = torch.maximum, torch.minimum

    def G(t):
        c = cdf(t)
        if isinstance(t, np.ndarray):
            with np.errstate(invalid="ignore"):   # t = +-inf: t Phi^2 -> 0 (limit), inf * 0 is masked
                tcc = np.where(np.isfinite(t), t * c * c, 0.0)
        else:                                     # audit S2-07: same +-inf guard on the torch path
            tcc = torch.where(torch.isfinite(t), t * c * c, torch.zeros_like(c))
        return tcc + 2 * pdf(t) * c - cdf(t * np.sqrt(2)) / np.sqrt(np.pi)
    a, b = (lo - mu) / sd, (hi - mu) / sd
    z = mn(mx((y - mu) / sd, a), b)
    return sd * (G(z) - G(a) + G(-z) - G(-b))


def _net(n_in, width, depth, dropout=0.0, gate=None, noise=0, conv=0):
    """gate (T57c, opt-in): a dict with xm, xs, ys -> wrap the MLP in _LeadGate (needs the clim prior columns).
    noise (FC5a, opt-in): engression net, inputs + `noise` N(0, 1) columns -> one residual sample (D) instead of mean / log sd (2D)."""
    import torch.nn as nn
    layers, w = [], n_in + noise
    for _ in range(depth):
        layers += [nn.Linear(w, width), nn.SiLU()] + ([nn.Dropout(dropout)] if dropout else [])
        w = width
    net = nn.Sequential(*layers, nn.Linear(w, D if noise else 2 * D))
    if conv:
        return _conv_cls()(net, n_in, conv)
    return net if gate is None else _LeadGate(net, gate["xm"], gate["xs"], gate["ys"], bool(gate.get("gate_noclim")))


def _conv_cls():
    import torch
    import torch.nn as nn

    class ConvPlus(nn.Module):
        """B1 (opt-in): the MLP plus a vertical 1-D conv branch over the height columns. Per-height channels = the per-column input
        blocks (fc mean, fc std, and the clim mu / log sd when present) x 4 variables; every other input (head, log M, extras) is
        projected and added at each height. 4 conv layers (kernel 5, per-height LayerNorm); the last 1x1 layer starts at 0, so the
        net starts as the plain MLP."""
        def __init__(self, mlp, n_in, c):
            super().__init__()
            nv, nh = len(PROFILE), len(HEIGHTS)
            self.blocks = [7, 7 + D] + ([8 + 2 * D, 8 + 3 * D] if n_in >= 8 + 4 * D else [])
            per = set(j for b in self.blocks for j in range(b, b + D))
            self.register_buffer("rest", torch.as_tensor([j for j in range(n_in) if j not in per], dtype=torch.long))
            self.mlp, self.nv, self.nh = mlp, nv, nh
            self.inp = nn.Conv1d(nv * len(self.blocks), c, 5, padding=2)
            self.scal = nn.Linear(len(self.rest), c)
            self.convs = nn.ModuleList(nn.Conv1d(c, c, 5, padding=2) for _ in range(3))
            self.norms = nn.ModuleList(nn.LayerNorm(c) for _ in range(4))
            self.out = nn.Conv1d(c, 2 * nv, 1)
            nn.init.zeros_(self.out.weight); nn.init.zeros_(self.out.bias)

        def forward(self, xn):
            per = torch.cat([xn[:, b:b + D].reshape(-1, self.nv, self.nh) for b in self.blocks], 1)   # (n, nv * blocks, nh); -1 keeps the batch dynamic in the ONNX export (0nw)
            h = self.inp(per) + self.scal(xn[:, self.rest])[:, :, None]
            act = lambda h, k: nn.functional.silu(self.norms[k](h.transpose(1, 2)).transpose(1, 2))
            h = act(h, 0)
            for k, cv in enumerate(self.convs):
                h = h + act(cv(h), k + 1)
            o = self.out(h)                                                     # (n, 2 nv, nh): mu per var, then log sd per var
            return self.mlp(xn) + o.reshape(-1, 2 * D)
    return ConvPlus


def _lead_gate_cls():
    import torch
    import torch.nn as nn

    class LeadGate(nn.Module):
        """T57c: blend the MLP's standardised residual mean and log sd toward the climatology prior's, by a learned per-column
        g = sigmoid(a + b * lead/240 h). Starts at g ~ .02 (≈ the plain net). Raw inputs are rebuilt from the normalised ones (x xs + xm),
        so train() / predict() feed it exactly as the plain net. Column layout from inputs(): head 7 | fc mean D | fc std D | log M | clim mu D | clim log sd D."""
        def __init__(self, net, xm, xs, ys, noclim=False):
            super().__init__()
            self.noclim = noclim   # A2, opt-in: the trunk sees the clim prior columns as constants (0 = their training mean), only the gate blends it in
            if len(xm) != 7 + 4 * D + 1:
                raise ValueError("the lead gate needs the clim prior inputs (train with --clim, single-forecast summary)")
            self.net = net
            for k, v in (("xm", xm), ("xs", xs), ("ys", ys)):
                self.register_buffer(k, torch.as_tensor(np.asarray(v, np.float32)))
            self.a = nn.Parameter(torch.full((2 * D,), -4.0))
            self.b = nn.Parameter(torch.zeros(2 * D))

        def forward(self, xn):
            x = xn * self.xs + self.xm
            o = self.net(torch.cat([xn[:, :8 + 2 * D], torch.zeros_like(xn[:, 8 + 2 * D:])], 1) if self.noclim else xn)
            fc, mc, lc = x[:, 7:7 + D], x[:, 8 + 2 * D:8 + 3 * D], x[:, 8 + 3 * D:8 + 4 * D]
            prior = torch.cat([(mc - fc) / self.ys, lc - torch.log(self.ys)], 1)   # obs ~ N(mc, sc^2) -> residual obs - fc, standardised
            g = torch.sigmoid(self.a + self.b * x[:, :1])
            return o + g * (prior - o)
    return LeadGate


def _LeadGate(net, xm, xs, ys, noclim=False):
    return _lead_gate_cls()(net, xm, xs, ys, noclim)


def _clim_years_ok(clim):
    """Blueprint item 12: a climatology prior fitted on the validation / test years leaks them into the inputs."""
    if clim is not None and ("last" not in clim or int(clim["last"]) > TRAIN[1]):
        raise ValueError(f"the clim table must be fitted on years <= {TRAIN[1]} (clim_global fit --last-year {TRAIN[1]}); it has last = {clim.get('last', 'unknown')}")


def col_weight_spec(spec):
    """'VAR:LO-HI:W[,...]' (heights in m, LO <= h < HI) -> (D,) weights, 1 elsewhere (as scripts/global/dp6_gefs.col_weight)."""
    w = np.ones(len(PROFILE) * len(HEIGHTS), np.float32)
    for part in spec.split(","):
        v, rng_, x = part.split(":")
        lo, hi = (float(q) for q in rng_.split("-"))
        c = np.flatnonzero((HEIGHTS >= lo) & (HEIGHTS < hi))
        if not len(c) or v not in PROFILE:
            raise ValueError(f"col-weight: bad part {part!r}")
        w[PROFILE.index(v) * len(HEIGHTS) + c] = float(x)
    return w


def train(r, out, clim=None, width=512, depth=3, epochs=30, lr=1e-3, batch=2048, device=None, seed=0, log=print, cosine=False,
          dropout=0.0, wd=1e-4, nll_weight=0.0, lead_gate=False, engression=0, engression_base=None, lag=False,
          lead_basis=(), init=None, freeze=0, gate_noclim=False, col_weight=None, swa=0, conv=0, tail_weight=0.0, rh_bounded=False):
    """cosine=True: learning rate decays to 0 over the epochs (per step); default False = the constant rate.
    dropout / wd: regularisation (defaults = the original net and AdamW weight decay).
    nll_weight (T41): add w x the Gaussian log score (standardised) to the training CRPS; it punishes a too-narrow sd far harder than CRPS
    (mode F cov90 .85-.89). 0 = the original loss. Model selection stays on validation CRPS.
    engression (FC5a, opt-in): K > 0 noise inputs; the net outputs one residual sample per noise draw (non-Gaussian, one noise vector per row
    so the columns of a sampled profile stay coherent), trained on the fair two-sample CRPS per column; validation = fair 8-sample CRPS.
    engression_base (FC5a-c, opt-in): a Gaussian checkpoint trained on the same rows, frozen; samples = its mean + its sd x the net's output,
    so the net learns only a non-Gaussian standardised shape (N(0, 1) output = the base model).
    lag (BR13, opt-in): the DeepSets summary sees two members, this run and the previous run (rows built with --lag).
    lead_basis (A1, opt-in): bounded lead inputs, see lag_inputs.
    init (C1, opt-in): a plain Gaussian checkpoint with the same inputs and shape (e.g. trained on HRES rows); the net starts from its
    weights and keeps its input / output scaling (xm, xs, ys), so this is a fine-tune. freeze k: the first k hidden layers stay fixed.
    gate_noclim (A2, opt-in, needs lead_gate): the trunk does not see the clim prior (no crosstalk into other columns); the gate alone uses it.
    col_weight (F2, opt-in): (D,) per-column training-loss weights (e.g. up-weight T 1-5 km); None = equal. Validation stays unweighted.
    swa (B5, opt-in): k > 0 -> also average the weights of the last k epochs; that average is kept if its validation CRPS is lower.
    conv (B1, opt-in): C > 0 channels of a vertical 1-D conv branch added to the MLP (see _conv_cls).
    tail_weight (F1, opt-in): add w x the mean pinball loss at the Gaussian quantiles alpha = .02 .05 .1 .9 .95 .98 (a proper
    quantile-weighted CRPS term that stresses the tails); 0 = the original loss. Validation stays plain CRPS.
    rh_bounded (B4, opt-in): the RH columns are scored (training loss and validation) by the CRPS of the Gaussian censored to
    RH in [0, 100] % (the tool clips RH draws), so mass the net puts outside the bounds is not paid for; False = the original loss."""
    import torch
    torch.manual_seed(seed)
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    _clim_years_ok(clim)
    if tail_weight and engression:
        raise ValueError("tail_weight (F1) is for the Gaussian head")
    if conv and (lead_gate or engression):
        raise ValueError("conv (B1) is for the plain Gaussian net (no lead_gate / engression)")
    if init is not None and (init.get("conv", 0) not in (0, conv) or (conv and freeze)):
        # B1+C1 stack (opt-in): a plain or same-conv checkpoint can start a conv net; freeze counts MLP layers only, so not with conv
        raise ValueError("init (C1) with conv (B1): the checkpoint must be plain or have the same conv, and freeze must be 0")
    if gate_noclim and not lead_gate:
        raise ValueError("gate_noclim (A2) needs lead_gate")
    if swa and engression:
        raise ValueError("swa (B5) is for the Gaussian head")
    if rh_bounded and engression:
        raise ValueError("rh_bounded (B4) is for the Gaussian head")
    if swa < 0 or swa > epochs:
        raise ValueError("swa must be in 0..epochs")
    if lead_gate and clim is None:
        raise ValueError("lead_gate (T57c) blends toward the clim prior: pass clim")
    if engression and (lead_gate or nll_weight):
        raise ValueError("engression (FC5a) has no Gaussian head: lead_gate / nll_weight do not apply")
    if engression_base is not None and (not engression or engression_base.get("engression") or engression_base.get("lead_gate")):
        raise ValueError("engression_base (FC5a-c) is a plain Gaussian checkpoint and needs engression > 0")
    tr = (r["year"] >= TRAIN[0]) & (r["year"] <= TRAIN[1])
    va = (r["year"] >= VAL[0]) & (r["year"] <= VAL[1])
    if not tr.any() or not va.any():
        raise ValueError(f"need rows in the train years {TRAIN} and the validation years {VAL}")
    # T58 memory: inputs() is row-wise, so per-split inputs == inputs(r)[tr] exactly, without the full (n, F) matrix (6.8 GB on p300 + clim)
    part = lambda m: {k: r[k][m] for k in ("valid", "lat", "lon", "lead_h", "oro", "fc") + (("fc_lag",) if lag else ())}
    Xtr, Xva = (lag_inputs(q, lag, clim, lead_basis) for q in (part(tr), part(va)))
    Ytr, Yva = ((r["obs"][m] - r["fc"][m]).astype(np.float32) for m in (tr, va))
    n_in = Xtr.shape[1]
    cols = lambda f: np.concatenate([f(Xtr[:, j:j + 32]) for j in range(0, n_in, 32)])   # T58: per column block = whole (bit-equal), no full-size temporary
    xs = cols(lambda a: a.std(0))
    xm, xs = cols(lambda a: a.mean(0)), np.where(xs < 1e-6, 1.0, xs + 1e-6)   # blueprint A-23: a column constant in training (e.g. spread at M=1) is 0 there either way; /1e-6 blew up later inputs
    ys = Ytr.std(0) + 1e-6
    base = None
    if engression_base is not None:
        b = engression_base
        ok = (xs != 1.0) & (np.asarray(b["xs"]) > 1e-6)   # pre-A-23 bases keep xs = 1e-6 on training-constant columns (0 after scaling either way)
        if b["n_in"] != n_in or not (np.allclose(b["xm"], xm) and np.allclose(np.asarray(b["xs"])[ok], xs[ok]) and np.allclose(b["ys"], ys)):
            raise ValueError("engression_base was trained on other rows / inputs (n_in, xm, xs or ys differ)")
        xm, xs, ys = (np.asarray(b[k], np.float32) for k in ("xm", "xs", "ys"))   # the base's own scaling, so both nets see one input
        base = _base_net(b).to(device)
    if init is not None:
        if engression or lead_gate or init.get("engression") or init.get("lead_gate"):
            raise ValueError("init (C1) fine-tunes a plain Gaussian checkpoint into a plain Gaussian net")
        if (init["n_in"], init["width"], init["depth"]) != (n_in, width, depth) or bool(init.get("clim")) != (clim is not None) \
                or init.get("lag", False) != lag or tuple(init.get("lead_basis", ())) != tuple(lead_basis):
            raise ValueError("init (C1) checkpoint has other inputs or shape (n_in, width, depth, clim, lag or lead_basis differ)")
        xm, xs, ys = (np.asarray(init[k], np.float32) for k in ("xm", "xs", "ys"))
    elif freeze:
        raise ValueError("freeze needs init")
    net = _net(n_in, width, depth, dropout, dict(xm=xm, xs=xs, ys=ys, gate_noclim=gate_noclim) if lead_gate else None, engression, conv).to(device)
    cw = None
    if col_weight is not None:
        cw = np.asarray(col_weight, np.float32)
        if cw.shape != (D,) or not (np.isfinite(cw).all() and (cw > 0).all()):
            raise ValueError(f"col_weight must be ({D},) finite and > 0")
        cw = torch.as_tensor(cw / cw.mean(), device=device)
    if init is not None:
        if conv and not init.get("conv"):
            net.mlp.load_state_dict(init["state"])   # B1+C1: plain MLP into the conv net; the zero conv head keeps its output unchanged
        else:
            net.load_state_dict(init["state"])
        lin = [] if conv else [m for m in net if isinstance(m, torch.nn.Linear)]
        if freeze and freeze >= len(lin):
            raise ValueError(f"freeze {freeze}: the net has only {len(lin) - 1} hidden layers")
        for m in lin[:freeze]:
            m.requires_grad_(False)
    opt = torch.optim.AdamW([p for p in net.parameters() if p.requires_grad], lr=lr, weight_decay=wd)
    steps = epochs * -(-int(tr.sum()) // batch)
    sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps) if cosine else None
    t = lambda a: torch.as_tensor(a, device=device)
    for a in (Xtr, Xva):   # in place: the same float32 values as (X[tr] - xm) / xs, one copy fewer
        a -= xm
        a /= xs
    rh = slice(PROFILE.index("RH") * len(HEIGHTS), (PROFILE.index("RH") + 1) * len(HEIGHTS))
    if rh_bounded:   # B4: standardised residual bounds lo = (0 - fc) / ys, hi = (100 - fc) / ys on the RH columns
        Ft, Fv = (t(np.ascontiguousarray(r["fc"][m][:, rh], np.float32)) for m in (tr, va))
        ysr = t(ys[rh].astype(np.float32))

    def _crps(mu_, sd_, y_, F_):
        c = crps_gauss(mu_, sd_, y_)
        if rh_bounded:
            c = torch.cat([c[:, :rh.start], crps_cgauss(mu_[:, rh], sd_[:, rh], y_[:, rh], -F_ / ysr, (100.0 - F_) / ysr), c[:, rh.stop:]], 1)
        return c
    Xt, Yt = t(Xtr), t(Ytr / ys)
    Xv, Yv = t(Xva), t(Yva / ys)
    del Xtr, Xva, Ytr, Yva
    best, state = np.inf, None
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(len(Xt), device=device)
        for i in range(0, len(Xt), batch):
            b = perm[i:i + batch]
            if engression:
                xb = Xt[b].repeat(2, 1)
                s1, s2 = _loc_scale(base, xb, net(torch.cat([xb, torch.randn(len(xb), engression, device=device)], 1))).chunk(2)
                loss = (0.5 * ((s1 - Yt[b]).abs() + (s2 - Yt[b]).abs()) - 0.5 * (s1 - s2).abs()).mean()
            else:
                o = net(Xt[b])
                sd_ = torch.exp(o[:, D:].clamp(-7, 5))
                c_ = _crps(o[:, :D], sd_, Yt[b], Ft[b] if rh_bounded else None)
                loss = (c_ * cw).mean() if cw is not None else c_.mean()
            if tail_weight and not engression:
                loss = loss + tail_weight * _tail_pinball(o[:, :D], sd_, Yt[b])
            if nll_weight and not engression:
                loss = loss + nll_weight * (0.5 * ((Yt[b] - o[:, :D]) / sd_) ** 2 + torch.log(sd_)).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            if sch:
                sch.step()
        net.eval()
        with torch.no_grad():
            if engression:
                g = torch.Generator(device=device).manual_seed(1)
                v = float(torch.cat([_ens_crps_t(_draw_t(net, Xv[i:i + 4096], 8, engression, g, base), Yv[i:i + 4096])
                                     for i in range(0, len(Xv), 4096)]).mean())
            else:
                o = torch.cat([net(Xv[i:i + 16384]) for i in range(0, len(Xv), 16384)])
                v = float(_crps(o[:, :D], torch.exp(o[:, D:].clamp(-7, 5)), Yv, Fv if rh_bounded else None).mean())
        log(f"epoch {ep}: train {float(loss.detach()):.4f} val {v:.4f}")
        if v < best:
            best, state = v, {k: x.detach().cpu().clone() for k, x in net.state_dict().items()}
        if swa and ep >= epochs - swa:
            cur = {k: x.detach().cpu().double() for k, x in net.state_dict().items()}
            avg = cur if ep == epochs - swa else {k: avg[k] + (cur[k] - avg[k]) / (ep - (epochs - swa) + 1) for k in cur}
    swa_val = None
    if swa:
        keep = {k: x.detach().cpu().clone() for k, x in net.state_dict().items()}
        net.load_state_dict({k: avg[k].to(keep[k].dtype) for k in avg})
        net.eval()
        with torch.no_grad():
            o = torch.cat([net(Xv[i:i + 16384]) for i in range(0, len(Xv), 16384)])
            swa_val = float(_crps(o[:, :D], torch.exp(o[:, D:].clamp(-7, 5)), Yv, Fv if rh_bounded else None).mean())
        log(f"swa (last {swa} epochs): val {swa_val:.4f} vs best epoch {best:.4f}")
        if swa_val < best:
            best, state = swa_val, {k: x.detach().cpu().clone() for k, x in net.state_dict().items()}
        net.load_state_dict(keep)
    ck = dict(state=state, n_in=n_in, width=width, depth=depth, cosine=bool(cosine), dropout=float(dropout), wd=float(wd), nll_weight=float(nll_weight), lead_gate=bool(lead_gate), engression=int(engression), base=None if base is None else {k: engression_base[k] for k in ("state", "n_in", "width", "depth", "dropout")}, xm=xm, xs=xs, ys=ys, val_crps=best,
              clim=bool(clim is not None), years=dict(train=TRAIN, val=VAL, test=TEST), **({"lag": lag} if lag else {}),
              **({"lead_basis": tuple(float(x) for x in lead_basis)} if lead_basis else {}), **({"init_freeze": int(freeze), "init_val_crps": init.get("val_crps")} if init is not None else {}),
              **({"gate_noclim": True} if gate_noclim else {}), **({"col_weight": np.asarray(col_weight, np.float32)} if col_weight is not None else {}),
              **({"swa": int(swa), "swa_val": swa_val} if swa else {}), **({"conv": int(conv)} if conv else {}),
              **({"tail_weight": float(tail_weight)} if tail_weight else {}), **({"rh_bounded": True} if rh_bounded else {}))
    if state is None:                                    # audit D1-007: every validation CRPS was NaN: no weights to save
        raise RuntimeError("no finite validation CRPS was recorded; nothing saved")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    torch.save(ck, out)
    return ck


TAIL_Z = (-2.053749, -1.644854, -1.281552, 1.281552, 1.644854, 2.053749)   # Phi^-1 of .02 .05 .1 .9 .95 .98
TAIL_A = (0.02, 0.05, 0.10, 0.90, 0.95, 0.98)


def _tail_pinball(mu, sd, y):
    """F1: mean pinball loss of the Gaussian tail quantiles mu + sd z_alpha (torch)."""
    import torch
    out = 0.0
    for a, z in zip(TAIL_A, TAIL_Z):
        e = y - (mu + sd * z)
        out = out + torch.maximum(a * e, (a - 1) * e).mean()
    return out / len(TAIL_Z)


def _base_net(b):
    """FC5a-c: the frozen Gaussian base of an engression checkpoint, eval mode."""
    net = _net(b["n_in"], b["width"], b["depth"], b.get("dropout", 0.0))
    net.load_state_dict(b["state"])
    for p in net.parameters():
        p.requires_grad_(False)
    return net.eval()


def _loc_scale(base, xn, z):
    """z (rows, D) standardised shape -> base mean + base sd x z (base None: z unchanged)."""
    import torch
    if base is None:
        return z
    with torch.no_grad():
        o = base(xn)
    return o[:, :D] + torch.exp(o[:, D:].clamp(-7, 5)) * z


def _draw_t(net, xn, m, k, g, base=None):
    """Engression: normalised inputs (n, F) -> m samples (n, m, D), one noise vector per row and sample."""
    import torch
    xb = xn.repeat_interleave(m, 0)
    z = torch.randn(len(xb), k, device=xn.device, generator=g)
    return _loc_scale(base, xb, net(torch.cat([xb, z], 1))).view(len(xn), m, -1)


def _ens_crps_t(x, y):
    """Fair ensemble CRPS (n, D) of samples x (n, m, D) at y (n, D): E|X - y| - E|X - X'| / 2 over distinct pairs."""
    import torch
    m = x.shape[1]
    a = (x - y[:, None]).abs().mean(1)
    w = (2 * torch.arange(1, m + 1, device=x.device, dtype=x.dtype) - m - 1)[None, :, None]   # sum_ij |xi - xj| = 2 sum_i (2i - m - 1) x_(i)
    return a - (w * torch.sort(x, 1).values).sum(1) / (m * (m - 1))


def sample(ck, X, m=50, seed=0, chunk=8192):
    """FC5a engression checkpoint -> (n, m, D) samples of the residual ERA5 - forecast in physical units."""
    import torch
    if not ck.get("engression"):
        raise ValueError("sample() needs an engression checkpoint (train --engression K); Gaussian ones use predict()")
    net = _net(ck["n_in"], ck["width"], ck["depth"], ck.get("dropout", 0.0), None, ck["engression"])
    net.load_state_dict(ck["state"])
    net.eval()
    base = _base_net(ck["base"]) if ck.get("base") else None
    g = torch.Generator().manual_seed(seed)
    out = np.empty((len(X), m, D), np.float32)
    with torch.no_grad():
        for i in range(0, len(X), chunk):
            xn = torch.as_tensor((X[i:i + chunk] - ck["xm"]) / ck["xs"], dtype=torch.float32)
            out[i:i + chunk] = _draw_t(net, xn, m, ck["engression"], g, base).numpy() * ck["ys"]
    if ck.get("rep_sd") is not None:   # RK2c, opt-in: independent balloon representativeness noise per member
        out += np.random.default_rng(seed + 7919).standard_normal(out.shape).astype(np.float32) * np.asarray(ck["rep_sd"], np.float32)
    a = float(ck.get("inflate", 1.0))   # BR13g, opt-in: scale member deviations from their own mean (BR13f: a 1.1 -0.05..-0.12 % CRPS, val 2021)
    if a != 1.0:
        mu = out.mean(1, keepdims=True)
        out = mu + a * (out - mu)
    return out


def ens_stats(ck, X, y, m=50, seed=0, chunk=2048):
    """FC5a: -> fair CRPS (n, D), sample mean, sample sd of an engression checkpoint at residuals y, built in row chunks (memory)."""
    import torch
    c, mu, sd = (np.empty(y.shape, np.float32) for _ in range(3))
    for i in range(0, len(X), chunk):
        x = sample(ck, X[i:i + chunk], m, seed + i, chunk)
        c[i:i + chunk] = _ens_crps_t(torch.as_tensor(x), torch.as_tensor(y[i:i + chunk], dtype=torch.float32)).numpy()
        mu[i:i + chunk], sd[i:i + chunk] = x.mean(1), x.std(1)
    return c, mu, sd


def predict(ck, X):
    """-> mean, sd (n, D) of the residual ERA5 - forecast in physical units."""
    import torch
    if ck.get("engression"):
        raise ValueError("an engression checkpoint (FC5a) has no Gaussian mean / sd: use sample() or ens_stats()")
    net = _net(ck["n_in"], ck["width"], ck["depth"], ck.get("dropout", 0.0), ck if ck.get("lead_gate") else None, 0, ck.get("conv", 0))
    net.load_state_dict(ck["state"])
    net.eval()
    with torch.no_grad():
        o = net(torch.as_tensor((X - ck["xm"]) / ck["xs"], dtype=torch.float32)).numpy()
    sd = np.exp(np.clip(o[:, D:], -7, 5)) * ck["ys"]
    if ck.get("rep_sd") is not None:   # RK2c, opt-in: add balloon representativeness (balloon - ERA5 sd, (D,)) so the spread is for a balloon, not ERA5
        sd = np.sqrt(sd ** 2 + np.asarray(ck["rep_sd"], np.float32) ** 2)
    return o[:, :D] * ck["ys"], sd


def mix_draw(arms, w, m=50, seed=0, coupled=False, z=None):
    """D5 (opt-in, DP10m/DP10q): m members (n, m, D) of the Gaussian mixture of K Mode F arms [(mu, sd) from predict(), each (n, D)].
    w: weights (K,) or per column (K, D), each column summing to 1 (DP10q ship form = one simplex per var x height band).
    Each member and column picks arm k with probability w[k], then draws from that arm's Gaussian.
    coupled (D1 / I20, opt-in): one uniform per member picks the arm in every column (comonotone: same per-column weights, but a
    member stays in one arm where the weights agree), so profiles keep vertical structure. z (opt-in): (n, m, D) standard normals to
    use, e.g. the Gaussian-copula draws (modeF_global_eval.correlated_normals). Defaults = the independent draw, bit-for-bit."""
    mu = np.stack([np.asarray(a[0], np.float64) for a in arms])
    sd = np.stack([np.asarray(a[1], np.float64) for a in arms])
    K, n, d = mu.shape
    w = np.broadcast_to(np.asarray(w, np.float64).reshape(K, -1), (K, d))
    if not (np.isfinite(w).all() and (w >= 0).all() and np.allclose(w.sum(0), 1.0)):
        raise ValueError("mix weights must be finite, >= 0 and sum to 1 per column")
    g = np.random.default_rng(seed)
    k = (g.random((n, m, 1 if coupled else d))[None] > np.cumsum(w, 0)[:, None, None, :]).sum(0).clip(0, K - 1)   # arm index per draw
    j = np.arange(d)
    i = np.arange(n)[:, None, None]
    if z is None:
        z = g.standard_normal((n, m, d))
    elif np.shape(z) != (n, m, d):
        raise ValueError(f"z must be (n, m, D) = {(n, m, d)}, got {np.shape(z)}")
    return (mu.transpose(1, 0, 2)[i, k, j] + sd.transpose(1, 0, 2)[i, k, j] * z).astype(np.float32)


def score(r, ck, clim=None, box=None, years=None):
    """CRPS per lead (days, rounded) and variable: raw forecast (a point = MAE) vs the corrected Gaussian."""
    import pandas as pd
    years = years or TEST
    k = (r["year"] >= years[0]) & (r["year"] <= years[1])
    if box is not None:
        la, lo = r["lat"], (r["lon"] + 180) % 360 - 180
        k &= (la >= box[0]) & (la <= box[1]) & (lo >= box[2]) & (lo <= box[3])
    if not k.any():
        raise ValueError("no rows to score")
    s = {q: (v[k] if np.ndim(v) else v) for q, v in r.items()}   # 0-D flags (fix_rh, ratio100) pass through
    _clim_years_ok(clim if ck.get("clim") else None)
    X, y = lag_inputs(s, ck.get("lag", False), clim if ck.get("clim") else None, ck.get("lead_basis", ())), s["obs"] - s["fc"]
    c_raw = np.abs(y)
    c_cor = ens_stats(ck, X, y)[0] if ck.get("engression") else crps_gauss(*predict(ck, X), y)
    lead_d = np.round(s["lead_h"] / 24.0).astype(int)
    out = []
    for L in np.unique(lead_d):
        j = lead_d == L
        for vi, v in enumerate(PROFILE):
            cols = slice(vi * len(HEIGHTS), (vi + 1) * len(HEIGHTS))
            out.append(dict(lead_days=int(L), var=v, n=int(j.sum()), crps_raw=float(c_raw[j, cols].mean()),
                            crps_cor=float(c_cor[j, cols].mean())))
    df = pd.DataFrame(out)
    df["skill"] = 1 - df["crps_cor"] / df["crps_raw"]
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("rows")
    a.add_argument("--out", required=True)
    a.add_argument("--box", type=float, nargs=4, metavar=("LAT0", "LAT1", "LON0", "LON1"))
    a.add_argument("--points", type=int, default=300, help="store points drawn per matched HRES record")
    a.add_argument("--first-year", type=int, default=2016)
    a.add_argument("--last-year", type=int, default=2022)
    a.add_argument("--seed", type=int, default=0)
    a.add_argument("--fix-rh", action="store_true", help="blueprint A-1/A-4 (opt-in, for the next retrain): HRES RH over the water/ice mix and unclipped ERA5 RH, so liquid_rh is applied once")
    a.add_argument("--ratio100", choices=["binned"], help="BR12 (opt-in): stability-binned 100 m / 10 m wind ratio instead of 1.4 (ERA5 2019 fit)")
    a.add_argument("--lag", action="store_true", help="BR13 (opt-in): also store the previous run (start - 12 h) as fc_lag / has_lag")
    a.add_argument("--lag-h", type=int, help="BR13c (opt-in, with --lag): lag run spacing in hours (default 12)")
    t = sp.add_parser("train")
    t.add_argument("--rows", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--clim", help="tempest.geo.clim_global table: climatology prior input")
    t.add_argument("--epochs", type=int, default=30)
    t.add_argument("--width", type=int, default=512)
    t.add_argument("--seed", type=int, default=0)
    t.add_argument("--depth", type=int, default=3)
    t.add_argument("--cosine", action="store_true", help="cosine learning-rate decay")
    t.add_argument("--dropout", type=float, default=0.0)
    t.add_argument("--wd", type=float, default=1e-4, help="AdamW weight decay")
    t.add_argument("--nll-weight", type=float, default=0.0, help="T41: weight of the Gaussian log score added to the training CRPS (0 = off)")
    t.add_argument("--lead-gate", action="store_true", help="T57c: learned lead-dependent blend toward the clim prior (needs --clim)")
    t.add_argument("--engression", type=int, default=0, help="FC5a: K noise inputs, sample-based (non-Gaussian) residual head; 0 = the Gaussian head")
    t.add_argument("--engression-base", help="FC5a-c: a Gaussian checkpoint on the same rows, frozen; the engression net learns only the standardised shape")
    t.add_argument("--lag-members", action="store_true", help="BR13 (opt-in): two-member input, this run + the previous run (rows built with --lag)")
    t.add_argument("--lag-delta", action="store_true", help="BR13b (opt-in): one-member input + the signed previous-run change fc_lag - fc (rows built with --lag)")
    t.add_argument("--conv", type=int, default=0, help="B1 (opt-in, MS1 retrain recipe 0mr): channels of the vertical 1-D conv branch; 0 = plain MLP")
    t.add_argument("--init", help="C1 (opt-in, MS1 recipe): plain or same-conv checkpoint to start from")
    t.add_argument("--lr", type=float, default=1e-3, help="AdamW learning rate (MS1 fine-tune: 3e-4)")
    t.add_argument("--col-weight", help="F2 (opt-in, CLI 0nc): 'VAR:LO-HI:W[,...]' training-loss weights by column (heights m, LO <= h < HI)")
    t.add_argument("--rh-bounded", action="store_true", help="B4 (opt-in, CLI 0nc): RH scored by the 0-100 censored CRPS")
    t.add_argument("--swa", type=int, default=0, help="B5 (opt-in, CLI 0nc): also average the last k epochs' weights")
    s = sp.add_parser("score")
    s.add_argument("--rows", required=True)
    s.add_argument("--model", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--clim")
    s.add_argument("--box", type=float, nargs=4, metavar=("LAT0", "LAT1", "LON0", "LON1"))
    g = ap.parse_args()
    if g.cmd == "rows":
        if g.last_year > 2025:
            raise SystemExit("G stages never read 2026")
        r = rows(g.first_year, g.last_year, g.box, g.points, g.seed, fix_rh=g.fix_rh, ratio100_mode=g.ratio100, lag=g.lag, lag_h=g.lag_h)
        os.makedirs(os.path.dirname(g.out) or ".", exist_ok=True)
        with open(g.out, "wb") as fh:
            np.savez(fh, **r, fix_rh=np.array(g.fix_rh), **({"ratio100": np.array(g.ratio100)} if g.ratio100 else {}))
        print(f"wrote {g.out}: {len(r['lat']):,} rows", flush=True)
        return
    r = dict(np.load(g.rows))
    print(f"rows RH convention: {'fix_rh (single conversion)' if bool(r.pop('fix_rh', False)) else 'legacy (modeF_v1)'}", flush=True)
    print(f"rows 100 m wind: {str(r.pop('ratio100')) + ' (BR12)' if 'ratio100' in r else 'fixed 1.4 x 10 m'}", flush=True)
    clim = None
    if g.clim:
        from tempest.geo import clim_global as cg
        clim = cg.load(g.clim)
    if g.cmd == "train":
        ck = train(r, g.out, clim, width=g.width, depth=g.depth, epochs=g.epochs, seed=g.seed, cosine=g.cosine,
                   dropout=g.dropout, wd=g.wd, nll_weight=g.nll_weight, lead_gate=g.lead_gate, engression=g.engression,
                   engression_base=None if not g.engression_base else load_ck(g.engression_base),
                   lag="delta" if g.lag_delta else g.lag_members, conv=g.conv, lr=g.lr,
                   init=None if not g.init else load_ck(g.init),
                   col_weight=None if not g.col_weight else col_weight_spec(g.col_weight), rh_bounded=g.rh_bounded, swa=g.swa)
        print(f"wrote {g.out}: best validation CRPS (standardised) {ck['val_crps']:.4f}", flush=True)
    else:
        ck = load_ck(g.model)
        df = score(r, ck, clim, g.box)
        os.makedirs(os.path.dirname(g.out) or ".", exist_ok=True)
        df.to_csv(g.out, index=False)
        print(df.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
