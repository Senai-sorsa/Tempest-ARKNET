"""Numerics copied from the main package so this folder stands alone (numpy only). A parity test in the main repo
(tests/test_tool_parity.py) compares every function here with its original; change both together.
"""
import numpy as np

HEIGHTS = np.array([10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000] + list(range(2500, 18001, 500)), dtype=np.float32)
PROFILE = ["u", "v", "T", "RH"]
SURFACE = ["t2m", "sp", "rh2m"]
NH = len(HEIGHTS)
RD, RV, G0, R_EARTH, GAMMA = 287.05, 461.5, 9.80665, 6371000.0, 1.4
SOS_VARIABLE = False   # REBUILD T13 opt-in: thermo_column's a (and tempest_arknet's sos) use variable gamma; False = fixed 1.4 (past behaviour)
EPS = RD / RV


def from_diff(d):
    return np.cumsum(d, axis=-1)


def standard_pressure(z):
    return 101325.0 * (1 - 2.25577e-5 * np.asarray(z, np.float64)) ** 5.25588


def es_liquid(t):
    return 611.21 * np.exp(17.502 * (t - 273.16) / (t - 32.19))


def rh_from_dpd(t, lnd):
    td = np.maximum(t - np.maximum(np.expm1(np.clip(lnd, None, 5.0)), 0.0), 50.0)   # audit #2: never at or below the Tetens pole (32.19 K), where the ratio flips to ~100 %
    return 100.0 * es_liquid(td) / es_liquid(t)


def clip_ranges(phys):
    i = PROFILE.index("RH") * NH
    phys[..., i:i + NH] = np.clip(phys[..., i:i + NH], 0, 100)
    phys[..., NH * len(PROFILE) + SURFACE.index("rh2m")] = np.clip(phys[..., NH * len(PROFILE) + SURFACE.index("rh2m")], 0, 100)
    return phys


def to_physical(raw, rh_target="rh"):
    """(..., 179) raw targets (surface value + neighbour differences, then t2m, sp, rh2m) -> physical values."""
    n, p = NH, len(PROFILE)
    prof = from_diff(raw[..., :n * p].reshape(*raw.shape[:-1], p, n))
    rest = raw[..., n * p:]
    if rh_target == "dpd":
        prof = np.array(prof, dtype=np.float64)
        prof[..., PROFILE.index("RH"), :] = rh_from_dpd(prof[..., PROFILE.index("T"), :], prof[..., PROFILE.index("RH"), :])
        rest = np.array(rest, dtype=np.float64)
        rest[..., SURFACE.index("rh2m")] = rh_from_dpd(rest[..., SURFACE.index("t2m")], rest[..., SURFACE.index("rh2m")])
        prof, rest = prof.astype(raw.dtype), rest.astype(raw.dtype)
    return clip_ranges(np.concatenate([prof.reshape(*raw.shape[:-1], n * p), rest], axis=-1))


def _standardise(x):
    lo, med, hi = np.quantile(x, [0.05, 0.5, 0.95], axis=1, keepdims=True)
    hw = (hi - lo) / 2
    hw = np.maximum(hw, 0.1 * np.median(hw, axis=0, keepdims=True) + 1e-6)
    return (x - med) / hw, med, hw


def calibrate(table, samples, clip=True):
    """Range calibration (per-column quantile map). samples (N, m, D) with m equal to the m the table was fitted with."""
    if "m" in table and int(table["m"]) != samples.shape[1]:
        raise ValueError(f"calibration fitted with m = {int(table['m'])}, applied to m = {samples.shape[1]}")
    z, med, hw = _standardise(samples.astype(np.float64))
    qz, qu = table["qz"], table["qu"]
    out = np.empty_like(z)
    for j in range(z.shape[-1]):
        a, b, zj = qz[:, j], qu[:, j], z[..., j]
        a = np.maximum.accumulate(a + np.arange(len(a)) * 1e-9)
        y = np.interp(zj, a, b)
        lo_s = (b[4] - b[0]) / max(a[4] - a[0], 1e-9)
        hi_s = (b[-1] - b[-5]) / max(a[-1] - a[-5], 1e-9)
        y = np.where(zj < a[0], b[0] + (zj - a[0]) * lo_s, y)
        out[..., j] = np.where(zj > a[-1], b[-1] + (zj - a[-1]) * hi_s, y)
    res = (med + out * hw).astype(samples.dtype)
    return clip_ranges(res) if clip else res


def gravity(z_asl):
    return G0 * (R_EARTH / (R_EARTH + z_asl)) ** 2


def mixing_q(t, rh, p):
    e = np.minimum(np.clip(rh, 0, 100) / 100.0 * es_liquid(t), 0.99 * p)   # blueprint A-2: es > p at low p (>45 km) made q < 0
    return EPS * e / (p - (1 - EPS) * e)


def gamma_moist(t, q):
    """REBUILD T13 (Earth-GRAM 2026 variable-gamma parity): cp / cv of moist air. Dry cp follows T (1002 J/kg/K at 200 K to
    1005 at 300 K; N2 / O2 vibration), vapour cp 1850 J/kg/K. ~1.4015 cold and dry, ~1.397 warm and humid (q = 0.02).
    shortcut: fixed N2 / O2 composition, valid to ~60 km; add atomic O / mean molar mass when outputs go above that."""
    cpd = 1002.0 + 0.03 * (np.clip(t, 180.0, 330.0) - 200.0)
    cp, cv = cpd * (1 - q) + 1850.0 * q, (cpd - RD) * (1 - q) + (1850.0 - RV) * q
    return cp / cv


def thermo_column(z_agl, T, rh, ps, t_sfc=None, rh_sfc=None, z_sfc=0.0):
    """p (Pa), rho (kg/m3), a (m/s), q, tv along a profile by hypsometric integration (see tempest.profiles.thermo)."""
    z_agl = np.asarray(z_agl, np.float64)
    T, rh, ps = (np.asarray(x, np.float64) for x in (T, rh, ps))
    t0 = T[..., 0] if t_sfc is None else np.asarray(t_sfc, np.float64)
    r0 = rh[..., 0] if rh_sfc is None else np.asarray(rh_sfc, np.float64)
    zs = np.asarray(z_sfc, np.float64)
    z_edges = np.concatenate([[0.0], z_agl])
    dz = np.diff(z_edges)
    g = gravity(zs[..., None] + 0.5 * (z_edges[1:] + z_edges[:-1]))
    t_all = np.concatenate([t0[..., None], T], -1)
    r_all = np.concatenate([r0[..., None], rh], -1)
    tv = t_all
    for _ in range(2):
        inc = g * dz / (RD * 0.5 * (tv[..., 1:] + tv[..., :-1]))
        p_all = ps[..., None] * np.exp(-np.concatenate([np.zeros_like(inc[..., :1]), np.cumsum(inc, -1)], -1))
        q_all = mixing_q(t_all, r_all, p_all)
        tv = t_all * (1 + (RV / RD - 1) * q_all)
    p, q, tvl = p_all[..., 1:], q_all[..., 1:], tv[..., 1:]
    # a: fixed gamma unless SOS_VARIABLE; a_vg is always the variable-gamma speed of sound (R_moist T = RD Tv)
    a_vg = np.sqrt(gamma_moist(t_all[..., 1:], q) * RD * tvl)
    return dict(p=p, rho=p / (RD * tvl), a=a_vg if SOS_VARIABLE else np.sqrt(GAMMA * RD * tvl), q=q, tv=tvl, a_vg=a_vg)


def feature_matrix(names, lat, lon, elev_site, elev_grid, doy, solar_hour, year, oni, wwv, qbo30, qbo50, gmst=None, oni_lag3=None):
    """Inputs in the order the model was trained with (`names` comes from the exported model)."""
    a = 2 * np.pi * np.asarray(doy, float) / 365.25
    h = 2 * np.pi * np.asarray(solar_hour, float) / 24.0
    oni = np.asarray(oni, float)
    cols = dict(lat=lat, lon=lon, elev_site=elev_site, elev_grid=elev_grid, doy_sin=np.sin(a), doy_cos=np.cos(a), hour_sin=np.sin(h),
                hour_cos=np.cos(h), year=year, oni=oni, wwv=wwv, qbo30=qbo30, qbo50=qbo50, oni_pos=np.maximum(oni, 0), oni_neg=np.minimum(oni, 0))
    if gmst is not None:
        cols["gmst"] = gmst
    if oni_lag3 is not None:
        cols["oni_lag3"] = oni_lag3
    missing = [k for k in names if k not in cols]
    if missing:
        raise ValueError(f"model needs inputs {missing} that were not supplied")
    return np.stack(np.broadcast_arrays(*[np.asarray(cols[k], float) for k in names]), axis=-1).astype(np.float32)


LAPSE, SHIFT_SCALE = 0.0065, 1500.0
RH_SHIFT_BLEND = False   # AU-9 switch back: True restores the old second fade of the humidity change (under-applied aloft)


def _pbl_top(T):
    """(n, NH) temperature profiles -> boundary-layer depth (m): first height with theta 1 K above the lowest level, clamped to 200 .. 3000 m (1200 m if never)."""
    theta = np.asarray(T, np.float64) + (G0 / 1004.7) * HEIGHTS[None, :]
    hit = (theta - theta[:, :1]) >= 1.0
    return np.clip(np.where(hit.any(1), HEIGHTS[hit.argmax(1)], 1200.0), 200.0, 3000.0)


def site_shift(phys, dz, shift_mode=None, top_m=1500.0):
    """(n, 179) values at the grid elevation -> the site elevation `dz` metres higher (in place; dz a number or one value per row): sp hypsometric, t2m with the standard
    lapse rate, the temperature profile with a shift that fades with height (-lapse * dz * exp(-z / 1500 m): no jump between 2 m and 10 m), humidity keeping its dew point
    where the shift acts.
    shift_mode (IL-132, opt-in; None = the fade above): the fade changes dT/dz by LAPSE * dz / 1500 m (2.17 K/km at dz = 500 m). "const": the full shift up to top_m, then the fade;
    "pbl": the same with the top at each profile's own boundary-layer depth (first height where theta has risen 1 K above the lowest level)."""
    nh = NH
    dz = np.broadcast_to(np.asarray(dz, np.float64), (len(phys),))
    d2 = dz[:, None]
    t = phys[:, 4 * nh].astype(np.float64)
    phys[:, 4 * nh + 1] *= np.exp(-G0 * dz / (RD * (t - LAPSE * dz / 2)))
    if shift_mode not in (None, "const", "pbl"):                      # audit AUD-086: a typo ran 'pbl'
        raise ValueError(f"shift_mode must be None, 'const' or 'pbl', got {shift_mode!r}")
    if shift_mode is None:
        w = np.exp(-HEIGHTS / SHIFT_SCALE)
    else:
        top = np.full((len(phys), 1), float(top_m)) if shift_mode == "const" else _pbl_top(phys[:, 2 * nh:3 * nh])[:, None]
        w = np.where(HEIGHTS[None, :] <= top, 1.0, np.exp(-(HEIGHTS[None, :] - top) / SHIFT_SCALE))
    t_old = phys[:, 2 * nh:3 * nh].astype(np.float64)
    t_new = t_old - LAPSE * d2 * w
    rh = phys[:, 3 * nh:4 * nh]
    kept = rh * es_liquid(t_old) / es_liquid(t_new)                         # AU-9: t_new already carries the fade w, so the dew point is kept fully
    phys[:, 3 * nh:4 * nh] = np.clip(kept * w + rh * (1 - w) if RH_SHIFT_BLEND else kept, 0, 100)
    phys[:, 2 * nh:3 * nh] = t_new
    phys[:, 4 * nh + 2] = np.clip(phys[:, 4 * nh + 2] * es_liquid(t) / es_liquid(t - LAPSE * dz), 0, 100)
    phys[:, 4 * nh] = t - LAPSE * dz
    return phys


def bilinear(grid_lat, grid_lon, lat, lon):
    """The (up to) four grid points around (lat, lon) and their bilinear weights -> (point indices (k,), weights (k,)); a query on a grid point gives that point alone.
    Falls back to spherical inverse-distance weights over the 4 nearest points on non-rectangular / scattered global grids (or grids with holdout holes)."""
    glat, glon = np.asarray(grid_lat, np.float64), np.asarray(grid_lon, np.float64)
    ulat, ulon = np.unique(np.round(glat, 4)), np.unique(np.round(glon, 4))
    index = {(round(float(a), 4), round(float(b), 4)): i for i, (a, b) in enumerate(zip(glat, glon))}

    def axis(u, x):
        if len(u) == 1:
            return (u[0], u[0]), (1.0, 0.0)
        j = int(np.clip(np.searchsorted(u, x, "right"), 1, len(u) - 1))
        f = float(np.clip((x - u[j - 1]) / (u[j] - u[j - 1]), 0.0, 1.0))
        return (u[j - 1], u[j]), (1.0 - f, f)

    (la0, la1), (wa0, wa1) = axis(ulat, lat)
    if len(ulon) > 1 and (ulon[-1] - ulon[0]) > 180.0:
        lon = (float(lon) - ulon[0]) % 360.0 + ulon[0]                                  # query into the grid's own convention (-180..180 or 0..360)
    elif len(ulon) > 1 and not ulon[0] <= lon <= ulon[-1]:                          # audit D3-005: a regional grid in the other convention (0..360 vs -180..180)
        c = 0.5 * (ulon[0] + ulon[-1])
        lon = (float(lon) - c + 180.0) % 360.0 - 180.0 + c
    if len(ulon) > 1 and (ulon[-1] - ulon[0]) > 180.0 and (lon < ulon[0] or lon > ulon[-1]):
        gap = (ulon[0] + 360.0) - ulon[-1]
        f = float(np.clip(((lon - ulon[-1]) % 360.0) / gap, 0.0, 1.0))
        (lo0, lo1), (wo0, wo1) = (ulon[-1], ulon[0]), (1.0 - f, f)
    else:
        (lo0, lo1), (wo0, wo1) = axis(ulon, lon)
    pts, wts = [], []
    missing = False
    for la, wa in ((la0, wa0), (la1, wa1)):
        for lo, wo in ((lo0, wo0), (lo1, wo1)):
            if wa * wo > 1e-9:
                idx = index.get((round(float(la), 4), round(float(lo), 4)))
                if idx is None:
                    missing = True
                    break
                pts.append(idx)
                wts.append(wa * wo)
        if missing:
            break
    if not missing and pts:
        w = np.array(wts)
        return np.array(pts), w / w.sum()
    la_r, lo_r = np.deg2rad(glat), np.deg2rad(glon)
    qla, qlo = np.deg2rad(float(lat)), np.deg2rad(float(lon))
    cos_d = np.clip(np.sin(la_r) * np.sin(qla) + np.cos(la_r) * np.cos(qla) * np.cos(lo_r - qlo), -1.0, 1.0)
    dist = np.arccos(cos_d)
    k = min(4, len(glat))
    near = np.argsort(dist)[:k]
    if dist[near[0]] < 1e-8:
        return np.array([int(near[0])]), np.array([1.0])
    w = 1.0 / np.maximum(dist[near], 1e-12)
    return near.astype(int), w / w.sum()


def allocate(weights, blocks, rng):
    """Whole blocks per point in proportion to the weights (largest remainder, ties by chance): [counts] summing to `blocks`."""
    exact = np.asarray(weights) * blocks
    c = np.floor(exact).astype(int)
    rest = blocks - c.sum()
    if rest:
        order = np.argsort(-(exact - c) + 1e-9 * rng.random(len(c)))
        c[order[:rest]] += 1
    return c


# ---- shape post-processing (copied from tempest/calibrate/{seasonal,shuffle,shear_map}.py; optional assets, absent = skipped) ----
# ---- loop 2 H1: PIT recalibration at a damped strength (copied from tempest/calibrate/pit_recal.py apply) ----
PIT_GRID = np.linspace(0.0, 1.0, 201)


def pit_apply(ginv, groups, x, damp=1.0, keep_order=True):
    """x (N, m, D) -> samples read at the recalibrated quantile levels (sorted along m); damp 1 = full correction, 0.5 = half way. ginv (G, 201), groups (D,)."""
    m = x.shape[1]
    lev = (np.arange(m) + 0.5) / m
    xs = np.sort(x, axis=1)
    out = xs.copy()                                                   # audit AUD-075: columns of an unknown group kept garbage; now left unchanged
    groups = np.asarray(groups)
    for g in range(ginv.shape[0]):
        pos = np.clip(np.interp(lev, PIT_GRID, ginv[g]) * m - 0.5, 0, m - 1)
        i0 = np.floor(pos).astype(int)
        i1 = np.minimum(i0 + 1, m - 1)
        w = (pos - i0)[None, :, None]
        cols = groups == g
        out[:, :, cols] = xs[:, i0][:, :, cols] * (1 - w) + xs[:, i1][:, :, cols] * w
    res = (xs + damp * (out - xs) if damp != 1.0 else out).astype(x.dtype)
    if keep_order:                                                    # IL-140 (ON by default since 2026-11-08; False = sorted members, as before): original member order, ranks per column kept
        res = np.take_along_axis(res, np.argsort(np.argsort(x, axis=1), axis=1), axis=1)
    return res


def seasonal_apply(scale, x, month):
    """x (N, m, D), month (N,) 1..12, scale (12, D) -> widened copy about each row's median (ranks kept)."""
    s = np.asarray(scale)[np.asarray(month, int) - 1][:, None, :]
    med = np.median(x, axis=1, keepdims=True)
    return clip_ranges((med + s * (x - med)).astype(x.dtype))


def shuffle_apply(x, template):
    """x, template (N, m, D): each column's samples handed out in the rank order of the template's column (marginals unchanged)."""
    ranks = np.argsort(np.argsort(template, axis=1), axis=1)
    return np.take_along_axis(np.sort(x, axis=1), ranks, axis=1)


def lapse_apply(table, x, smooth=9):
    """L21b: lapse-rate quantile map (IL-162), the numpy runtime copy of tempest.calibrate.lapse_map.apply. table: xk, yk (bands, K) knots; x (S, m, D) physical, T in columns 2 NH .. 3 NH.
    Per band (0-1, 1-5, 5-12, 12-18 km) the layer lapse rate is mapped above the band's median (identity below, slope 1 beyond the last knot), the change is accumulated up the column and only
    its rough part is kept (high-pass), with the lowest level pinned."""
    mid = HEIGHTS[1:].astype(np.float64)
    dz = np.diff(HEIGHTS.astype(np.float64)) / 1000.0
    band = np.digitize(mid, [1000, 5000, 12000])
    t0 = 2 * NH
    out = x.copy()
    t = x[..., t0:t0 + NH].astype(np.float64)
    dT = np.diff(t, axis=-1)
    L = -dT / dz
    L2 = L.copy()
    for b in range(len(table["xk"])):
        sel = band == b
        xk, yk = np.asarray(table["xk"][b], np.float64), np.asarray(table["yk"][b], np.float64)
        v = L[..., sel]
        mapped = np.interp(v, xk, yk) + np.where(v > xk[-1], v - xk[-1], 0.0)
        L2[..., sel] = np.where(v <= xk[0], v, mapped)
    delta = np.cumsum(-L2 * dz - dT, axis=-1)
    delta = np.concatenate([np.zeros_like(delta[..., :1]), delta], axis=-1)
    rough = delta - _uniform_filter_nearest(delta, smooth)
    rough = rough - rough[..., :1]
    out[..., t0:t0 + NH] = (t + rough).astype(x.dtype)
    return out


def shuffle_apply_ranks(x, ranks):
    """Same as shuffle_apply with the template given as per-column ranks along the sample axis (uint8, as stored in the assets)."""
    return np.take_along_axis(np.sort(x, axis=1), np.asarray(ranks, np.int64), axis=1)


def _uniform_filter_nearest(a, size):
    """scipy.ndimage.uniform_filter1d(a, size, axis=-1, mode='nearest') in numpy (odd or even size, origin 0)."""
    lo = size // 2
    hi = size - 1 - lo
    pad = np.concatenate([np.repeat(a[..., :1], lo, -1), a, np.repeat(a[..., -1:], hi, -1)], -1)
    c = np.cumsum(np.concatenate([np.zeros_like(pad[..., :1]), pad], -1), -1)
    return (c[..., size:] - c[..., :-size]) / size


def gauss_smoother(heights, sigma_m):
    """(n, n) row-normalised Gaussian smoothing matrix over the model heights with the width sigma_m in METRES (IL-137: a window counted in heights is 1.2 km wide near the ground, 4.5 km aloft)."""
    h = np.asarray(heights, float)
    w = np.exp(-0.5 * ((h[:, None] - h[None, :]) / float(sigma_m)) ** 2)
    return w / w.sum(1, keepdims=True)


def shear_apply(table, x, smooth=9, smooth_m=None):
    """Shear-space quantile map (IL-58/IL-91). table: edges, grid (bands, G), gain (bands, G). x (S, m, D) physical, u and v in the first 2 NH columns."""
    mid = HEIGHTS[1:]
    dz = np.diff(HEIGHTS) / 1000.0
    out = x.copy()
    uv = x[..., :2 * NH].reshape(*x.shape[:-1], 2, NH).astype(np.float64)
    d = np.diff(uv, axis=-1)
    s = np.hypot(d[..., 0, :], d[..., 1, :]) / dz
    edges = np.asarray(table["edges"]) if "edges" in table else np.array([0, 1000, 5000, 12000, 18001])
    layer_band, nb = np.digitize(mid, edges[1:-1]), len(edges) - 1
    g = np.ones_like(s)
    for b in range(nb):
        sel = layer_band == b
        g[..., sel] = np.interp(s[..., sel], table["grid"][b], table["gain"][b])
    delta = np.cumsum(d * (g[..., None, :] - 1.0), axis=-1)
    delta = np.concatenate([np.zeros_like(delta[..., :1]), delta], axis=-1)
    rough = delta - (delta @ gauss_smoother(HEIGHTS, smooth_m).T if smooth_m else _uniform_filter_nearest(delta, smooth))   # smooth_m (opt-in): Gaussian of that width in metres
    rough = rough - rough[..., :1]                                                    # Gemini bug 5: pin the height-0 wind (same line as in tempest/calibrate/shear_map.py)
    out[..., :2 * NH] = (uv + rough).reshape(*x.shape[:-1], 2 * NH).astype(x.dtype)
    return out
