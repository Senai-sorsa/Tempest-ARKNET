"""FR-13 R9-S1 (2026-12-11): horizontal correlation length of wind departures, per pressure level, for along-path (4D) draws.
Read-only. Pass rule in docs/plans/FINISHING_PLAN.md (FR-13, R9).

Truth: ERA5 0.25 deg regional boxes on disk (data/raw/era5_g2_<site>, 9 x 9 points, ~220 km), 24 h increments of u and v
every 6 h; Pearson correlation over time for every point pair at one level, binned by great-circle distance, pooled over
sites and over u, v. Points under the terrain at a level (z_sfc above the level's standard height) are dropped.
Laws: matern32 (1 + s) exp(-s), s = sqrt(3) d / L; exp exp(-d / L); gauss exp(-(d / L)^2). One L per level (sites pooled).
Fit 2010-17, choose the law on VAL 2018-21, refit 2010-21, score once on DEV 2022-23. Never reads past 2023.

  python -E -P -W ignore data/kit/rebuild/fr13_r9_hcorr.py check
  python -E -P -W ignore data/kit/rebuild/fr13_r9_hcorr.py run
"""
import argparse

import numpy as np

SITES = ("canaveral", "fairbanks", "hilo", "lamont", "saltlake", "vandenberg")
STD_Z = {1000: 110, 925: 760, 850: 1460, 700: 3010, 600: 4200, 500: 5570, 400: 7180, 300: 9160, 250: 10360,
         200: 11790, 150: 13610, 100: 16180, 50: 20580}
BINS = np.array([25.0, 50.0, 100.0, 150.0, 200.0])      # km bin edges
LGRID = np.geomspace(10, 3000, 400)


def law(name, L, d):
    d = np.asarray(d, float)
    if name == "matern32":
        s = np.sqrt(3) * d / L
        return (1 + s) * np.exp(-s)
    if name == "exp":
        return np.exp(-d / L)
    return np.exp(-(d / L) ** 2)


LAWS = ("matern32", "exp", "gauss")


def dist_km(lat, lon):
    la, lo = np.meshgrid(np.radians(lat), np.radians(lon), indexing="ij")
    la, lo = la.ravel(), lo.ravel()
    dla = la[:, None] - la[None]
    dlo = lo[:, None] - lo[None]
    h = np.sin(dla / 2) ** 2 + np.cos(la[:, None]) * np.cos(la[None]) * np.sin(dlo / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def pair_corr(x):
    """x (time, points) -> (points, points) Pearson correlation over time (NaN-free input)."""
    x = x - x.mean(0)
    s = x.std(0)
    c = (x.T @ x) / len(x)
    return c / np.outer(s, s)


class Acc:
    """sum of pair correlations and counts per (level, bin)."""
    def __init__(self, nlev):
        self.s = np.zeros((nlev, len(BINS) - 1))
        self.n = np.zeros((nlev, len(BINS) - 1))

    def add(self, li, D, C, ok):
        iu = np.triu_indices(len(D), 1)
        d, c = D[iu], C[iu]
        k = ok[iu[0]] & ok[iu[1]] & np.isfinite(c)
        b = np.digitize(d[k], BINS) - 1
        g = (b >= 0) & (b < len(BINS) - 1)
        np.add.at(self.s[li], b[g], c[k][g])
        np.add.at(self.n[li], b[g], 1)

    def corr(self):
        return self.s / np.maximum(self.n, 1), self.n


def truth(y0, y1, levels, sites=SITES):
    assert y1 <= 2023, "never past DEV 2023"
    import xarray as xr
    acc = Acc(len(levels))
    for site in sites:
        root = f"data/raw/era5_g2_{site}"
        U = xr.open_zarr(f"{root}/u.zarr")
        V = xr.open_zarr(f"{root}/v.zarr")
        D = dist_km(U.latitude.values, U.longitude.values)
        zs = np.asarray(U.z_sfc.values, float).ravel() / 9.80665
        sl = slice(f"{y0}-01-01", f"{y1}-12-31T23")
        for li, p in enumerate(levels):
            ok = zs < STD_Z[p]
            if ok.sum() < 10:
                continue
            for X, nm in ((U, "u"), (V, "v")):
                a = X[nm].sel(pressure_level=float(p), valid_time=sl).values      # (t, 9, 9) hourly
                t = X.valid_time.sel(valid_time=sl).values
                a = a.reshape(len(t), -1)
                hr = (t - t.astype("datetime64[D]")) / np.timedelta64(1, "h")
                i6 = np.where(hr % 6 == 0)[0]
                i6 = i6[i6 >= 24]
                inc = a[i6] - a[i6 - 24]                                          # 24 h increments every 6 h
                inc = inc[np.isfinite(inc).all(1)]
                acc.add(li, D, pair_corr(inc), ok)
        print(f"  {site} {y0}-{y1} done", flush=True)
    return acc.corr()


def mids():
    return 0.5 * (BINS[1:] + BINS[:-1])


def fit(name, ac):
    """ac (bins,) -> L by max abs error then rms (bin mid-points)."""
    M = np.stack([law(name, L, mids()) for L in LGRID])
    e = np.abs(M - ac[None])
    i = np.lexsort(((e ** 2).mean(1), e.max(1)))[0]
    return float(LGRID[i])


def run(a):
    levels = [int(x) for x in a.levels]
    (f0, f1), (v0, v1), (r0, r1) = a.fit, a.val, a.refit
    assert max(f1, v1, r1) <= 2021, "fit / VAL / refit must stay <= 2021"
    print(f"24 h increments of u, v every 6 h; bins {BINS.tolist()} km; levels {levels} hPa", flush=True)
    ac_f, _ = truth(f0, f1, levels)
    ac_v, _ = truth(v0, v1, levels)
    best = None
    for nm in LAWS:
        Ls = [fit(nm, ac_f[i]) for i in range(len(levels))]
        err = np.array([np.abs(law(nm, Ls[i], mids()) - ac_v[i]) for i in range(len(levels))])
        print(f"  {nm:8s} L/level {[round(L) for L in Ls]}  VAL max err {err.max():.3f}", flush=True)
        if best is None or err.max() < best[1]:
            best = (nm, err.max())
    nm = best[0]
    ac_r, _ = truth(r0, r1, levels)
    Ls = [fit(nm, ac_r[i]) for i in range(len(levels))]
    print(f"chosen on VAL: {nm}; refit {r0}-{r1 % 100:02d} L (km) per level: " + ", ".join(f"{p}: {L:.0f}" for p, L in zip(levels, Ls)), flush=True)
    ac_d, n_d = truth(2022, 2023, levels)
    err = np.array([np.abs(law(nm, Ls[i], mids()) - ac_d[i]) for i in range(len(levels))])
    for i, p in enumerate(levels):
        print(f"DEV {p:4d} hPa truth " + " ".join(f"{x:.2f}" for x in ac_d[i]) + "  model "
              + " ".join(f"{x:.2f}" for x in law(nm, Ls[i], mids())) + f"  max err {err[i].max():.3f} (pairs/bin {n_d[i].min():.0f})")
    print(f"verdict: {'PASS' if err.max() <= 0.1 else 'FAIL'} (max err {err.max():.3f})", flush=True)


def _check():
    D = dist_km(np.array([0.0, 0.0]), np.array([0.0, 1.0]))
    assert abs(D[0, 1] - 111.2) < 0.5, D
    assert np.isclose(law("matern32", 50.0, 0.0), 1) and law("matern32", 50.0, 100.0) < law("matern32", 100.0, 100.0)
    for nm in LAWS:
        L = fit(nm, law(nm, 120.0, mids()))
        assert abs(L / 120 - 1) < 0.03, (nm, L)
    rng = np.random.default_rng(0)
    z = rng.standard_normal((5000, 1))
    x = np.hstack([z, 0.6 * z + 0.8 * rng.standard_normal((5000, 1))])
    assert abs(pair_corr(x)[0, 1] - 0.6) < 0.03
    acc = Acc(1)
    acc.add(0, np.array([[0, 30.0], [30.0, 0]]), np.array([[1, 0.5], [0.5, 1]]), np.array([True, True]))
    c, n = acc.corr()
    assert n[0, 0] == 1 and c[0, 0] == 0.5
    print("self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--levels", nargs="+", default=["925", "850", "700", "500", "300", "200", "100", "50"])
    ap.add_argument("--fit", type=int, nargs=2, default=[2010, 2017])
    ap.add_argument("--val", type=int, nargs=2, default=[2018, 2021])
    ap.add_argument("--refit", type=int, nargs=2, default=[2010, 2021])
    a = ap.parse_args()
    if a.cmd == "check":
        _check()
    else:
        run(a)
