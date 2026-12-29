"""Engression generator (Shen & Meinshausen, arXiv 2307.00835): noise enters the network, trained on proper scores.

Layout follows the ML weather ensembles (ECMWF AIFS-CRPS arXiv 2412.15832, DeepMind FGN arXiv 2506.10772):
residual blocks whose layer norms are shifted and scaled by an embedding of one low-dimensional noise vector, so
every layer sees the same random draw; trained on the per-value almost-fair CRPS.
"""
import math

import torch
import torch.utils.checkpoint
from torch import nn

ANOM_COLS = ["lat", "lon", "doy_sin", "doy_cos", "hour_sin", "hour_cos"]   # AV21: the inputs the anomaly climatology is looked up by
N_ANOM_BASIS = 11
LOG_CHI2_1 = 1.2704                                                          # -E[log z^2] for z ~ N(0, 1): turns a fit of log r^2 into log sigma^2


def anom_basis(ds, dc, hs, hc, xp):
    """AV21 harmonic basis from the day-of-year and hour sin / cos inputs (numpy or torch, xp = the module):
    constant, 3 annual and 2 diurnal harmonics -> (..., 11)."""
    a, b = xp.arctan2(ds, dc), xp.arctan2(hs, hc)
    return xp.stack([xp.ones_like(a)] + [f(k * a) for k in (1, 2, 3) for f in (xp.sin, xp.cos)]
                    + [f(k * b) for k in (1, 2) for f in (xp.sin, xp.cos)], -1)


def fit_anom_table(c6, tgt, floor):
    """AV21: per grid point (rounded lat / lon) least-squares harmonic fit of the mean of every target column and of
    log(residual^2) (the spread). c6 (N, 6) raw ANOM_COLS values, tgt (N, D) raw targets (sp offset already removed),
    floor (D,) smallest residual kept inside the log. -> keys (P, 2), coefficients mu (P, 11, D), log-var (P, 11, D)."""
    import numpy as np
    c6, tgt = np.asarray(c6, np.float64), np.asarray(tgt, np.float64)
    keys, pid = np.unique(np.round(c6[:, :2], 3), axis=0, return_inverse=True)
    pid = pid.ravel()
    X = anom_basis(c6[:, 2], c6[:, 3], c6[:, 4], c6[:, 5], np)
    cmu = np.zeros((len(keys), X.shape[1], tgt.shape[1]))
    clv = np.zeros_like(cmu)
    for p in range(len(keys)):
        i = pid == p
        assert i.sum() >= 4 * X.shape[1], f"point {keys[p]} has only {int(i.sum())} rows for the {X.shape[1]}-term fit"
        cmu[p] = np.linalg.lstsq(X[i], tgt[i], rcond=None)[0]
        r2 = (tgt[i] - X[i] @ cmu[p]) ** 2
        clv[p] = np.linalg.lstsq(X[i], np.log(r2 + np.asarray(floor) ** 2), rcond=None)[0]
        clv[p, 0] += LOG_CHI2_1
    return keys, cmu, clv


class Block(nn.Module):
    """Pre-norm residual MLP block; the norm's scale/shift come from the noise embedding (conditional layer norm)."""

    def __init__(self, width: int, emb: int, ctx_film: bool = False):
        super().__init__()
        self.norm = nn.LayerNorm(width, elementwise_affine=False)
        self.film = nn.Linear(emb, 2 * width)
        nn.init.zeros_(self.film.weight)  # starts as a plain layer norm
        nn.init.zeros_(self.film.bias)
        if ctx_film:   # place context gets its own scale/shift instead of sharing the noise FiLM's weights
            self.cfilm = nn.Linear(emb, 2 * width)
            nn.init.zeros_(self.cfilm.weight)
            nn.init.zeros_(self.cfilm.bias)
        self.ff = nn.Sequential(nn.Linear(width, width), nn.SiLU(), nn.Linear(width, width))

    def forward(self, h, z, zc=None, mask=None):
        s, b = self.film(z).chunk(2, dim=-1)
        if zc is not None:
            sc, bc = self.cfilm(zc).chunk(2, dim=-1)
            s, b = s + sc, b + bc
        if mask is None:
            return h + self.ff(self.norm(h) * (1 + s) + b)
        x = (self.norm(h) * (1 + s) + b) * mask                                   # NEST: units past the row's width stay 0 everywhere
        return (h + self.ff[2](self.ff[1](self.ff[0](x)) * mask)) * mask


SOLAR_LAGS = (2, 4, 6)   # h, solar_inertia


class Generator(nn.Module):
    """depth: number of residual blocks. linear_cols: indices of inputs kept out of the main network (year and
    the ENSO/QBO indices). Each enters as output += slope_k(other inputs) * input_k, a straight-line effect whose
    size is learned per place, season, hour and height. Year: dates past the training years extrapolate along
    the learned trend. Indices: inside the main network their four monthly values fingerprint each month and it
    memorises that month's weather (held-out error rose within one pass); a straight-line effect cannot."""

    def __init__(self, n_cond: int, n_out: int, noise_dim: int = 32, width: int = 512, depth: int = 4,
                 linear_cols: list[int] | None = None, interactions: bool = False, product_pairs: list | None = None,
                 solar_inertia: dict | None = None,
                 geo: dict | None = None, context_cols: list[int] | None = None, terrain_head: dict | None = None,
                 ctx_sep: bool = False, noise_t: dict | None = None, jump: dict | None = None, conv: dict | None = None,
                 nest: dict | None = None, anom: dict | None = None, lowrank: dict | None = None, obs_head: dict | None = None, ddm: dict | None = None,
                 regime: dict | None = None, chart: dict | None = None, film_sa07: dict | None = None,
                 ri_shear: dict | None = None, loc_head: dict | None = None, obs_tok: dict | None = None, noise_local: dict | None = None):
        """Loop-3 options, all off by default (= the adopted network, same parameters and outputs):
        geo = dict(cols=[lat, lon positions], mu=[..], sd=[..], L=10, siren=0): spherical harmonics of the real
          lat/lon (un-normalised with mu/sd) replace the two raw columns; siren > 0 passes them through a 2-layer
          sine network of that width first.
        context_cols: positions of place inputs (terrain, climatology; plus the geo encoding when geo is set) that
          go through a context network whose output joins the noise embedding in every block's FiLM, instead of
          being concatenated at the input.
        terrain_head = dict(cols=[...], height=[n_out metres]): output += exp(-height / H) * MLP(terrain), H learned.
          terrain_head["flow"] (RA75): MLP(terrain, Linear(trunk state), noise), a per-member offset (flow / time / noise aware).
        geo["w0"] (default 1): SIREN first-layer frequency; > 1 uses the SIREN-paper init (U(+-1/fan_in) times w0).
        ctx_sep: with context_cols, the context embedding feeds its own zero-initialised FiLM in every block (and is not
          added to the noise embedding), so place shifts and noise spread are modulated separately (Gemini review).
        noise_t = dict(dims=8, nu=4): the first `dims` noise numbers are Student-t (unit variance) instead of Gaussian, so heavy
          tails (shear sheets) need not be built from Gaussian noise by the network (Gemini idea 1, the cheap part).
          noise_t["head"] = K (<= dims): out += sum_k t_k * g_k(h), g zero-initialised, after the head's layer norm. The embedding's
          and the head's layer norms rescale away most of an extreme draw's size, so without this the t tails barely reach the output.
        jump = dict(K=2, top=3000, height=[n_h], n_var=4, inv_ts=[n_var*n_h]): K sharp steps per sample, each with its centre
          (0..top m), width and per-variable size, added to the profile as tanh steps (= bumps in the step targets); sizes start
          at 0 (Gemini idea 3: inversions and shear sheets as explicit jumps).
        conv = dict(C=32, layers=3, k=5, n_var=4, n_h=44) (L26): a 1-D convolutional refinement along the heights. The trunk state is projected to C
          features per height, stacked with the network's own profile outputs, passed through `layers` residual convolutions of width k and added back
          to the profile outputs (last layer zero-initialised, so the network starts as without it). Neighbouring heights see each other: aimed at
          height-to-height roughness (surface jumps, shear tail).
          conv["attn"] = heads > 0 (BR4, opt-in): the convolutions become `layers` pre-norm transformer layers over the n_h height tokens
          (width C, shared per-level weights, learned height embedding), so every height sees every other (k unused); same zero-init output.
        nest = dict(col=i, mu=.., sd=.., widths=[10 ints]) (NEST, SIGMA stage 3, New_Plan 14.3): ordered units; a row whose lead (cond column i,
          un-normalised with mu / sd) falls in lead day d (1..10) uses only the first widths[d - 1] hidden units (the rest are zeroed after the
          input layer, inside and after every block and after the head's norm; the norms' statistics see the zeros), so one network is wide where the noise level is small and narrow where it is large.
        anom = dict(cols=[ANOM_COLS positions], mu=[6], sd=[6], P=points, tm=[n_out], ts=[n_out]) (AV21, L3-8 SAMOS): the network's output is read as a
          standardised anomaly z and mapped to the normalised target (mu_c + sd_c z - tm) / ts, where mu_c / sd_c are a per-point harmonic climatology
          (buffers anom_keys / anom_cmu / anom_clv, filled by set_anom from fit_anom_table; the point is the nearest table point to the row's lat / lon).
          Swapping the table for another region's (scripts/av21_table.py) moves the climatology without retraining.
          anom mean_only = True (AV40): only mu_c is used, the anomaly is scaled by the training sd ts (the log-spread table is ignored).
        lowrank = dict(K=8, L=12, n_var=4, height=[n_h m]) (REBUILD T3): K extra N(0, 1) numbers per sample, each scaling one smooth
          vertical pattern per variable (L cosine modes of height, coefficients from the trunk state, zero-initialised), added as
          profile differences after the head. Noise enters past the layer norms with an explicit level-to-level correlation.
        regime = dict(tau=4.0) (BR16, via model_kw_extra): a two-regime head. Each member gets a soft switch p = sigmoid(tau * gate(state)) and
          out += p * regime_out(state), so members can split into two profile shapes (surface inversion vs mixed layer) instead of
          averaging them; gate and regime_out start at zero (p = 0.5, no effect), so the network starts as without it.
        chart = dict(cols, tm, ts, elev, ashl, nshear) (PC2, ashl.ThermoChart): the last step reads the T outputs as an ASH-L chart, corrects it
          and closes it between the anchors, and / or scales the wind steps with the layer stability; starts as without it.
        noise_local = dict(cols=[output columns]) (V3 dr.43): one more N(0, 1) number per listed output, out[j] += g_j * softplus(net(inputs))[j]. The size
          sees the inputs only, never the member's own noise. noise_dim grows by len(cols); the trunk still reads the first ones only."""
        super().__init__()
        self.solar_inertia = dict(solar_inertia) if solar_inertia else None   # W2 2.2: dict(cols=[lat, doy_sin, doy_cos, hour_sin, hour_cos], mu, sd): SOLAR_LAGS cos(zenith) inputs; the trunk never sees lat
        if self.solar_inertia:
            keep = torch.ones(n_cond); keep[self.solar_inertia["cols"][0]] = 0.0
            for k, v in (("mu", self.solar_inertia["mu"]), ("sd", self.solar_inertia["sd"]), ("keep", keep)):
                self.register_buffer(f"solar_{k}", torch.as_tensor(v, dtype=torch.float32))
        self.linear_cols = list(linear_cols or [])
        self.geo = dict(geo) if geo else None
        self.context_cols = list(context_cols or [])
        self.anom = dict(anom) if anom else None
        if self.anom:
            P = int(self.anom["P"])
            for k in ("mu", "sd", "tm", "ts"):
                self.register_buffer(f"anom_{k}", torch.tensor(self.anom[k], dtype=torch.float32))
            self.register_buffer("anom_keys", torch.zeros(P, 2))
            self.register_buffer("anom_cmu", torch.zeros(P, N_ANOM_BASIS, n_out))
            self.register_buffer("anom_clv", torch.zeros(P, N_ANOM_BASIS, n_out))
            if "mask" in self.anom:                                     # X4: 0 = this output stays plain (no climatology)
                self.register_buffer("anom_mask", torch.tensor(self.anom["mask"], dtype=torch.float32))
        drop = set(self.linear_cols) | set(self.geo["cols"] if self.geo else []) | set(self.context_cols)
        self.keep_cols = [i for i in range(n_cond) if i not in drop]
        self.noise_dim = noise_dim
        self.product_pairs = [tuple(p) for p in (product_pairs or [])]     # IL-97: pairs of POSITIONS in linear_cols whose product is one more straight-line effect (ONI x QBO ...)
        self.interactions = interactions       # F-14: the slope network also sees the driver columns themselves, so a driver's effect can depend on the other drivers (ONI x QBO, ONI x WWV)
        n_geo = 0
        if self.geo:
            self.register_buffer("geo_mu", torch.tensor(self.geo["mu"], dtype=torch.float32))
            self.register_buffer("geo_sd", torch.tensor(self.geo["sd"], dtype=torch.float32))
            n_geo = (self.geo["L"] + 1) ** 2
            if self.geo.get("siren"):
                w = self.geo["siren"]
                self.siren = nn.ModuleList([nn.Linear(n_geo, w), nn.Linear(w, w)])
                for lin in self.siren:
                    nn.init.uniform_(lin.weight, -math.sqrt(6 / lin.in_features), math.sqrt(6 / lin.in_features))
                self.siren_w0 = float(self.geo.get("w0", 1.0))
                if self.siren_w0 != 1.0:
                    nn.init.uniform_(self.siren[0].weight, -1 / n_geo, 1 / n_geo)
                n_geo = w
        n_in = len(self.keep_cols) + (0 if self.context_cols else n_geo) + (len(SOLAR_LAGS) + 1 if self.solar_inertia else 0)
        emb = 128
        self.embed = nn.Sequential(nn.Linear(noise_dim, emb), nn.SiLU(), nn.Linear(emb, emb), nn.LayerNorm(emb))
        if self.context_cols:
            self.ctx = nn.Sequential(nn.Linear(len(self.context_cols) + n_geo, emb), nn.SiLU(), nn.Linear(emb, emb), nn.LayerNorm(emb))
        self.inp = nn.Linear(n_in + noise_dim, width)
        self.ctx_sep = bool(ctx_sep and self.context_cols)
        self.blocks = nn.ModuleList(Block(width, emb, self.ctx_sep) for _ in range(depth))
        self.nest = dict(nest) if nest else None
        if self.nest:
            assert len(self.nest["widths"]) == 10 and all(0 < w <= width for w in self.nest["widths"])
            self.register_buffer("nest_mask", (torch.arange(width)[None] < torch.tensor(self.nest["widths"])[:, None]).float())   # (10, width)
        self.head = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, n_out))
        self.noise_t = dict(noise_t) if noise_t else None
        if self.noise_t and self.noise_t.get("head"):
            assert self.noise_t["head"] <= self.noise_t["dims"]
            self.tail = nn.Linear(width, int(self.noise_t["head"]) * n_out)
            nn.init.zeros_(self.tail.weight)         # starts with no effect
            nn.init.zeros_(self.tail.bias)
        self.jump = dict(jump) if jump else None
        if self.jump:
            K, nv = int(self.jump["K"]), int(self.jump["n_var"])
            self.jump_net = nn.Linear(width, K * (nv + 2))
            nn.init.zeros_(self.jump_net.weight)     # sizes 0 at start (centres top/2, widths ~90 m until sizes grow)
            nn.init.zeros_(self.jump_net.bias)
            self.register_buffer("jump_z", torch.tensor(self.jump["height"], dtype=torch.float32))
            self.register_buffer("jump_inv_ts", torch.tensor(self.jump["inv_ts"], dtype=torch.float32))
        if chart:
            from tempest.generator.ashl import ThermoChart
            self.chart = ThermoChart(width, chart)
        else:
            self.chart = None
        self.film_sa07 = self.ri_shear = None
        if film_sa07:                                    # V4 B6-01: both start at 0 and draw no random number
            from tempest.generator.film_sa07 import HeteroFiLM1D
            self.film_sa07 = HeteroFiLM1D(n_out, film_sa07)
        if ri_shear:
            from tempest.generator.film_sa07 import RiShear
            self.ri_shear = RiShear(ri_shear)
        self.loc_head = self.obs_tok = None
        if loc_head:                                     # V4 B5-01: starts at 0 and draws no random number
            from tempest.generator.loc_head import LocHead
            self.loc_head = LocHead(n_cond, n_out, loc_head)
        if obs_tok:                                      # V4 B3-01: train.py adds its output to the conditions
            from tempest.generator.obs_tokens import ObsTokenEncoder
            self.obs_tok = ObsTokenEncoder(n_cond, obs_tok)
        self.conv = dict(conv) if conv else None
        if self.conv:
            C, nv, nh, k = int(self.conv["C"]), int(self.conv["n_var"]), int(self.conv["n_h"]), int(self.conv["k"])
            self.conv_in = nn.Linear(width, C * nh)
            if self.conv.get("attn"):                       # BR4
                self.conv_tok = nn.Linear(C + nv, C)
                self.conv_pos = nn.Parameter(0.02 * torch.randn(nh, C))
                self.conv_net = nn.TransformerEncoder(nn.TransformerEncoderLayer(C, int(self.conv["attn"]), 2 * C, dropout=0.0, batch_first=True,
                                                                                 norm_first=True), int(self.conv["layers"]), enable_nested_tensor=False)
            else:
                self.conv_net = nn.ModuleList([nn.Conv1d(C + nv if i == 0 else C, C, k, padding=k // 2) for i in range(int(self.conv["layers"]))])
            self.conv_out = nn.Conv1d(C, nv, 1)
            nn.init.zeros_(self.conv_out.weight)     # starts with no effect
            nn.init.zeros_(self.conv_out.bias)
        self.regime = dict(regime) if regime else None
        if self.regime:
            self.regime_gate, self.regime_out = nn.Linear(width, 1), nn.Linear(width, n_out)
            for lin in (self.regime_gate, self.regime_out):
                nn.init.zeros_(lin.weight)           # starts with no effect
                nn.init.zeros_(lin.bias)
        self.lowrank = dict(lowrank) if lowrank else None
        if self.lowrank:
            K, L, nv = int(self.lowrank["K"]), int(self.lowrank["L"]), int(self.lowrank["n_var"])
            z = torch.tensor(self.lowrank["height"], dtype=torch.float32)
            z = (z - z.min()) / (z.max() - z.min())
            self.register_buffer("lr_basis", torch.cos(math.pi * torch.arange(L)[:, None] * z[None]))   # (L, n_h)
            self.lr_net = nn.Linear(width, K * nv * L)
            if "inv_ts" in self.lowrank:             # audit D1-001 opt-in: the modes are raw-unit profiles, so ts cancels on un-normalising (as jump); absent = past behaviour
                self.register_buffer("lr_inv_ts", torch.tensor(self.lowrank["inv_ts"], dtype=torch.float32))
            nn.init.zeros_(self.lr_net.weight)       # starts with no effect
            nn.init.zeros_(self.lr_net.bias)
        self.th = dict(terrain_head) if terrain_head else None
        if self.th:
            n_th = len(self.th["cols"])
            if self.th.get("flow"):   # RA75, opt-in: the head also sees the trunk state (flow, time of day) and the noise, so its offset is per member
                n_th += noise_dim
                if self.th.get("flow_state", True):   # RA75c, opt-in False: no trunk state (it carries station identity)
                    self.th_flow = nn.Linear(width, 32)
                    n_th += 32
            self.th_net = nn.Sequential(nn.Linear(n_th, 64), nn.SiLU(), nn.Linear(64, n_out))
            nn.init.zeros_(self.th_net[-1].weight)   # starts with no effect
            nn.init.zeros_(self.th_net[-1].bias)
            self.register_buffer("th_height", torch.tensor(self.th["height"], dtype=torch.float32))
            self.th_logH = nn.Parameter(torch.tensor(math.log(1000.0)))
            if "cum" in self.th:   # audit S5-001, opt-in: decay the cumulative (profile) offset, not each height difference
                self.register_buffer("th_ts", torch.tensor(self.th["cum"]["ts"], dtype=torch.float32))
            if self.th.get("head_only"):   # I5o, opt-in: the trunk sees the head's columns as 0 (their mean), so they act only through the decayed head
                keep = torch.ones(n_cond)
                keep[self.th["cols"]] = 0.0
                self.register_buffer("th_keep", keep)
        self.obs_head = dict(obs_head) if obs_head else None
        if self.obs_head:   # RA77, opt-in: output += MLP(innovation * mask, mask, age, member output) on the first n columns; zero-init, no obs = mask 0
            n = int(self.obs_head["n"])
            self.obs_net = nn.Sequential(nn.Linear(3 * n + 1 + int(self.obs_head.get("sigma") or 0), 256), nn.SiLU(), nn.Linear(256, 256), nn.SiLU(), nn.Linear(256, n))
            nn.init.zeros_(self.obs_net[-1].weight)
            nn.init.zeros_(self.obs_net[-1].bias)
        self.ddm = dict(ddm) if ddm else None
        if self.ddm:   # BR2, opt-in: zero-init input of a bridge state xs = [(1 - s) target + sqrt(s (1 - s)) noise, s]; inference s = 1 -> xs = [0, 1], a constant
            self.ddm_in = nn.Linear(int(self.ddm['n']) + 1, width)
            nn.init.zeros_(self.ddm_in.weight)
            nn.init.zeros_(self.ddm_in.bias)
        n_slope = len(self.keep_cols) + len(self.context_cols) + n_geo   # the slope network still sees the whole place
        if self.linear_cols:
            self.slope = nn.Sequential(nn.Linear(n_cond if interactions else n_slope, 128), nn.SiLU(), nn.Linear(128, n_out * (len(self.linear_cols) + len(self.product_pairs))))
            nn.init.zeros_(self.slope[-1].weight)  # start with no effect; training adds what the data supports
            nn.init.zeros_(self.slope[-1].bias)
        self.noise_local = dict(noise_local) if noise_local else None
        if self.noise_local:
            cols = [int(i) for i in self.noise_local["cols"]]
            assert cols and len(set(cols)) == len(cols) and 0 <= min(cols) and max(cols) < n_out
            with torch.random.fork_rng(devices=[]):      # every other weight and later draw stays as without it
                self.nl_net = nn.Sequential(nn.Linear(n_cond, 64), nn.SiLU(), nn.Linear(64, len(cols)))
            nn.init.zeros_(self.nl_net[-1].weight)
            nn.init.constant_(self.nl_net[-1].bias, math.log(math.expm1(0.1)))   # size .1 at the start: at 0 the fair CRPS has no slope in the size
            self.nl_ix = [cols.index(j) if j in cols else len(cols) for j in range(n_out)]   # per output its number, else the zero column put after them
            self.noise_dim = noise_dim + len(cols)       # what callers must draw

    def _terrain(self, th_in):
        """Terrain head offset (B, n_out), normalised. Default: exp(-h/H) on each output (height differences decay, so the
        rebuilt profile keeps the low-level offset aloft). th["cum"] (audit S5-001): the head's profile outputs are a raw offset
        per level, cumulated, decayed in profile space, and differenced back, so the rebuilt profile offset itself decays."""
        w, e = torch.exp(-self.th_height / torch.exp(self.th_logH)), self.th_net(th_in)
        if "cum" not in self.th:
            return w * e
        npf, nh = self.th["cum"]["n_prof"], self.th["cum"]["nh"]
        prof = (e[:, :npf] * self.th_ts).reshape(-1, npf // nh, nh).cumsum(-1) * w[:npf].reshape(npf // nh, nh)
        prof = torch.cat([prof[..., :1], prof.diff(dim=-1)], -1).reshape(-1, npf) / self.th_ts
        return torch.cat([prof, w[npf:] * e[:, npf:]], 1)

    def forward(self, cond: torch.Tensor, m: int = 1, eps: torch.Tensor | None = None, chi: torch.Tensor | None = None,
                obs: torch.Tensor | None = None, xs: torch.Tensor | None = None) -> torch.Tensor:
        """cond (B, F) normalised -> m samples per row, (B, m, n_out) normalised. eps (B * m, noise_dim) overrides the Gaussian
        noise draw (L3-37 quasi-random sampling, sample.sobol_normal); None = the usual torch.randn. chi (B * m, dims) overrides
        the Student-t Chi2(nu) draw of noise_t models (G5 ONNX export: no random ops in the graph); None = drawn here."""
        if self.solar_inertia:
            sol = self._solar(cond)
            cond = cond * self.solar_keep
        raw = cond
        if self.loc_head is not None:
            cond = self.loc_head.hide(cond)
        th_in = cond[:, self.th["cols"]] if self.th else None
        if self.th and self.th.get("head_only"):
            cond = cond * self.th_keep
        if self.th and "trunk_site" in self.th:      # H1b: the trunk keeps elev_site = elev_grid (as trained); only the head sees the true site
            s_, g_ = self.th["trunk_site"]
            cond = torch.cat([cond[:, :s_], cond[:, g_:g_ + 1], cond[:, s_ + 1:]], 1)
        full = slope_in = cond
        g = self._geo(full) if self.geo else None
        place = ([full[:, self.context_cols]] if self.context_cols else []) + ([g] if g is not None else [])
        if self.linear_cols:
            x = full[:, self.linear_cols]
        cond = full[:, self.keep_cols]
        if g is not None and not self.context_cols:
            cond = torch.cat([cond, g], -1)
        if self.linear_cols and not self.interactions:
            slope_in = torch.cat([full[:, self.keep_cols]] + place, -1) if place else cond
        if self.solar_inertia:
            cond = torch.cat([cond, sol], -1)
        c = cond.unsqueeze(1).expand(-1, m, -1)
        if eps is None:
            eps = torch.randn(*c.shape[:2], self.noise_dim, device=cond.device, dtype=cond.dtype)
        else:
            eps = eps.to(device=cond.device, dtype=cond.dtype).view(*c.shape[:2], self.noise_dim)
        if self.noise_local:
            n_nl = len(self.noise_local["cols"])
            eps, e_nl = eps[..., :-n_nl], eps[..., -n_nl:]
        if self.noise_t:
            d, nu = int(self.noise_t["dims"]), float(self.noise_t["nu"])
            if chi is None:
                chi = torch.distributions.Chi2(torch.tensor(nu, device=cond.device)).sample((*c.shape[:2], d)).to(eps.dtype)
            else:
                chi = chi.to(device=cond.device, dtype=eps.dtype).view(*c.shape[:2], d)
            # clamp: chi near 0 gives unbounded draws that, through the tail head, blew T up to inf/NaN (L3-26); |t| > 8 has p ~ 1e-4 at nu = 4
            lim = float(self.noise_t.get("clip", 8.0))                # L3-30: clip 3 tested to tame shear overshoot (not `c`: that is the cond tensor)
            t = (eps[..., :d] / torch.sqrt(chi / nu) * math.sqrt((nu - 2) / nu)).clamp(-lim, lim)
            eps = torch.cat([t, eps[..., d:]], -1)
        z = self.embed(eps)
        zc = None
        if self.context_cols:
            zc = self.ctx(torch.cat(place, -1)).unsqueeze(1)
            if not self.ctx_sep:
                z, zc = z + zc, None
        h = self.inp(torch.cat([c, eps], dim=-1))
        if self.ddm:   # BR2: xs (B, n + 1) from train.py; None = the inference end of the bridge (s = 1, state 0)
            if xs is None:
                xs = torch.cat([cond.new_zeros(cond.shape[0], int(self.ddm['n'])), cond.new_ones(cond.shape[0], 1)], -1)
            h = h + self.ddm_in(xs.to(h.dtype)).unsqueeze(1)
        mask = self._nest_mask(full) if self.nest else None
        if mask is not None:
            h = h * mask
        for blk in self.blocks:
            h = blk(h, z, zc) if mask is None else blk(h, z, zc, mask)
        hn = self.head[0](h)
        if mask is not None:
            hn = hn * mask
        out = self.head[1](hn)
        if self.noise_t and self.noise_t.get("head"):
            K = int(self.noise_t["head"])
            out = out + torch.einsum("bmk,bmkd->bmd", eps[..., :K], self.tail(hn).view(*hn.shape[:-1], K, -1))
        if self.noise_local:   # dr.43
            add = e_nl * nn.functional.softplus(self.nl_net(full)).unsqueeze(1)
            out = out + nn.functional.pad(add, (0, 1))[..., self.nl_ix].to(out.dtype)      # not index_add: its ONNX graph keeps the batch size of the trace
        if self.regime:   # BR16: per-member switch between two profile shapes
            out = out + torch.sigmoid(float(self.regime.get("tau", 4.0)) * self.regime_gate(hn)) * self.regime_out(hn)
        if self.jump:
            out = out + self._jumps(h, out.shape[-1])
        if self.lowrank:
            out = out + self._lowrank(h, out.shape[-1])
        if self.conv:
            out = out + self._conv(h, out)
        if self.th and self.th.get("flow"):
            st = [self.th_flow(hn)] if self.th.get("flow_state", True) else []
            e_in = torch.cat([th_in.unsqueeze(1).expand(-1, m, -1), *st, eps], -1)
            out = out + self._terrain(e_in.reshape(-1, e_in.shape[-1])).view(out.shape)
        elif self.th:
            out = out + self._terrain(th_in).unsqueeze(1)
        if self.linear_cols:
            if self.product_pairs:
                x = torch.cat([x, torch.stack([x[:, a] * x[:, b] for a, b in self.product_pairs], 1)], 1)
            s = self.slope(slope_in).view(cond.shape[0], x.shape[1], -1)              # shape[0], not len(): stays dynamic in an ONNX trace
            out = out + torch.einsum("bk,bkd->bd", x, s).unsqueeze(1)
        if self.film_sa07 is not None:
            out = self.film_sa07(out, full)
        if self.chart is not None:
            out = self.chart(out, hn, full)
        if self.ri_shear is not None:
            out = self.ri_shear(out, full)
        if self.loc_head is not None:
            out = out + self.loc_head(raw)[0][:, None]
        if self.anom:
            out = self._anom(full, out)
        if self.obs_head and obs is not None:   # RA77: obs (B, 2n + 1) normalised = [values (0 where unobserved), mask, age]; None = unconditioned
            out = self._observe(out, obs)
        return out

    def _observe(self, out, obs):
        """RA77: learned, nonlinear ensemble update. Each member sees its own innovation (obs - member) where observed, so the
        correction can depend on the member's regime (inversion vs mixed), which a linear-Gaussian update cannot."""
        n = int(self.obs_head["n"])
        val, msk, age = obs[:, :n], obs[:, n:2 * n], obs[:, 2 * n:2 * n + 1]
        own = out[..., :n]
        x = [(val.unsqueeze(1) - own) * msk.unsqueeze(1), msk.unsqueeze(1).expand_as(own), age.unsqueeze(1).expand(-1, own.shape[1], -1), own]
        if self.obs_head.get("sigma"):   # RA77g: log obs-error multiplier
            x.append(obs[:, 2 * n + 1:2 * n + 1 + int(self.obs_head["sigma"])].unsqueeze(1).expand(-1, own.shape[1], -1))   # RA77h: one per variable
        x = torch.cat(x, -1)
        return torch.cat([own + self.obs_net(x.to(own.dtype)), out[..., n:]], -1)

    def set_anom(self, keys, cmu, clv):
        """AV21: load a fit_anom_table result into the anomaly buffers (shapes must match model_kw anom P)."""
        for name, v in (("anom_keys", keys), ("anom_cmu", cmu), ("anom_clv", clv)):
            getattr(self, name).copy_(torch.as_tensor(v, dtype=torch.float32))

    def _anom(self, full, z):
        with torch.autocast(full.device.type, enabled=False):          # bf16 would round a 290 K climatology to ~1 K
            raw = full[:, self.anom["cols"]].float() * self.anom_sd + self.anom_mu
            k = self.anom_keys
            dlon = torch.remainder(raw[:, 1:2] - k[:, 1] + 180.0, 360.0) - 180.0
            d = (raw[:, :1] - k[:, 0]) ** 2 + (dlon * torch.cos(torch.deg2rad(raw[:, :1]))) ** 2
            p = d.argmin(1)
            X = anom_basis(raw[:, 2], raw[:, 3], raw[:, 4], raw[:, 5], torch)
            mu = torch.einsum("bk,bkd->bd", X, self.anom_cmu[p])
            if self.anom.get("mean_only"):                              # AV40: climatology mean only, the spread stays the training sd ts
                off = (mu.unsqueeze(1) - self.anom_tm) / self.anom_ts
                return (off * self.anom_mask if "mask" in self.anom else off) + z.float()
            sd = torch.exp(0.5 * torch.einsum("bk,bkd->bd", X, self.anom_clv[p]).clamp(-60, 60))
            sd = torch.minimum(torch.maximum(sd, 0.05 * self.anom_ts), 10 * self.anom_ts)
            out = ((mu.unsqueeze(1) + sd.unsqueeze(1) * z.float()) - self.anom_tm) / self.anom_ts
            return self.anom_mask * out + (1 - self.anom_mask) * z.float() if "mask" in self.anom else out

    def _nest_mask(self, full):
        lead = full[:, int(self.nest["col"])] * float(self.nest["sd"]) + float(self.nest["mu"])
        day = torch.clamp(torch.ceil(lead - 1e-6), 1, 10).long() - 1                # sigma.lead_day
        return self.nest_mask[day].unsqueeze(1)                                    # (B, 1, width)

    def _conv(self, h, out):
        C, nv, nh = int(self.conv["C"]), int(self.conv["n_var"]), int(self.conv["n_h"])
        lead = h.shape[:-1]
        f = self.conv_in(h).reshape(-1, C, nh)
        prof = out[..., :nv * nh].reshape(-1, nv, nh)
        x = torch.cat([f, prof], 1)
        if self.conv.get("attn"):                           # BR4: (B, C + nv, nh) -> tokens (B, nh, C) -> attention -> back
            x = self.conv_net(self.conv_tok(x.transpose(1, 2)) + self.conv_pos).transpose(1, 2)
        for i, layer in enumerate(self.conv_net if not self.conv.get("attn") else []):
            y = nn.functional.silu(layer(x))
            x = y if i == 0 else x + y
        add = self.conv_out(x).reshape(*lead, nv * nh)
        return torch.cat([add, add.new_zeros(*add.shape[:-1], out.shape[-1] - nv * nh)], -1)

    def _lowrank(self, h, n_out):
        # shortcut: xi is drawn here (a random op; not covered by eps / chi overrides), add an override before ONNX export of a T3 model
        K, L, nv = int(self.lowrank["K"]), int(self.lowrank["L"]), int(self.lowrank["n_var"])
        a = self.lr_net(h).view(*h.shape[:-1], K, nv, L)
        xi = torch.randn(*h.shape[:-1], K, device=h.device, dtype=a.dtype)
        prof = torch.einsum("...k,...kvl,lh->...vh", xi, a, self.lr_basis.to(a.dtype))       # (..., nv, n_h) profile perturbation
        step = torch.cat([prof[..., :1], prof[..., 1:] - prof[..., :-1]], -1)                   # profile -> target step columns
        add = step.reshape(*h.shape[:-1], -1)
        if "inv_ts" in self.lowrank:
            add = add * self.lr_inv_ts.to(add.dtype)
        return torch.cat([add, add.new_zeros(*add.shape[:-1], n_out - add.shape[-1])], -1)

    def _jumps(self, h, n_out):
        K, nv, nh = int(self.jump["K"]), int(self.jump["n_var"]), len(self.jump_z)
        p = self.jump_net(h).view(*h.shape[:-1], K, nv + 2)
        a, c = p[..., :nv], float(self.jump["top"]) * torch.sigmoid(p[..., nv])         # size per variable, centre (m)
        w = 20.0 + 100.0 * nn.functional.softplus(p[..., nv + 1])                        # width (m), >= 20
        t = torch.tanh((self.jump_z - c.unsqueeze(-1)) / w.unsqueeze(-1))                 # (..., K, nh)
        step = torch.cat([torch.zeros_like(t[..., :1]), t[..., 1:] - t[..., :-1]], -1)    # profile step -> target step columns
        add = torch.einsum("...kv,...kh->...vh", a, step).reshape(*h.shape[:-1], nv * nh) * self.jump_inv_ts
        return torch.cat([add, add.new_zeros(*add.shape[:-1], n_out - nv * nh)], -1)

    def _solar(self, cond):
        """(B, 4): max(cos zenith, 0) 2, 4 and 6 h ago and the weighted sum of now to 6 h ago, as efb_closure.analytic_solar_inertia_features."""
        from tempest.geo.solar import solar_clock
        with torch.autocast(cond.device.type, enabled=False):
            lat, ds, dc, hs, hc = (cond[:, self.solar_inertia["cols"]].float() * self.solar_sd + self.solar_mu).unbind(-1)
            a = torch.atan2(hs, hc)
            c = [solar_clock(lat, ds, dc, torch.sin(b), torch.cos(b))[..., 1].clamp(min=0) for b in (a - h * math.pi / 12 for h in (0, *SOLAR_LAGS))]
            return torch.stack([*c[1:], 0.4 * c[0] + 0.3 * c[1] + 0.2 * c[2] + 0.1 * c[3]], -1).to(cond.dtype)

    def _geo(self, full):
        from tempest.geo.sh import sh
        raw = full[:, self.geo["cols"]].float() * self.geo_sd + self.geo_mu      # back to degrees
        y = sh(raw[:, 0], raw[:, 1], self.geo["L"]).to(full.dtype)
        if self.geo.get("siren"):
            y = torch.sin(self.siren[1](torch.sin(self.siren_w0 * self.siren[0](y))))
        return y


class TokBlock(nn.Module):
    """Pre-norm transformer block over the height tokens; layer-norm scale/shift come from the noise embedding, as in Block."""

    def __init__(self, d: int, heads: int, emb: int):
        super().__init__()
        self.n1 = nn.LayerNorm(d, elementwise_affine=False)
        self.n2 = nn.LayerNorm(d, elementwise_affine=False)
        self.film = nn.Linear(emb, 4 * d)
        nn.init.zeros_(self.film.weight)
        nn.init.zeros_(self.film.bias)
        self.attn = nn.MultiheadAttention(d, heads, batch_first=True)
        self.ff = nn.Sequential(nn.Linear(d, 2 * d), nn.SiLU(), nn.Linear(2 * d, d))

    def forward(self, h, z):
        if self.training and torch.is_grad_enabled():   # recompute in the backward pass: 44 tokens per sample would not fit otherwise
            return torch.utils.checkpoint.checkpoint(self._f, h, z, use_reentrant=False)
        return self._f(h, z)

    def _f(self, h, z):
        s1, b1, s2, b2 = (t.unsqueeze(1) for t in self.film(z).chunk(4, dim=-1))
        x = self.n1(h) * (1 + s1) + b1
        h = h + self.attn(x, x, x, need_weights=False)[0]
        return h + self.ff(self.n2(h) * (1 + s2) + b2)


class TokenGenerator(nn.Module):
    """Same inputs, noise and outputs as Generator, but the profile is built by attention along height (improvement-loop IL-8, idea from Chronos-2's
    patch tokens): one token per height, carrying the context vector plus a learned height embedding; transformer blocks let every height look at every
    other; each token emits its n_var values (u, v, T, RH). The columns after the n_var x n_height profile columns (surface fields, anything extra) come from
    a linear head on the mean token. Output order is variable-major like the dataset's targets."""

    def __init__(self, n_cond: int, n_out: int, noise_dim: int = 32, width: int = 512, depth: int = 4,
                 linear_cols: list[int] | None = None, n_height: int = 44, n_var: int = 4, d: int = 128, heads: int = 4):
        super().__init__()
        self.linear_cols = list(linear_cols or [])
        self.keep_cols = [i for i in range(n_cond) if i not in self.linear_cols]
        self.noise_dim, self.n_out, self.nh, self.nv = noise_dim, n_out, n_height, n_var
        assert n_out >= n_height * n_var
        n_in = len(self.keep_cols)
        emb = 128
        self.embed = nn.Sequential(nn.Linear(noise_dim, emb), nn.SiLU(), nn.Linear(emb, emb), nn.LayerNorm(emb))
        self.inp = nn.Sequential(nn.Linear(n_in + noise_dim, width), nn.SiLU(), nn.Linear(width, d))
        self.height = nn.Parameter(torch.randn(n_height, d) * 0.02)
        self.blocks = nn.ModuleList(TokBlock(d, heads, emb) for _ in range(depth))
        self.norm = nn.LayerNorm(d)
        self.tok_out = nn.Linear(d, n_var)
        self.extra = nn.Linear(d, n_out - n_height * n_var) if n_out > n_height * n_var else None
        if self.linear_cols:
            self.slope = nn.Sequential(nn.Linear(n_in, 128), nn.SiLU(), nn.Linear(128, n_out * len(self.linear_cols)))
            nn.init.zeros_(self.slope[-1].weight)
            nn.init.zeros_(self.slope[-1].bias)

    def forward(self, cond: torch.Tensor, m: int = 1) -> torch.Tensor:
        if self.linear_cols:
            x = cond[:, self.linear_cols]
            cond = cond[:, self.keep_cols]
        B = cond.shape[0]
        c = cond.unsqueeze(1).expand(-1, m, -1)
        eps = torch.randn(B, m, self.noise_dim, device=cond.device, dtype=cond.dtype)
        z = self.embed(eps).reshape(B * m, -1)
        h = self.inp(torch.cat([c, eps], dim=-1)).reshape(B * m, 1, -1) + self.height.unsqueeze(0)   # (B m, H, d)
        for blk in self.blocks:
            h = blk(h, z)
        h = self.norm(h)
        prof = self.tok_out(h).transpose(1, 2).reshape(B, m, self.nv * self.nh)                       # variable-major
        out = prof if self.extra is None else torch.cat([prof, self.extra(h.mean(1)).reshape(B, m, -1)], -1)
        if self.linear_cols:
            s = self.slope(cond).view(len(cond), len(self.linear_cols), -1)
            out = out + torch.einsum("bk,bkd->bd", x, s).unsqueeze(1)
        return out


def make_generator(arch, *args, **kw):
    """arch "mlp" (default, the adopted model), "tokens" (IL-8), "track5b_dcleo" (Track 5B DC-LEO), or New_Plan 25 (s25_models.build)."""
    if arch == "track5b_dcleo":
        from tempest.generator.track5b_dcleo import UnifiedTrack5BGenerator, build_tempest_channel_specs
        n_cond = kw.pop("n_cond", args[0] if len(args) > 0 else 16)
        n_out = kw.pop("n_out", args[1] if len(args) > 1 else 179)
        specs = kw.pop("specs", None) or build_tempest_channel_specs(n_out)
        allowed = ("cond_dim", "linear_cols", "cfg", "use_os_itcks", "use_extremal_latent", "use_epigraph", "step_mean", "step_sd", "level_score", "height_heads")
        clean_kw = {k: kw[k] for k in allowed if k in kw}
        if any(sp.name == "T_step" and sp.epigraph_src is not None for sp in specs) and clean_kw.get("step_mean") is None:
            raise ValueError("track5b_dcleo with 179 outputs needs step_mean / step_sd: its shear-stability parts work in physical units")
        return UnifiedTrack5BGenerator(n_cond=n_cond, specs=specs, **clean_kw)
    if arch not in ("mlp", "tokens"):
        from tempest.generator import s25_models
        return s25_models.build(arch, *args, **kw)
    return (TokenGenerator if arch == "tokens" else Generator)(*args, **kw)


_PAIR = {"mask": None}   # FIN-4: set only by train.py (antithetic = true) around the training loss; None = every pair (default)


def set_pair_mask(m):
    """FIN-4: members ordered [e1, -e1, e2, -e2, ...] -> the spread terms of afcrps / energy_score use only pairs from different
    seeds (cross pairs: independent, so the fair estimators stay unbiased). m None resets to all pairs."""
    if m is not None and (m < 4 or m % 2):                           # audit AUD-011: m = 2 left no cross pair (0 / 0 in afcrps)
        raise ValueError(f"antithetic pairs need an even m >= 4, got {m}")
    _PAIR["mask"] = None if m is None else (torch.arange(m)[:, None] // 2 != torch.arange(m)[None, :] // 2)


def pair_list(m):
    """i < j member pairs the spread terms use (all of them unless set_pair_mask is active for this m)."""
    pm = _PAIR["mask"] if _PAIR["mask"] is not None and len(_PAIR["mask"]) == m else None
    return [(i, j) for i in range(m) for j in range(i + 1, m) if pm is None or bool(pm[i, j])]


def energy_score(samples: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    """Unbiased energy score, mean over the batch. samples (B, m, D) with m >= 2, y (B, D). Lower is better."""
    m = samples.shape[1]
    fit = (samples - y.unsqueeze(1)).norm(dim=-1).mean(dim=1)
    pr = pair_list(m)
    spread = sum((samples[:, i] - samples[:, j]).norm(dim=-1) for i, j in pr)
    return (fit - spread / len(pr) / 2).mean()


def afcrps(samples: torch.Tensor, y: torch.Tensor, alpha: float = 0.95) -> torch.Tensor:
    """Almost-fair CRPS (AIFS-CRPS, arXiv 2412.15832), mean over batch and values. samples (B, m, D), m >= 2.
    alpha = 1 is the fair CRPS (unbiased for any m but has a degenerate optimum); 0.95 avoids it."""
    m = samples.shape[1]
    eps = (1 - alpha) / m
    fit = (samples - y.unsqueeze(1)).abs().mean(dim=1)
    d = (samples.unsqueeze(1) - samples.unsqueeze(2)).abs()
    pm = _PAIR["mask"] if _PAIR["mask"] is not None and len(_PAIR["mask"]) == m else None
    if pm is None:
        return (fit - (1 - eps) * d.sum(dim=(1, 2)) / (2 * m * (m - 1))).mean()
    return (fit - (1 - eps) * (d * pm.to(d)[None, :, :, None]).sum(dim=(1, 2)) / (2 * int(pm.sum()))).mean()
