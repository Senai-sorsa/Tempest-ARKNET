"""Opt-in sub-grid wind (GX21 arm P, docs/results/REBUILD_LOCAL_EXPERIMENTS.md): fine-scale u, v structure between the
44 model heights, for flight-sim output grids finer than the model grid. Off by default (monte_carlo/profile subgrid=True).

delta = w - (w linearly interpolated through the model nodes), so every model-height value is untouched; w is a 1-D
fBm-like spectral draw on a 10 m grid (structure function ~ dz^beta) times a per-segment lognormal amplitude exp(s xi - s^2)
(E m^2 = 1, "patchy"). beta, amp (m/s) and s per band are the GX21 fit on GRUAN RS41 2017-21 (wind smoothed ~100 m by GRUAN,
so amplitudes at scales < 100 m are likely low: shortcut, refit on raw 1 s winds if sub-100 m structure matters).
Below 10 m and above 18 km above ground nothing is added. u and v get independent draws.
kind="raw" (FR-3/FR-6 opt-in): broken power-law spectrum refit on raw 1-2 s BUFR sondes (2017-18), so it already holds
every scale a balloon sees down to ~20 m: pair it with Dryden high-passed at 20 m (engine dryden_highpass_m=20).
"""
import numpy as np

from tempest.profiles import thermo as _thermo
from tempest_weather import _core

BANDS = ((0.0, 2000.0), (2000.0, 10000.0), (10000.0, 18000.0))
PARAMS = ((1.04, 0.279, 0.6), (0.89, 0.408, 0.4), (1.18, 0.211, 0.4))   # (beta, amp, s) per band, GX21 P fit
PARAMS_RAW = ((3.4, 1.5, 1000.0, 0.11, 0.6), (2.8, 1.5, 400.0, 0.049, 0.6), (3.1, 1.7, 800.0, 0.045, 0.3))   # (slope < break, slope > break, break wavelength m, amp, s); FR-3 final seed-0 fit, band-3 s 0.3 (FR-6 2019 judge PASS s0+s1, row 0ob)
FLAG = {"gx21": "subgrid-wind-gx21-statistical-not-model-output", "raw": "subgrid-wind-gx21raw-statistical-not-model-output"}
H = _core.HEIGHTS.astype(np.float64)
FINE = np.arange(10.0, 18000.1, 10.0)
SEG = np.clip(np.searchsorted(H, FINE, side="right") - 1, 0, len(H) - 2)
NODE = np.searchsorted(FINE, H)
BAND_OF_FINE = np.searchsorted([b for _, b in BANDS[:-1]], 0.5 * (H[SEG] + H[SEG + 1]), side="right")


def _node_interp(x):
    t = (FINE - H[SEG]) / (H[SEG + 1] - H[SEG]); xn = x[..., NODE]
    return xn[..., SEG] * (1 - t) + xn[..., SEG + 1] * t


def _spectral(beta, n, rng, bl=None, lb=None):
    N = 4096; k = np.fft.rfftfreq(N, d=10.0); a = np.zeros_like(k); a[1:] = k[1:] ** (-(beta + 1) / 2)
    if lb:                                                       # broken law: slope bl above the break wavelength lb, beta below
        kb = 1.0 / lb; a[1:] = np.where(k[1:] <= kb, k[1:] ** (-(bl + 1) / 2), kb ** (-(bl + 1) / 2) * (k[1:] / kb) ** (-(beta + 1) / 2))
    z = (rng.standard_normal((n, len(k))) + 1j * rng.standard_normal((n, len(k)))) * a
    return np.fft.irfft(z, n=N)[:, :len(FINE)]


def draw(n, rng, params=PARAMS, mult=None):
    """n sub-grid draws (n, len(FINE)) in m/s on FINE (m above ground), zero at every model height.
    mult (n, len(H) - 1): FR-4 opt-in per-segment amplitude (cond_mult) in place of the stationary lognormal patchiness."""
    d = np.zeros((n, len(FINE)))
    for b, p in enumerate(params):
        beta, amp, s = (p[0], p[3], p[4]) if len(p) == 5 else p
        w = _spectral(beta, n, rng, *(p[1:3] if len(p) == 5 else ())); w = (w - _node_interp(w)) * amp
        if mult is not None:
            w = w * mult[:, SEG]
        elif s > 0:
            w = w * np.exp(s * rng.standard_normal((n, len(H) - 1)) - s * s)[:, SEG]
        sel = BAND_OF_FINE == b; d[:, sel] = w[:, sel]
    return d


def add(cols, zq, seed, kind="gx21", state=None, peak=False):
    """cols {"u", "v": (n, len(zq))} on zq (m above ground) -> same dict with sub-grid u, v added (new arrays). kind "gx21" or "raw".
    state (FR-4 opt-in, kind "raw" only): dict(u, v, T (n, len(H)) model-height values, lat, month) -> state-conditional amplitude.
    peak (V3 s1.201 opt-in, needs state): cond_mult with PEAK_S / PEAK_R."""
    params = {"gx21": PARAMS, "raw": PARAMS_RAW}[kind]
    rng = np.random.default_rng([int(seed), 21]); n = cols["u"].shape[0]
    zc = np.clip(zq, FINE[0], FINE[-1]); inside = (zq >= FINE[0]) & (zq <= FINE[-1])
    out = dict(cols)
    if state is not None and kind != "raw":
        raise ValueError("the FR-4 conditional amplitude is fitted on the raw-sonde residual: use kind='raw'")
    if peak and state is None:
        raise ValueError("peak=True (s1.201) repairs the state-conditional amplitude: pass state")
    mult = None if state is None else cond_mult(state["u"], state["v"], state["T"], state["lat"], state["month"], np.random.default_rng([int(seed), 4]), peak=peak)
    for c in ("u", "v"):
        d = draw(n, rng, params, mult)
        out[c] = cols[c] + np.where(inside, np.stack([np.interp(zc, FINE, r) for r in d]), 0.0)
    return out


G0, GAMMA_D = 9.80665, 0.0098
T_A = (0.375, 0.268)        # 0m9 / FR-10 R1-S5 shear-sheet T' (K rms) for 0-2 and 2-10 km, fit 2017-18 raw BUFR, judged 2019 (0m9 row)
T_W = (0.95, 0.85)          # sheet weight per band; the rest is an incoherent draw
T_BETA = (None, 2.3)        # own small-scale slope of the incoherent part (None = Hilbert of an independent raw wind draw)
T_TOP = 10000.0             # 10-18 km failed its judge: straight-line T kept above


# FR-4 (0oe) opt-in state-conditional amplitude: log segment rms of the raw-sonde residual ~ the resolved node state (OLS on
# GRUAN/BUFR raw flights 2017-18; data/kit/rebuild/fr4_cond_amp.py export, tag ship_s0). Features: log N2, log shear, log Ri,
# z - z_trop (km, clipped +-6), its Gaussian bump, above-trop flag, speed / profile max, |lat| / 90, cos / sin season (SH folded).
FR4_COEF = (0.10752, 0.07835, -0.04918, -0.01651, 0.13336, 0.30473, 0.05139, 0.12515, 0.02827, 0.01697)
FR4_KSEG = (-1.06527, -1.10226, -1.15392, -1.17338, -1.18627, -1.21036, -1.22403, -1.22925, -1.22657, -1.22246, -1.26453, -1.27554,
            -1.28981, -1.29974, -1.30946, -1.31174, -1.31877, -1.32719, -1.34029, -1.34545, -1.34804, -1.34446, -1.33804, -1.32002,
            -1.2831, -1.24993, -1.21035, -1.16562, -1.11662, -1.03125, -1.00618, -1.0074, -1.02113, -1.02901, -1.03739, -1.03565,
            -1.03423, -1.03556, -1.01877, -1.0107, -1.01046, -1.01502, -1.01424)   # fit mean of F.coef per segment
FR4_C = (0.03791, 0.03418, 0.03278)      # per band 0.5 log mean exp(2 anomaly) on the fit set: keeps mean m^2 = 1
FR4_VAR = (0.0401, 0.03241, 0.03397)     # per band variance of the predictable anomaly; the rest of s^2 stays random
CP = _thermo.CP   # V3 s1.14: one source (1004.0, as the FR4 fit used)
MID = 0.5 * (H[:-1] + H[1:])
BAND_OF_SEG = np.searchsorted([b for _, b in BANDS[:-1]], MID, side="right")
PEAK_S = (0.5, 0.4, 0.2)   # V3 s1.201 opt-in (cond_mult / add peak=True): patchiness s per band refit on 2017-18 raw sondes
PEAK_R = (0.0, 0.8, 0.8)   # (docs/ideas/upper_levels_2026-12-22/scripts_flight/q2_detail_peaks.py); likeness r of neighbouring segments' random part


def _tropopause(Tf):
    """WMO lapse-rate tropopause (m) per row of T on FINE: lowest z > 5 km with lapse < 2 K/km there and over the next 2 km; NaN if none.
    Port of data/kit/rebuild/fr4_cond_amp.py tropopause."""
    lapse = -np.diff(Tf, axis=1) / 10.0 * 1000.0
    k2 = 200
    c = np.nancumsum(np.nan_to_num(lapse), axis=1)
    avg = np.full_like(lapse, np.nan)
    avg[:, :-k2] = (c[:, k2:] - c[:, :-k2]) / k2
    ok = (lapse < 2.0) & (avg < 2.0) & (FINE[None, :-1] > 5000.0)
    return np.where(ok.any(1), FINE[np.argmax(ok, 1)], np.nan)


def cond_mult(u, v, T, lat, month, rng, params=PARAMS_RAW, peak=False):
    """FR-4 opt-in: (n, len(H) - 1) amplitude factor per model segment from each draw's own resolved state (u, v, T (n, len(H))
    at the model heights, K for T; lat deg, month 1-12, scalars or (n,)). exp(F.coef - K_SEG - c_band + s_left xi - s_left^2),
    s_left = sqrt(max(s^2 - var_band, 0)) with s from params, so the band's mean m^2 is 1 on the fit set as the stationary draw.
    peak (V3 s1.201 opt-in): s from PEAK_S and xi_k = r xi_k-1 + sqrt(1 - r^2) xi_k with r from PEAK_R (largest 100 m wind change
    at 2-10 km was 1.23 x the sondes' with s .6 drawn separately per segment)."""
    u, v, T = (np.asarray(x, np.float64) for x in (u, v, T))
    n = len(u)
    lat = np.broadcast_to(np.asarray(lat, np.float64), (n,)); month = np.broadcast_to(np.asarray(month), (n,))
    dz = np.diff(H)
    du, dv, dT = (np.diff(x, axis=1) / dz for x in (u, v, T))
    Tm = 0.5 * (T[:, 1:] + T[:, :-1])
    N2 = np.clip(G0 / Tm * (dT + G0 / CP), 1e-6, None)
    S = np.clip(np.hypot(du, dv), 1e-4, None)
    spd = np.hypot(u, v)
    spm = 0.5 * (spd[:, 1:] + spd[:, :-1]) / np.maximum(spd.max(1, keepdims=True), 1.0)
    Tf = np.stack([np.interp(FINE, H, r) for r in T])
    zt = np.nan_to_num(_tropopause(Tf), nan=11000.0)
    dzt = np.clip((MID[None] - zt[:, None]) / 1000.0, -6, 6)
    mon = np.where(lat < 0, (month + 6 - 1) % 12 + 1, month)
    ph = 2 * np.pi * (mon - 1) / 12.0
    one = np.ones((1, len(MID)))
    F = np.stack([np.log(N2), np.log(S), np.log(N2 / S ** 2), dzt, np.exp(-dzt ** 2), (dzt > 0).astype(float), spm,
                  (np.abs(lat) / 90.0)[:, None] * one, np.cos(ph)[:, None] * one, np.sin(ph)[:, None] * one], -1)
    an = F @ np.asarray(FR4_COEF) - np.asarray(FR4_KSEG)[None]
    s = np.array(PEAK_S if peak else [p[-1] for p in params])[BAND_OF_SEG]
    sl = np.sqrt(np.maximum(s ** 2 - np.asarray(FR4_VAR)[BAND_OF_SEG], 0.0))
    xi = rng.standard_normal(an.shape)
    if peak:
        r = np.asarray(PEAK_R)[BAND_OF_SEG]
        for k in range(1, xi.shape[1]):
            xi[:, k] = r[k] * xi[:, k - 1] + np.sqrt(1 - r[k] ** 2) * xi[:, k]
    m = np.exp(an - np.asarray(FR4_C)[BAND_OF_SEG] + sl * xi - sl ** 2)
    return np.nan_to_num(m, nan=1.0)


class _Zeros:
    """stands in for a random stream: cond_mult without its random part"""
    standard_normal = staticmethod(np.zeros)


MEMBER_STREAM = 1249   # mr.49
T_MEMBER_STREAM = 1109   # mr.49, T'
MR49_LAW = dict(gain=(1.0291889834997017, 1.0059487902243207, .9230361054732978), patch=(.82265625, .78046875, 1.0),
                spread=(0.0, 0.0, .10390625000000003))   # fit on raw sondes to 2018 (v3_mr49_subgrid.py fit), PASS 0x4f on 2019


class _Streams:
    """One generator per member behind the numpy calls that draw() makes: row i only ever reads stream i."""
    def __init__(self, seed, stream, members):
        self.r = [np.random.default_rng([int(seed), stream, int(m)]) for m in members]

    def standard_normal(self, size):
        x = np.empty(size)
        for i, r in enumerate(self.r):
            r.standard_normal(out=x[i])
        return x

    def uniform(self, lo, hi, size):
        return np.concatenate([r.uniform(lo, hi, (1,) + tuple(size[1:])) for r in self.r])


def member_parts(u, v, T, lat, month, seed, members=None):
    """mr.49: the random parts of each member's own fixed stream [seed, MEMBER_STREAM, member] and its state part.
    -> dict(d (n, 2, len(FINE)) unit u, v detail, base (n, len(H) - 1) state amplitude, xi (n, len(H) - 1) patches, g (n,))"""
    n = len(u); members = np.arange(n) if members is None else np.asarray(members); one = np.ones((n, len(H) - 1))
    sl = _sl(); base = cond_mult(u, v, T, lat, month, _Zeros, peak=True) * np.exp(sl ** 2)
    r = np.asarray(PEAK_R)[BAND_OF_SEG]; rng = _Streams(seed, MEMBER_STREAM, members)
    g = rng.standard_normal((n, 1))[:, 0]; xi = rng.standard_normal((n, len(H) - 1)); d = np.stack([draw(n, rng, PARAMS_RAW, one) for _ in range(2)], 1)
    for k in range(1, xi.shape[1]):
        xi[:, k] = r[k] * xi[:, k - 1] + np.sqrt(1 - r[k] ** 2) * xi[:, k]
    return dict(d=d, base=base, xi=xi, g=g)


def _sl():
    """random patch size per segment, as cond_mult(peak=True)"""
    return np.sqrt(np.maximum(np.asarray(PEAK_S)[BAND_OF_SEG] ** 2 - np.asarray(FR4_VAR)[BAND_OF_SEG], 0.0))


def member_amp(parts, gain, patch, spread):
    """(n, len(H) - 1) amplitude from member_parts; gain, patch, spread per band: overall size, share of the patchiness kept,
    and the size of one fixed roughness factor per member. Mean square 1 before the gain."""
    a, q, t = (np.asarray(x, float)[BAND_OF_SEG] for x in (gain, patch, spread)); s = q * _sl(); g = parts["g"][:, None]
    return a * parts["base"] * np.exp(s * parts["xi"] - s ** 2 + t * g - t ** 2)


def member_detail(u, v, T, lat, month, seed, law, members=None):
    """mr.49 opt-in: sub-grid u, v (n, 2, len(FINE)) in m/s, zero at every model height, where member m reads only its own stream and
    its own profile, so it is the same for every number of members. law: dict(gain, patch, spread), three bands each. Not used unless called."""
    p = member_parts(u, v, T, lat, month, seed, members)
    return p["d"] * member_amp(p, law["gain"], law["patch"], law["spread"])[:, None, SEG]


def _nz(x):
    return x - _node_interp(x)


def _hilbert(x):
    F = np.fft.rfft(x, axis=-1); F[..., 1:] *= -1j; F[..., 0] = 0
    if x.shape[-1] % 2 == 0:
        F[..., -1] = 0
    return np.fft.irfft(F, n=x.shape[-1], axis=-1)


def _sheet(u, v, Tl, d2, d3, phi, rng):
    """per band below T_TOP: (band, its fine levels, shear sheet, incoherent part), both before scaling to a set size"""
    n = len(u)
    sc = Tl * np.sqrt(np.maximum(G0 / Tl * (np.gradient(Tl, FINE, axis=-1) + GAMMA_D), 1e-5)) / G0   # T N / g
    s2 = np.gradient(u, FINE, axis=-1) ** 2 + np.gradient(v, FINE, axis=-1) ** 2
    sh = _nz(np.cumsum(_nz(s2), -1) * 10.0 * Tl / G0)
    for b in range(2):
        sel = BAND_OF_FINE == b
        if T_BETA[b] is not None:
            p = PARAMS_RAW[b]; d2[:, sel] = _nz(_spectral(T_BETA[b], n, rng, p[1], p[2]))[:, sel]; inc = sc * d2
        else:
            inc = sc * _nz(_hilbert(d2 * np.cos(phi[:, b])[:, None] + d3 * np.sin(phi[:, b])[:, None]))
        yield b, sel, sh, inc


def tprime(u, v, Tl, rng):
    """Opt-in shear-sheet T' (n, len(FINE)) in K below T_TOP, zero at every model height and above. u, v = full fine-grid wind
    (straight-line + raw sub-grid), Tl = straight-line T on FINE. Port of data/kit/rebuild/fr10_tsub.py tprime (sheet arm)."""
    n = len(u); d2 = draw(n, rng, PARAMS_RAW); d3 = draw(n, rng, PARAMS_RAW); phi = rng.uniform(0, np.pi, (n, 3))
    def unit(x, sel):   # audit S1-02: an all-zero part (calm synthetic wind) stays zero instead of 0/0
        rms = np.sqrt(np.mean(x[:, sel] ** 2))
        return x / rms if rms > 1e-12 else np.zeros_like(x)
    out = np.zeros_like(u)
    for b, sel, sh, inc in _sheet(u, v, Tl, d2, d3, phi, rng):
        out[:, sel] = (T_A[b] * (T_W[b] * unit(sh, sel) + np.sqrt(1 - T_W[b] ** 2) * unit(inc, sel)))[:, sel]
    out[:, FINE >= T_TOP] = 0.0
    return out


T_REF = ((0.5497, 0.1740), (0.5014, 5.3678))   # rms (sheet, incoherent) at 0-2 and 2-10 km: v3_mr49_tprime.py fit, 600 sondes 2017-18, 32 seeds, mr.49 wind


def member_sheet(u, v, Tl, seed, members=None):
    """mr.49: _sheet() where member m reads only its own fixed stream [seed, T_MEMBER_STREAM, m]"""
    n = len(u); rng = _Streams(seed, T_MEMBER_STREAM, np.arange(n) if members is None else members)
    d2 = draw(n, rng, PARAMS_RAW); d3 = draw(n, rng, PARAMS_RAW); phi = rng.uniform(0, np.pi, (n, 3))
    return _sheet(u, v, Tl, d2, d3, phi, rng)


def member_tprime(u, v, Tl, seed, members=None, ref=None):
    """mr.49 opt-in: tprime() with a fixed scale (T_REF) in place of the rms over the drawn members, so a member does not change with their
    number and keeps its own size. u, v must be the 10 m wind on FINE: read back from coarser output the sheet part shrinks (.8 at 50 m, .5 at 250 m)."""
    ref = T_REF if ref is None else ref; out = np.zeros_like(u)
    for b, sel, sh, inc in member_sheet(u, v, Tl, seed, members):
        out[:, sel] = (T_A[b] * (T_W[b] * sh / ref[b][0] + np.sqrt(1 - T_W[b] ** 2) * inc / ref[b][1]))[:, sel]
    out[:, FINE >= T_TOP] = 0.0
    return out


T_LAW = "sheet"          # mr.49: law of the per-member T'. "theta" = member_theta (opt-in, not released: missed its rule on the fit stations, 0xab)
T_THETA_STREAM = 1151
T_THETA = dict(s=(1.1, .8), L=(70.0, 40.0), beta=(.15, .15), e=(.007, .007), tau=(.6, .3))   # 0-2 and 2-10 km


def _ar(z, L):
    """unit AR(1) along the 10 m levels from white z (n, K); L (K,) = length in m at each level"""
    r = np.exp(-10.0 / L); q = np.sqrt(1 - r ** 2); x = np.empty_like(z); x[:, 0] = z[:, 0]
    for i in range(1, z.shape[1]):
        x[:, i] = r[i] * x[:, i - 1] + q[i] * z[:, i]
    return x


def _layer_mean(x):
    """mean over the 10 m steps of each model layer, spread back to the steps"""
    g = SEG[:x.shape[1]]; at = NODE[:g[-1] + 1]
    return (np.add.reduceat(x, at, axis=1) / np.bincount(g))[:, g]


def theta_parts(u, v, Tl, seed, members=None):
    """what member_theta() needs before its constants: bg (K/m to the dry adiabat, per layer), l (log shear^2 minus its layer mean), white draws z1, z2, h"""
    K = int((FINE < T_TOP).sum()); ns = int(SEG[K - 1]) + 1; n = len(u)
    bg = np.maximum(np.diff(Tl[:, NODE[:ns + 1]], axis=1) / np.diff(H)[:ns] + GAMMA_D, 0.0)
    s2 = np.gradient(u, FINE, axis=1) ** 2 + np.gradient(v, FINE, axis=1) ** 2
    p = np.pad(s2[:, :K + 2], ((0, 0), (2, 0)), mode="edge"); l = np.log(sum(p[:, i:i + K] for i in range(5)) / 5.0 + 1e-6)
    rng = _Streams(seed, T_THETA_STREAM, np.arange(n) if members is None else members)
    return dict(bg=bg, l=l - _layer_mean(l), z1=rng.standard_normal((n, K)), z2=rng.standard_normal((n, K)), h=rng.standard_normal((n, ns)))


def theta_draw(p, law):
    """T' (n, K) in K from theta_parts(): the potential temperature step of a 10 m level is the layer's own step times a positive weight of mean 1
    (thin stable sheets between mixed layers), so this part cannot pass the dry adiabat; e is a small free part. Zero at every model height."""
    K = p["l"].shape[1]; g = SEG[:K]; s, L, beta, e, tau = (np.asarray(law[k], float)[BAND_OF_FINE[:K]] for k in ("s", "L", "beta", "e", "tau"))
    w = np.exp(s * np.exp(tau * p["h"][:, g]) * _ar(p["z1"], L) + beta * p["l"]); w /= _layer_mean(w)
    a = e * _ar(p["z2"], np.full(K, 30.0)); step = p["bg"][:, g] * (w - 1.0) * 10.0 + a - _layer_mean(a)
    return np.cumsum(step, 1) - step


def member_theta(u, v, Tl, seed, members=None, law=None):
    """mr.49 opt-in (iss.55), in place of member_tprime(): T' sized by each layer's own distance to the dry adiabat. Dry air only: cloud layers not tested."""
    out = np.zeros_like(u); t = theta_draw(theta_parts(u, v, Tl, seed, members), T_THETA if law is None else law); out[:, :t.shape[1]] = t
    return out


def line(x):
    """straight lines between the model heights: (n, len(H)) -> (n, len(FINE))"""
    t = (FINE - H[SEG]) / (H[SEG + 1] - H[SEG]); x = np.asarray(x, float)
    return x[:, SEG] * (1 - t) + x[:, SEG + 1] * t


def add_members(cols, zq, state, seed, temp=False, hydrostatic=None, t_law=None):
    """mr.49 opt-in, in place of add(..., "raw", state) and add_t(): sub-grid u, v (and T' with temp=True) where member m is the same
    for every number of members and every output step. state as in add(). t_law: "sheet" or "theta" (None = T_LAW)."""
    q = [np.asarray(state[k], float) for k in ("u", "v", "T")]; d = member_detail(*q, state["lat"], state["month"], seed, MR49_LAW)
    zc = np.clip(zq, FINE[0], FINE[-1]); inside = (zq >= FINE[0]) & (zq <= FINE[-1]); out = dict(cols)
    for k, c in enumerate(("u", "v")):
        out[c] = cols[c] + np.where(inside, np.stack([np.interp(zc, FINE, r) for r in d[:, k]]), 0.0)
    return _put_t(out, zq, {"sheet": member_tprime, "theta": member_theta}[T_LAW if t_law is None else t_law](line(q[0]) + d[:, 0], line(q[1]) + d[:, 1], line(q[2]), seed), hydrostatic) if temp else out


T_HYDROSTATIC = True   # blueprint P0-2 (V3 0s4): after T' re-integrate p upward (rocketry._reintegrate_p, as spread_scale 0s0);
                       # False = the old fixed-p shortcut (rho * T / T1). Only reached with subgrid_t / realism="flight" (opt-in).


def add_t(cols, zq, seed, hydrostatic=None):
    """0m9 opt-in: cols after add(..., "raw") plus the un-perturbed wind base -> temp with T' below 10 km; with "p" and "rho" in cols
    p is re-integrated hydrostatically and rho = p / (Rd Tv) (hydrostatic=None -> T_HYDROSTATIC, 0s4); otherwise / with
    hydrostatic=False rho is rescaled at fixed p (ideal gas). sos ~ sqrt(T). cols needs "u", "v", "temp" (K) on zq (m above ground).
    shortcut: the straight-line base is re-sampled from zq, so zq coarser than the model heights loses node detail; use step_m <= 50."""
    rng = np.random.default_rng([int(seed), 109])
    f = lambda x: np.stack([np.interp(FINE, zq, r) for r in x])
    u, v, Tl = f(cols["u"]), f(cols["v"]), _node_interp(f(cols["temp"]))
    return _put_t(cols, zq, tprime(u, v, Tl, rng), hydrostatic)


def _put_t(cols, zq, tp, hydrostatic=None):
    """cols with T' (on FINE) added to temp, and p, rho, sos made to match"""
    inside = (zq >= FINE[0]) & (zq < T_TOP)
    d = np.where(inside, np.stack([np.interp(np.clip(zq, FINE[0], FINE[-1]), FINE, r) for r in tp]), 0.0)
    out = dict(cols); T1 = cols["temp"] + d
    out["temp"] = T1
    hyd = T_HYDROSTATIC if hydrostatic is None else bool(hydrostatic)
    if hyd and "rho" in cols and "p" in cols:   # zq above ground: g(z) is off by < 0.1 % at high sites, on a ~1e-4 correction
        from .rocketry import _reintegrate_p
        rh = cols.get("rh", np.zeros_like(T1))
        out["p"], out["rho"] = _reintegrate_p(np.asarray(zq, float), cols["p"], cols["rho"], cols["temp"], rh, T1, rh)
    elif "rho" in cols:
        out["rho"] = cols["rho"] * cols["temp"] / T1
    if "sos" in cols:
        out["sos"] = cols["sos"] * np.sqrt(T1 / cols["temp"])
    return out


def _check():
    rng = np.random.default_rng(0); d = draw(300, rng)
    assert np.allclose(d[:, NODE], 0, atol=1e-12)                                   # model heights untouched
    assert BAND_OF_FINE[FINE < 1900].max() == 0 and BAND_OF_FINE[FINE > 10600].min() == 2
    k = 20; m = (FINE[:-k] >= 2000) & (FINE[:-k] + 200 <= 10000)                        # 200 m increments, 2-10 km
    sd = np.std((d[:, k:] - d[:, :-k])[:, m]); assert abs(sd / 1.44 - 1) < 0.1, sd   # GX21 P: 1.743 sqrt(1.018^2 - 0.596^2) = 1.44 m/s
    zq = np.array([0.0, 5.0, 10.0, 75.0, 2250.0, 18000.0, 18500.0]); c = {"u": np.zeros((3, 7)), "v": np.ones((3, 7))}
    o = add(c, zq, 1); o2 = add(c, zq, 1)
    assert np.array_equal(o["u"], o2["u"]) and np.all(o["u"][:, [0, 1, 2, 5, 6]] == 0) and np.all(o["u"][:, [3, 4]] != 0)
    assert np.all(c["u"] == 0)                                                        # input not modified
    r = draw(200, np.random.default_rng(0), PARAMS_RAW); assert np.allclose(r[:, NODE], 0, atol=1e-12)
    import importlib.util, pathlib                                                    # raw kind = the FR-3 kit generator (delta2, no patches) on the same draws
    kit = pathlib.Path(__file__).resolve().parents[1] / "data" / "kit" / "rebuild" / "gx21_raw_refit.py"
    if kit.exists():
        import sys; sys.path.insert(0, str(kit.parent)); spec = importlib.util.spec_from_file_location("rr", kit); rr = importlib.util.module_from_spec(spec); spec.loader.exec_module(rr)
        p0 = tuple(tuple(q[:4]) + (0.0,) for q in PARAMS_RAW)
        assert np.allclose(draw(5, np.random.default_rng(3), p0), rr.delta2([list(q) for q in p0], 5, np.random.default_rng(3), False))
    assert add(c, zq, 1, "raw")["u"][0, 3] != o["u"][0, 3]
    # 0m9 T': zero at nodes and >= 10 km, band rms = T_A, deterministic, input untouched
    rng = np.random.default_rng(5); n = 200
    Tl = np.tile(288.0 - 0.0065 * np.minimum(FINE, 11000.0), (n, 1)); Tl = _node_interp(Tl)
    u = _node_interp(np.tile(5 + FINE / 1000.0, (n, 1))) + draw(n, rng, PARAMS_RAW); v = draw(n, rng, PARAMS_RAW)
    tp = tprime(u, v, Tl, rng)
    assert np.allclose(tp[:, NODE], 0, atol=1e-9) and np.all(tp[:, FINE >= T_TOP] == 0)
    for b in range(2):
        sel = (BAND_OF_FINE == b) & (FINE < T_TOP); assert abs(np.sqrt(np.mean(tp[:, sel] ** 2)) / T_A[b] - 1) < 0.05
    zq = np.arange(0.0, 12001.0, 20.0); ct = {"u": u[:3, ::2][:, :len(zq)], "v": v[:3, ::2][:, :len(zq)], "temp": np.interp(zq, FINE, Tl[0])[None].repeat(3, 0),
          "rho": np.ones((3, len(zq))), "sos": np.full((3, len(zq)), 340.0)}
    ct["u"] = np.stack([np.interp(zq, FINE, r) for r in u[:3]]); ct["v"] = np.stack([np.interp(zq, FINE, r) for r in v[:3]])
    keep = {k: x.copy() for k, x in ct.items()}; a1 = add_t(ct, zq, 7); a2 = add_t(ct, zq, 7)
    assert all(np.array_equal(ct[k], keep[k]) for k in ct) and np.array_equal(a1["temp"], a2["temp"])
    dT = a1["temp"] - ct["temp"]; assert np.all(dT[:, zq >= T_TOP] == 0) and np.all(dT[:, zq < FINE[0]] == 0) and np.abs(dT[:, (zq > 100) & (zq < 9000)]).max() > 0
    assert np.allclose(a1["rho"] * a1["temp"], ct["rho"] * ct["temp"])
    ts = pathlib.Path(__file__).resolve().parents[1] / "data" / "kit" / "rebuild" / "fr10_tsub.py"
    if ts.exists() and kit.exists():                                                  # bit-exact vs the kit sheet arm below 10 km
        spec = importlib.util.spec_from_file_location("ts", ts); tk = importlib.util.module_from_spec(spec); spec.loader.exec_module(tk)
        ref = tk.tprime(u, v, Tl, np.array(T_A + (0.432,)), None, np.random.default_rng(9), 0.0, np.array(T_W + (0.95,)), (u, v), [None, 2.3, 0.6])
        sel = FINE < T_TOP; assert np.array_equal(ref[:, sel], tprime(u, v, Tl, np.random.default_rng(9))[:, sel])


if __name__ == "__main__":
    _check(); print("tempest_arknet.subgrid self-check ok")
