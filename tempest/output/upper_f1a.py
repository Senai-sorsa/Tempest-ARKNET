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


def _clim_cols(C, lat, month):
    lc = 0.5 * (LAT_E[1:] + LAT_E[:-1])
    j = np.clip(np.searchsorted(lc, lat) - 1, 0, len(lc) - 2)
    w = np.clip((lat - lc[j]) / (lc[j + 1] - lc[j]), 0, 1)[:, None, None]
    return (1 - w) * C[month, j] + w * C[month, j + 1]


def features(B, d):
    c = _clim_cols(B["clim"], d["lat"], d["month"])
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
    c = _clim_cols(B["clim"], d["lat"], d["month"])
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


def corr_eps(n, seed, L=6_000.0):
    """(n, 21) standard normal draws, Gaussian-correlated over the output levels (length L)."""
    z = Z[OUT_K]
    R = np.exp(-0.5 * ((z[:, None] - z[None]) / L) ** 2) + 1e-9 * np.eye(z.size)
    return np.random.default_rng([seed, 34]).standard_normal((n, z.size)) @ np.linalg.cholesky(R).T


def draws_T(B, X, lat, lon, month, doy, hour, seed):
    """X (n, 5, 30) per-draw input columns (only the 18-34 km levels are used) -> (z geometric (21,), T draws (n, 21))."""
    n = len(X)
    d = {"X": X, "lat": np.full(n, lat, np.float32), "lon": np.full(n, ((lon + 180.0) % 360.0) - 180.0, np.float32),
         "month": np.full(n, month, np.int64), "doy": np.full(n, doy, np.float32), "hour": np.full(n, hour, np.float64)}
    _, mu, sd = predict(B, d)
    return geometric(Z[OUT_K]), mu[:, 0] + sd[:, 0] * corr_eps(n, seed)


def draws_TUV(B, X, lat, lon, month, doy, hour, seed):
    """0qx: as draws_T (T identical, same eps) plus U / V draws (m/s) with their own correlated eps streams.
    -> (z geometric (21,), T, U, V each (n, 21))."""
    n = len(X)
    d = {"X": X, "lat": np.full(n, lat, np.float32), "lon": np.full(n, ((lon + 180.0) % 360.0) - 180.0, np.float32),
         "month": np.full(n, month, np.int64), "doy": np.full(n, doy, np.float32), "hour": np.full(n, hour, np.float64)}
    _, mu, sd = predict(B, d)
    z = Z[OUT_K]
    R = np.exp(-0.5 * ((z[:, None] - z[None]) / 6_000.0) ** 2) + 1e-9 * np.eye(z.size)
    Lc = np.linalg.cholesky(R).T
    uv = [mu[:, i] + sd[:, i] * (np.random.default_rng([seed, 34 + i]).standard_normal((n, z.size)) @ Lc) for i in (1, 2)]
    return geometric(z), mu[:, 0] + sd[:, 0] * corr_eps(n, seed), uv[0], uv[1]
