"""G4 global climatology anchor (GLOBAL_PLAN G4, D): mean and spread of every profile column as an annual x diurnal
harmonic series (tempest.geo.clim basis, 35 terms), compressed to 12 EOFs over the columns and stored on a 1 deg grid.

    python -m tempest.geo.clim_global fit --out models/global/clim_1deg.npz [--first-year 1991 --last-year 2018]
    from tempest.geo import clim_global as cg
    tab = cg.load("models/global/clim_1deg.npz")
    mu, sd = cg.predict(tab, lat, lon, times)        # (n, K) in the columns of tab["names"] (u, v, T, RH at 44 heights, t2m, sp, rh2m)

Fit: pass 1 over the store accumulates per point the normal equations of y on the basis (training years only) -> mean
coefficients; pass 2 fits log(residual^2) on the same basis (the tempest.geo.clim spread model; E[y^2] - mu^2 cancels
catastrophically for sp). Each coefficient set (P, 35, K): the time-mean term kept whole (standardised per column), the
34 harmonic terms -> EOFs over the K columns (12 kept) -> per point loadings (34 x 12); both -> inverse-distance
weights (4 nearest store points) onto the 1 deg grid, stored float16.
"""
import argparse
import os

import numpy as np

from tempest.geo.clim import basis

N_EOF = 12


def columns():
    from tempest.profiles.to_heights import HEIGHTS, PROFILE
    return [f"{v}_{int(h)}" for v in PROFILE for h in HEIGHTS] + ["t2m", "sp", "rh2m"]


def _rows(m, pts, oro):
    """Decoded store month -> y (days, P, K) physical columns."""
    from tempest.geo import global_store as gs
    from tempest.profiles.to_heights import PROFILE, fill_top
    pr, rh2m = gs.profiles(m, pts, oro_m=oro)
    top = [fill_top(pr[v]) for v in PROFILE]                                      # heights above the 50 hPa top, as build_global
    return np.concatenate(top + [m["t2m"][..., None], m["sp"][..., None], rh2m[..., None]], -1)


def accumulate(first=1991, last=2023, store=None, every=1, c_mu=None, eps=None):
    """One pass over the store months (every = keep 1 day in n). Without c_mu: per point XtX (P, B, B) and Xty (P, B, K)
    of the columns y, plus pooled column variances. With c_mu (P, B, K): Xtz of z = log(residual^2 + eps) + 1.2704
    (the tempest.geo.clim spread model; exp(0.5 * fit) is the standard deviation)."""
    from tempest.geo import global_store as gs
    from tempest.geo.clim import LOGCHI2
    from tempest.geo.statics import statics
    if last > 2023:
        raise ValueError("the global climatology uses training years only (<= 2023)")
    store = store or gs.STORE
    pts = gs.points(store)
    oro = statics(pts["lat"], pts["lon"])["oro_m"]
    P, K, B = len(pts["lat"]), len(columns()), basis(np.array(["2000-01-01"], "datetime64[h]"), 0.0).shape[1]
    xtx, xty = np.zeros((P, B, B)), np.zeros((P, B, K))
    s1, s2, n = np.zeros(K), np.zeros(K), 0
    for name in gs.months(first, last, store):
        m = gs.month(name, store)
        y = _rows(m, pts, oro)[::every]                                                 # (d, P, K)
        t = m["valid_time"][::every]
        X = basis(np.repeat(t, P), np.tile(pts["lon"], len(t))).reshape(len(t), P, B)
        ok = np.isfinite(y).all(-1, keepdims=True)                                     # rows with a gap drop out whole
        X0, y0 = np.where(ok, X, 0.0), np.where(ok, y, 0.0)
        if c_mu is not None:
            r = y0 - np.einsum("dpb,pbk->dpk", X0, c_mu)
            y0 = np.where(ok, np.log(r * r + eps) + LOGCHI2, 0.0)
        else:
            xtx += np.einsum("dpa,dpb->pab", X0, X0)
            s1, s2, n = s1 + y0.sum((0, 1)), s2 + (y0 * y0).sum((0, 1)), n + int(ok.sum())
        xty += np.einsum("dpa,dpk->pak", X0, y0)
        print(f"{name}{' (spread pass)' if c_mu is not None else ''}: {ok.mean():.1%} complete rows", flush=True)
    var = s2 / max(n, 1) - (s1 / max(n, 1)) ** 2
    return pts, xtx, xty, var


def solve(xtx, xty, ridge=1e-6):
    """Per point least squares (P, B, B), (P, B, K) -> coefficients (P, B, K)."""
    reg = (ridge * np.trace(xtx, axis1=1, axis2=2)[:, None, None] + 1e-9) * np.eye(xtx.shape[1])  # +1e-9: points with no rows
    return np.linalg.solve(xtx + reg, xty)


def on_coords(c, tab, k):
    """compress() on a served table's own coordinates (its EOFs, column means and scales; mr.14). The generator's climatology
    inputs are scores on those EOFs, so a refit for a trained network must keep them: new EOFs would change every input's
    meaning. -> the compress() keys, explained = share of the harmonic variance the kept EOFs hold."""
    q = {n: np.asarray(tab[f"{k}_{n}"], float) for n in ("eof", "mean", "scale", "m0_mean", "m0_scale", "m0_eof")}
    z = (c[:, 1:] - q["mean"]) / q["scale"]
    load = z @ q["eof"].T
    return q | dict(load=load, m0=(c[:, 0] - q["m0_mean"]) / q["m0_scale"],
                    explained=float(1 - ((z - load @ q["eof"]) ** 2).sum() / (z ** 2).sum()))


def compress(c, n_eof=N_EOF):
    """(P, B, K) coefficients -> the time-mean term (basis 0) kept exactly, standardised per column: m0 (P, K), and
    EOFs over K of the standardised harmonic terms: loadings (P, B-1, n_eof). Compressing the mean with the harmonics
    lost most of it (in-sample t2m rmse 11-15 K, sp 5 kPa vs 3 K, 0.6 kPa kept apart; 2023 full-year check).
    m0_eof: the leading EOFs of m0, only to summarise the mean profile as inputs (version 2)."""
    P, B, K = c.shape
    m0_mean, m0_scale = c[:, 0].mean(0), c[:, 0].std(0) + 1e-9
    m0 = (c[:, 0] - m0_mean) / m0_scale
    flat = c[:, 1:].reshape(P * (B - 1), K)
    mean, scale = flat.mean(0), flat.std(0) + 1e-9
    u, s, vt = np.linalg.svd((flat - mean) / scale, full_matrices=False)
    return dict(load=(u[:, :n_eof] * s[:n_eof]).reshape(P, B - 1, n_eof), eof=vt[:n_eof], mean=mean, scale=scale,
                explained=float((s[:n_eof] ** 2).sum() / (s ** 2).sum()), m0=m0, m0_mean=m0_mean, m0_scale=m0_scale,
                m0_eof=np.linalg.svd(m0, full_matrices=False)[2][:n_eof])


def to_grid(lat, lon, values, res=1.0, k=4):
    """Point values (P, ...) -> 1 deg grid (nlat, nlon, ...) by inverse-distance weights over the k nearest points."""
    from scipy.spatial import cKDTree
    from tempest.scoring.spatial import xyz
    glat = np.arange(-90, 90 + res / 2, res)
    glon = np.arange(-180, 180, res)
    la, lo = np.meshgrid(glat, glon, indexing="ij")
    d, i = cKDTree(xyz(lat, lon)).query(xyz(la.ravel(), lo.ravel()), k)
    w = 1.0 / np.maximum(d, 1e-6) ** 2
    w /= w.sum(1, keepdims=True)
    g = np.einsum("nk,nk...->n...", w, np.asarray(values)[i])
    return glat, glon, g.reshape(len(glat), len(glon), *np.asarray(values).shape[1:])


def fit(first=1991, last=2023, store=None, every=1, res=1.0, coords=None):
    """coords (opt-in): a served table whose EOF coordinates the result keeps (on_coords); None = its own EOFs."""
    pts, xtx, xty, var = accumulate(first, last, store, every)
    c_mu = solve(xtx, xty)
    eps = 1e-4 * np.maximum(var, 1e-12)                       # keeps log(r^2) finite where a column sits at its bound
    _, _, xtz, _ = accumulate(first, last, store, every, c_mu=c_mu, eps=eps)
    c_lv = solve(xtx, xtz)
    tab = dict(names=np.array(columns()), first=first, last=last, n_eof=N_EOF)
    for k, c in (("mu", c_mu), ("logvar", c_lv)):
        e = compress(c) if coords is None else on_coords(c, coords, k)
        glat, glon, g = to_grid(pts["lat"], pts["lon"], e["load"], res)
        g0 = to_grid(pts["lat"], pts["lon"], e["m0"], res)[2]
        tab |= {f"{k}_grid": g.astype(np.float16), f"{k}_m0_grid": g0.astype(np.float16)}     # m0 standardised: fits float16
        tab |= {f"{k}_{q}": e[q].astype(np.float32) for q in ("eof", "mean", "scale", "m0_mean", "m0_scale", "m0_eof")}
        tab[f"{k}_explained"] = e["explained"]
    tab |= dict(lat=glat, lon=glon)
    return tab


def load(path):
    from tempest.geo.clim_pack import unpack
    return unpack(dict(np.load(path)))                                              # packed tables (mr.14) come back with the same keys


def _bilinear(tab, g, lat, lon):
    glat, glon = tab["lat"], tab["lon"]
    res = float(glat[1] - glat[0])
    fi = (np.clip(np.asarray(lat, float), -90, 90) - glat[0]) / res
    fj = ((np.asarray(lon, float) + 180) % 360 - 180 - glon[0]) / res
    i0 = np.clip(np.floor(fi).astype(int), 0, len(glat) - 2)
    j0 = np.floor(fj).astype(int) % len(glon)
    j1 = (j0 + 1) % len(glon)                                                       # wraps at the date line
    c = lambda i, j: g[i, j].astype(np.float32)                                     # noqa: E731  cast the 4 corners only (V3-20 speedup: the whole-grid cast was ~60 % of a sample call); same values
    tail = (1,) * (g.ndim - 2)                                                       # (B, E) loadings or (K,) mean profile
    a, b = (fi - i0).reshape(-1, *tail), (fj - np.floor(fj)).reshape(-1, *tail)
    return (1 - a) * ((1 - b) * c(i0, j0) + b * c(i0, j1)) + a * ((1 - b) * c(i0 + 1, j0) + b * c(i0 + 1, j1))


def predict(tab, lat, lon, times):
    """-> mu, sd (n, K) at the points and UTC times (local solar time from lon, as tempest.geo.clim)."""
    if "mu_m0_grid" not in tab:
        raise ValueError("climatology table from before the exact-mean fix (2026-11-27): refit with clim_global fit")
    X = basis(np.asarray(times), np.asarray(lon, float))                               # (n, B)
    out = {}
    for k in ("mu", "logvar"):
        z0, h = _parts(tab, k, lat, lon, X)
        harm = np.einsum("ne,ek->nk", h, tab[f"{k}_eof"]) * tab[f"{k}_scale"] + X[:, 1:].sum(1, keepdims=True) * tab[f"{k}_mean"]
        out[k] = X[:, :1] * (z0 * tab[f"{k}_m0_scale"] + tab[f"{k}_m0_mean"]) + harm
    return out["mu"], np.exp(0.5 * out["logvar"])


def _parts(tab, k, lat, lon, X):
    """-> standardised time-mean profile z0 (n, K) and harmonic EOF scores (n, E) at the places and times."""
    z0 = _bilinear(tab, tab[f"{k}_m0_grid"], lat, lon)
    return z0, np.einsum("nb,nbe->ne", X[:, 1:], _bilinear(tab, tab[f"{k}_grid"], lat, lon))


def input_names(n_eof=N_EOF):
    """Version 2 generator input columns (build_global --clim): per climatology part (mean mu, log-variance lv) the EOF
    scores of the time-mean profile (m) and of the seasonal / diurnal part at the row's time (h)."""
    return [f"clim_{k}{p}{e}" for k in ("mu", "lv") for p in ("m", "h") for e in range(n_eof)]


def inputs(tab, lat, lon, times):
    """Version 2 inputs -> (n, 4 n_eof). The h scores are exactly what predict() expands into the seasonal / diurnal
    part of the 179 columns; the m scores project the time-mean profile on its leading EOFs (predict() uses it whole)."""
    if int(tab["n_eof"]) != N_EOF:
        raise ValueError(f"table has {int(tab['n_eof'])} EOFs, the input columns expect {N_EOF}")
    if "mu_m0_grid" not in tab:
        raise ValueError("climatology table from before the exact-mean fix (2026-11-27): refit with clim_global fit")
    X = basis(np.asarray(times), np.asarray(lon, float))
    out = []
    for k in ("mu", "logvar"):
        z0, h = _parts(tab, k, lat, lon, X)
        out += [z0 @ tab[f"{k}_m0_eof"].T, h]
    return np.concatenate(out, 1).astype(np.float32)


WIND_HEIGHTS = (1000, 3000, 6000, 9000, 12000, 14000, 16000, 18000)


def wind_input_names(heights=WIND_HEIGHTS):
    """T54 opt-in generator inputs: the place's climatological u / v mean (m/s) and log SD at the row's time, at a few heights."""
    return [f"cw_{v}_{s}_{h}" for v in ("u", "v") for s in ("mu", "lsd") for h in heights]


def wind_inputs(tab, lat, lon, times, names, chunk=50000):
    """T54 columns `names` (from wind_input_names) -> (n, len(names)) float32, through predict() in row chunks."""
    cols = [str(c) for c in tab["names"]]
    idx, take_log = [], []
    for n in names:
        _, v, s, h = n.split("_")
        idx.append(cols.index(f"{v}_{h}"))
        take_log.append(s == "lsd")
    idx, take_log = np.array(idx), np.array(take_log)
    lat, lon, times = np.asarray(lat, float), np.asarray(lon, float), np.asarray(times)
    out = np.empty((len(lat), len(names)), np.float32)
    for i in range(0, len(lat), chunk):
        s = slice(i, i + chunk)
        mu, sd = predict(tab, lat[s], lon[s], times[s])
        out[s] = np.where(take_log, np.log(np.maximum(sd[:, idx], 1e-3)), mu[:, idx])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("fit")
    f.add_argument("--out", required=True)
    f.add_argument("--first-year", type=int, default=1991)
    f.add_argument("--last-year", type=int, default=2018, help="HYG-10: 2018 for a screen (default), 2021 for a DEV read; 2023 is only the shipped table's fit and must be asked for")
    f.add_argument("--every", type=int, default=1, help="keep one day in n (RAM / time)")
    f.add_argument("--res", type=float, default=1.0, help="grid step in degrees (G5 bundle: 2 deg ~40 MB, 1 deg ~160 MB)")
    a = ap.parse_args()
    t = fit(a.first_year, a.last_year, every=a.every, res=a.res)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "wb") as fh:
        np.savez(fh, **t)
    print(f"wrote {a.out}: {os.path.getsize(a.out) / 1e6:.0f} MB, EOF share explained mu {t['mu_explained']:.4f} "
          f"logvar {t['logvar_explained']:.4f}", flush=True)


if __name__ == "__main__":
    main()
