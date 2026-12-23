"""V3 F1a upper temperature network at run time (numpy only; opt-in api extension "balloon_msis_f1a").

The net (scripts/global/f1a_train.py, recipe 0qm: d + --time-feat lst, k from f1a_calib.py) maps a column's 18-34 km
T / U / V / O3 (9 levels, 2 km, MERRA-2 geopotential heights) and ln p at 34 km to a Gaussian residual from relax at
36-76 km. The api has no MERRA-2 analysis: T / U / V come from each draw's own balloon-extension column and O3 from the
fit <= 2021 D6 MERRA-2 climatology (judged in 0qq: the net still beats relax and the shipped chain on MLS DEV 2022-23 with
these inputs). The bundle (scripts/global/f1a_export_api.py) holds the weights, normalisers, relax climatology and the O3
table; features() here must match f1a_train.features (checked by the export's parity test).
"""
import functools
from pathlib import Path

import numpy as np

BUNDLE = "models/global/f1a_api_v1"
R_GEOPOT = 6_356_766.0                 # m, the geopotential-height convention of MERRA-2 H
Z = np.arange(18000.0, 76001.0, 2000.0)
IN_K = Z <= 34_000.0
OUT_K = Z > 34_000.0
K34 = int(np.flatnonzero(Z == 34_000.0)[0])
LAT_E = np.arange(-90.0, 90.1, 5.0)
FLAG = "above-34km-f1a-upper-network-T-0qm-balloon-inputs-o3-climatology-not-model-output"


def geometric(h):
    """geopotential height (m) -> geometric height (m)."""
    h = np.asarray(h, float)
    return R_GEOPOT * h / (R_GEOPOT - h)


@functools.lru_cache(maxsize=1)
def load(bundle: str = BUNDLE) -> dict:
    with np.load(Path(bundle) / "f1a_api.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _clim_cols(C, lat, month, mw=None):
    """relax climatology columns at each row's latitude; mw (s1.188 (c) opt-in, (n, 12)): month shares, a line between
    mid-month values (tempest.output.month_slide.weights keep=True) instead of the calendar month's own table."""
    lc = 0.5 * (LAT_E[1:] + LAT_E[:-1])
    j = np.clip(np.searchsorted(lc, lat) - 1, 0, len(lc) - 2)
    w = np.clip((lat - lc[j]) / (lc[j + 1] - lc[j]), 0, 1)[:, None, None]
    if mw is None:
        return (1 - w) * C[month, j] + w * C[month, j + 1]
    mw = np.asarray(mw, float)
    out = 0.0
    for k in range(C.shape[0]):
        out = out + mw[:, k, None, None] * ((1 - w) * C[k, j] + w * C[k, j + 1])
    return out


def features(B, d):
    c = _clim_cols(B["clim"], d["lat"], d["month"], d.get("clim_w"))
    X = d["X"]
    t_an = X[:, :3, IN_K] - c[:, :, IN_K]
    raw = X[:, :3, IN_K].reshape(len(X), -1)
    o3 = X[:, 3, IN_K]
    lnp = X[:, 4, K34][:, None]
    rad = np.deg2rad
    hr = d["hour"] if str(B["time_feat"]) == "utc" else (d["hour"] + d["lon"] / 15.0) % 24.0
    geo = np.stack([d["lat"] / 90.0, np.sin(rad(d["lon"])), np.cos(rad(d["lon"])),
                    np.sin(2 * np.pi * d["doy"] / 365.25), np.cos(2 * np.pi * d["doy"] / 365.25),
                    np.sin(2 * np.pi * hr / 24.0), np.cos(2 * np.pi * hr / 24.0)], 1)
    return np.concatenate([t_an.reshape(len(X), -1), raw, o3, lnp, geo], 1).astype(np.float32)


def predict(B, d):
    """columns dict (X (n, 5, 30), lat, lon, month 0-11, doy 0-based, hour UTC) -> (relax, mu, sd) each (n, 3, 21);
    sd already times the bundle's calibration k."""
    F = ((features(B, d) - B["fm"]) / B["fs"]).astype(np.float32)
    h = F
    nl = int(B["n_lin"])
    for i in range(nl):
        h = h @ B[f"w{i}"].T + B[f"b{i}"]
        if i < nl - 1:
            h = h / (1.0 + np.exp(-h))                                     # SiLU
    rs = B["rs"]
    q = rs.size
    c = _clim_cols(B["clim"], d["lat"], d["month"], d.get("clim_w"))
    off = d["X"][:, :3, K34] - c[:, :, K34]
    dec = np.exp(-(Z[OUT_K] - 34_000.0)[None, :] / B["efold"][:, None])
    rx = c[:, :, OUT_K] + off[:, :, None] * dec[None]
    shp = rx.shape
    sp = np.logaddexp(0.0, h[:, q:])                                        # softplus, overflow-safe
    sd = ((sp + 1e-3) * rs).reshape(shp) * B["k"][None]                     # k (3, 21) per var and level
    return rx, rx + (h[:, :q] * rs).reshape(shp), sd


def o3_column(B, lat, lon, month, hour):
    """-> (9,) O3 (ppmm) 18-34 km from the bundle's D6 climatology at the nearest grid point and analysis hour."""
    la, lo = B["o3_lat"], B["o3_lon"]
    i = int(np.argmin(np.abs(la - lat)))
    j = int(np.argmin(np.abs(((lo - lon + 180) % 360) - 180)))
    hi = 1 if 6 <= hour % 24 < 18 else 0
    return B["o3"][int(month), hi, :, i * lo.size + j].astype(np.float64)


def o3_column_slid(B, lat, lon, w, hour):
    """s1.193 (opt-in, api.MONTH_SLIDE_O3): o3_column read as a line in month (w = month_slide.weights(doy, keep=True)[0],
    (12,) shares) and in hour (cosine between the 00 and 12 UTC tables, all 00 at 0 h, all 12 at 12 h); same grid point."""
    la, lo = B["o3_lat"], B["o3_lon"]
    i = int(np.argmin(np.abs(la - lat)))
    j = int(np.argmin(np.abs(((lo - lon + 180) % 360) - 180)))
    g = np.tensordot(np.asarray(w, np.float64), B["o3"][:, :, :, i * lo.size + j].astype(np.float64), 1)
    c = 0.5 + 0.5 * np.cos(2 * np.pi * hour / 24)
    return c * g[0] + (1 - c) * g[1]


def corr_eps(n, seed, L=6_000.0, e=None):
    """(n, 21) standard normal draws, Gaussian-correlated over the output levels (length L); e (s1.184 opt-in): the
    (n, 21) iid vectors to use in place of the [seed, 34] draw."""
    z = Z[OUT_K]
    R = np.exp(-0.5 * ((z[:, None] - z[None]) / L) ** 2) + 1e-9 * np.eye(z.size)
    e = np.random.default_rng([seed, 34]).standard_normal((n, z.size)) if e is None else np.asarray(e, np.float64)
    return e @ np.linalg.cholesky(R).T


def _t_moments(mu, sd, tcurve):
    """s1.177 opt-in: tcurve (curve (21,), sd factor (21,)) -> T mean + curve, T sd x factor; None -> unchanged."""
    if tcurve is None:
        return mu[:, 0], sd[:, 0]
    c, k = tcurve
    return mu[:, 0] + np.asarray(c, float)[None], sd[:, 0] * np.asarray(k, float)[None]


T_STEEP_K_PER_M = 9.8e-3   # s1.179: no output layer colder upward than the dry adiabat (warm the upper level)


def t_shape_cell(lat, month, lat_edges):
    """s1.179: cell of the learned T noise shape = digitize(|lat|, edges) * 2 + winter; winter = month (0-11) in
    {10, 11, 0, 1, 2, 3} north, month shifted by 6 south (the a5_learned_shape.cell rule the matrices were fitted with)."""
    win = int(((int(month) + 6 * (lat < 0)) % 12) in (10, 11, 0, 1, 2, 3))
    return int(np.digitize(abs(lat), lat_edges)) * 2 + win


T_SHAPE_MID = (12.5, 37.5, 65.0)    # s1.187: belt centres (deg) for the smooth cell weights


def t_shape_weights(lat, doy):
    """s1.187 opt-in: (6,) weights of the six s1.179 cells (index belt * 2 + winter, as t_shape_cell): straight line in
    |lat| between the belt centres 12.5 / 37.5 / 65 deg, cosine in season (own winter peak 31 Jan north), both seasons
    mixed within 15 deg of the equator (port of upper_levels_2026-12-22/scripts_density/p5_smooth_cells.weights)."""
    a = abs(float(lat))
    wb = np.array([np.interp(a, T_SHAPE_MID, np.eye(3)[k]) for k in range(3)])
    c = np.cos(2 * np.pi * (float(doy) - 31) / 365.25) * float(np.clip(float(lat) / 15, -1, 1))   # +1 own winter
    return (wb[:, None] * np.array([.5 - .5 * c, .5 + .5 * c])[None]).reshape(6)


def _eps(eps, i, seed, shape):
    """s1.184: the [seed, i] standard normal draw, or eps[i] when the corridor gives one (eps None = the seed's draw)."""
    if eps is not None and i in eps:
        return np.asarray(eps[i], np.float64)
    return np.random.default_rng([seed, i]).standard_normal(shape)


def _t_draw(mt, st, n, seed, lat, month, tshape, eps=None):
    """T draws on the output levels: default mean + sd x corr_eps (6 km); s1.179 opt-in tshape = (chol (cells, 21, 21),
    lat_edges): mean + sd x (eps @ chol[cell].T) with the same eps stream, then no layer steeper than 9.8 K/km."""
    if tshape is None:
        return mt + st * corr_eps(n, seed, e=None if eps is None else eps.get(34))
    chol, edges = tshape[0], tshape[1]
    e34 = _eps(eps, 34, seed, (n, Z[OUT_K].size))
    if len(tshape) > 2 and tshape[2] is not None:       # s1.187 opt-in: (6,) smooth cell weights, sum w_k (eps @ chol_k.T)
        Lm = np.einsum("k,kij->ij", np.asarray(tshape[2], float), np.asarray(chol, float))
    else:
        Lm = np.asarray(chol, float)[t_shape_cell(lat, month, edges)]
    T = mt + st * (e34 @ Lm.T)
    dz = np.diff(Z[OUT_K])
    for j in range(1, T.shape[1]):
        T[:, j] = np.maximum(T[:, j], T[:, j - 1] - T_STEEP_K_PER_M * dz[j - 1])
    return T


def draws_T(B, X, lat, lon, month, doy, hour, seed, tcurve=None, tshape=None, clim_w=None, eps=None):
    """X (n, 5, 30) per-draw input columns (only the 18-34 km levels are used) -> (z geometric (21,), T draws (n, 21)).
    tcurve (s1.177 opt-in): (curve, sd factor) on the output levels, see _t_moments; tshape (s1.179 opt-in): see _t_draw;
    clim_w (s1.188 (c) opt-in): (12,) month shares for the relax climatology, see _clim_cols (None = the calendar month)."""
    n = len(X)
    d = {"X": X, "lat": np.full(n, lat, np.float32), "lon": np.full(n, ((lon + 180.0) % 360.0) - 180.0, np.float32),
         "month": np.full(n, month, np.int64), "doy": np.full(n, doy, np.float32), "hour": np.full(n, hour, np.float64)}
    if clim_w is not None:
        d["clim_w"] = np.broadcast_to(np.asarray(clim_w, float), (n, 12))
    _, mu, sd = predict(B, d)
    mt, st = _t_moments(mu, sd, tcurve)
    return geometric(Z[OUT_K]), _t_draw(mt, st, n, seed, lat, month, tshape, eps)


def draws_TUV(B, X, lat, lon, month, doy, hour, seed, tcurve=None, tshape=None, with_mean=False, clim_w=None, eps=None):
    """0qx: as draws_T (T identical, same eps) plus U / V draws (m/s) with their own correlated eps streams.
    eps (s1.184 opt-in): {34: T, 35: U, 36: V} iid (n, 21) vectors used in place of the [seed, 34 + i] draws.
    -> (z geometric (21,), T, U, V each (n, 21)); with_mean (s1.182): also the U, V means (n, 21) without the eps term."""
    n = len(X)
    d = {"X": X, "lat": np.full(n, lat, np.float32), "lon": np.full(n, ((lon + 180.0) % 360.0) - 180.0, np.float32),
         "month": np.full(n, month, np.int64), "doy": np.full(n, doy, np.float32), "hour": np.full(n, hour, np.float64)}
    if clim_w is not None:
        d["clim_w"] = np.broadcast_to(np.asarray(clim_w, float), (n, 12))
    _, mu, sd = predict(B, d)
    z = Z[OUT_K]
    R = np.exp(-0.5 * ((z[:, None] - z[None]) / 6_000.0) ** 2) + 1e-9 * np.eye(z.size)
    Lc = np.linalg.cholesky(R).T
    uv = [mu[:, i] + sd[:, i] * (_eps(eps, 34 + i, seed, (n, z.size)) @ Lc) for i in (1, 2)]
    mt, st = _t_moments(mu, sd, tcurve)
    out = (geometric(z), _t_draw(mt, st, n, seed, lat, month, tshape, eps), uv[0], uv[1])
    return out + (np.array(mu[:, 1], np.float64), np.array(mu[:, 2], np.float64)) if with_mean else out
