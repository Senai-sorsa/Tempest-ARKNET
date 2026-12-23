"""FR-13 R8-S1 (2026-12-11): how fast fine-scale wind decorrelates in time, for evolving GX21 / turbulence draws along long
flights. Read-only. Pass rule in docs/plans/FINISHING_PLAN.md (FR-13).

Truth: SGP C1 Doppler lidar (sgpdlprofwind4newsC1.c1, 15 min, 26 m gates). Fine-scale residual = u, v minus a 500 m running
mean in height; lag correlation at the same gate pooled per band. Evolution laws (analytic lag correlation):
  ou      exp(-t / tau)
  ou_nug  (1 - w) exp(-t / tau)          (w = share re-drawn at once)
  ou2     a exp(-t / tau1) + (1 - a) exp(-t / tau2)
Fit 2010-17, choose on VAL 2018-21, score once on DEV 2022-23. Profiler (915 MHz, hourly) 1998-2019 lags 60 / 120 min reported.

  python -E -P -W ignore data/kit/rebuild/fr13_decor.py check
  python -E -P -W ignore data/kit/rebuild/fr13_decor.py run
"""
import argparse
import datetime as dt
import glob
import os

import numpy as np

LIDAR = "data/raw/arm_sgp/sgpdlprofwind4newsC1.c1"
RWP = "data/raw/arm_sgp/sgp915rwpwindconC1.a1"
BANDS = ((0.0, 1000.0), (1000.0, 2000.0), (2000.0, 3000.0))
LAGS = np.array([15.0, 30.0, 60.0, 120.0])           # minutes
HALF_M = 250.0


def residual(z, x, min_frac=0.7):
    """x (time, gates) -> x minus a nan-aware running mean over +-HALF_M in height (NaN where the window is < min_frac full)."""
    out = np.full_like(x, np.nan)
    f = np.isfinite(x)
    x0 = np.where(f, x, 0.0)
    for g in range(z.size):
        k = np.abs(z - z[g]) <= HALF_M
        n = f[:, k].sum(1)
        m = x0[:, k].sum(1) / np.maximum(n, 1)
        ok = (n >= min_frac * k.sum()) & f[:, g]
        out[ok, g] = x[ok, g] - m[ok]
    return out


class Acc:
    """Pooled Pearson sums per (band, lag)."""
    def __init__(self, nb, nl):
        self.s = np.zeros((nb, nl, 5))

    def add(self, b, l, a, c):
        k = np.isfinite(a) & np.isfinite(c)
        a, c = a[k], c[k]
        self.s[b, l] += [a.size, a.sum(), c.sum(), (a * c).sum(), 0.5 * ((a * a).sum() + (c * c).sum())]

    def corr(self):
        n, sa, sc, sac, sq = np.moveaxis(self.s, -1, 0)
        n = np.maximum(n, 1)
        m = 0.5 * (sa + sc) / n
        return (sac / n - (sa / n) * (sc / n)) / (sq / n - m * m), self.s[..., 0]


def add_day(acc, t, z, u, v, lags_min, tol_min=2.0):
    tm = (t - t[0]) / np.timedelta64(1, "m")
    ru, rv = residual(z, u), residual(z, v)
    for b, (lo, hi) in enumerate(BANDS):
        g = (z >= lo) & (z < hi)
        for l, L in enumerate(lags_min):
            d = tm[None, :] - tm[:, None]
            i, j = np.nonzero(np.abs(d - L) <= tol_min)
            for r in (ru, rv):
                acc.add(b, l, r[i][:, g].ravel(), r[j][:, g].ravel())


def lidar_day(path):
    import xarray as xr
    with xr.open_dataset(path) as d:
        t, z, u, v = d.time.values, d.height.values.astype(float), d.u.values.astype(float), d.v.values.astype(float)
        ue, ve = d.u_error.values.astype(float), d.v_error.values.astype(float)
    bad = ~(np.hypot(u, v) < 60)
    if QC_MS is not None:              # variant: drop gates whose retrieval error exceeds QC_MS m/s (noise gates dilute the residual correlation)
        bad |= ~((ue <= QC_MS) & (ve <= QC_MS))
    u[bad], v[bad] = np.nan, np.nan
    k = z <= BANDS[-1][1] + HALF_M
    return t, z[k], u[:, k], v[:, k]


def rwp_day(path):
    import xarray as xr
    with xr.open_dataset(path) as d:
        t = d.time.values
        z = d.height_p.values[:, 0].astype(float) * (1000.0 if float(np.nanmax(d.height_p.values[:, 0])) < 50 else 1.0)
        u, v = d.u_wind.values[:, :, 0].astype(float), d.v_wind.values[:, :, 0].astype(float)
    bad = ~(np.hypot(u, v) < 60) | (u < -900) | (v < -900)
    u[bad], v[bad] = np.nan, np.nan
    o = np.argsort(z)
    return t, z[o], u[:, o], v[:, o]


def files(folder, y0, y1, per_year, rng):
    out = []
    for y in range(y0, y1 + 1):
        f = sorted(glob.glob(os.path.join(folder, f"*.{y}[0-9][0-9][0-9][0-9].*")))
        if f:
            out += list(rng.choice(f, min(per_year, len(f)), replace=False))
    return out


def thin15(t, tol_min=2.0):
    """variant: one profile per 15 min mark (nearest within tol), so a high-cadence year does not dominate the pooled sums."""
    tm = (t - t[0].astype("datetime64[D]")) / np.timedelta64(1, "m")
    keep = []
    for mark in np.arange(0, 1440, 15.0):
        d = np.abs(tm - mark)
        i = int(np.argmin(d))
        if d[i] <= tol_min:
            keep.append(i)
    return np.unique(np.array(keep, int))   # empty day -> empty int index


THIN = False
QC_MS = None


def truth(folder, reader, y0, y1, per_year, lags, seed=0):
    acc = Acc(len(BANDS), len(lags))
    for f in files(folder, y0, y1, per_year, np.random.default_rng(seed)):
        try:
            t, z, u, v = reader(f)
        except Exception as e:                 # an unreadable day is skipped, counted in the log
            print(f"  skip {os.path.basename(f)}: {type(e).__name__}", flush=True)
            continue
        if THIN:
            k = thin15(t)
            if k.size < 2:
                continue
            t, u, v = t[k], u[k], v[k]
        add_day(acc, t, z, u, v, lags)
    return acc.corr()


def law(name, p, t):
    if name == "ou":
        return np.exp(-t / p[0])
    if name == "ou_nug":
        return (1 - p[1]) * np.exp(-t / p[0])
    if name == "ou_floor":                     # variant 2: decaying share a + persistent floor b (slow structure), instant re-draw for the rest
        return p[1] * np.exp(-t / p[0]) + p[2]
    if name == "sexp":                         # variant 5: stretched exponential a exp(-(t / tau)^beta) (beta < 1 = heavy tail)
        return p[1] * np.exp(-(t / p[0]) ** p[2])
    return p[2] * np.exp(-t / p[0]) + (1 - p[2]) * np.exp(-t / p[1])


GRID = {"ou": [(tau,) for tau in np.geomspace(5, 2000, 160)],
        "ou_nug": [(tau, w) for tau in np.geomspace(5, 2000, 80) for w in np.linspace(0, 0.6, 31)],
        "ou2": [(t1, t2, a) for t1 in np.geomspace(3, 120, 30) for t2 in np.geomspace(60, 3000, 30) for a in np.linspace(0, 1, 21)]}
GRID_V2 = {"ou_floor": [(tau, a, b) for tau in np.geomspace(5, 600, 40) for a in np.linspace(0, 1, 41) for b in np.linspace(0, 0.5, 26) if a + b <= 1]}
GRID_V3 = {"sexp": [(tau, a, be) for tau in np.geomspace(5, 2000, 60) for a in np.linspace(0.3, 1, 29) for be in np.linspace(0.2, 1.5, 27)]}


def fit(name, ac):
    """ac (lags,) -> best params by max abs error, then rms."""
    P = np.array({**GRID, **GRID_V2, **GRID_V3}[name], float)
    M = np.stack([law(name, P.T, L) for L in LAGS], 1)       # (n params, lags)
    e = np.abs(M - ac)
    i = np.lexsort(((e ** 2).mean(1), e.max(1)))[0]
    return tuple(P[i])


def run(a):
    print(f"fine-scale residual = wind - {2 * HALF_M:.0f} m running mean; bands {BANDS}; lags {LAGS} min", flush=True)
    (f0, f1), (v0, v1), (r0, r1) = a.fit, a.val, a.refit
    assert max(f1, v1, r1) <= 2021, "fit / VAL / refit must stay <= 2021"
    ac_fit, n_fit = truth(LIDAR, lidar_day, f0, f1, a.per_year, LAGS)
    ac_val, n_val = truth(LIDAR, lidar_day, v0, v1, a.per_year, LAGS, 1)
    for nm, ac, n in ((f"fit {f0}-{f1 % 100:02d}", ac_fit, n_fit), (f"VAL {v0}-{v1 % 100:02d}", ac_val, n_val)):
        print(f"{nm}: " + " | ".join(f"{lo/1e3:.0f}-{hi/1e3:.0f} km " + " ".join(f"{x:.2f}" for x in ac[b]) + f" (pairs {n[b, 0]:.0f})"
                                     for b, (lo, hi) in enumerate(BANDS)), flush=True)
    best = None
    names = list(GRID) + (list(GRID_V2) if a.floor else []) + (list(GRID_V3) if a.sexp else [])
    if a.per_band:
        return run_per_band(a, names, ac_fit, ac_val)
    for name in names:
        P = [fit(name, ac_fit[b]) for b in range(len(BANDS))]
        err = np.array([np.abs(law(name, np.array(P[b]), LAGS) - ac_val[b]) for b in range(len(BANDS))])
        ok = bool(err.max() <= 0.1)
        print(f"  {name:6s} params/band {[tuple(round(float(x), 2) for x in p) for p in P]}  VAL max err {err.max():.3f} "
              f"(per band {err.max(1).round(3).tolist()}) -> {'PASS' if ok else 'FAIL'}", flush=True)
        if best is None or (ok, -err.max()) > (best[2], -best[3]):
            best = (name, P, ok, err.max())
    name = best[0]
    ac_all, _ = truth(LIDAR, lidar_day, r0, r1, a.per_year, LAGS, 2)
    P = [fit(name, ac_all[b]) for b in range(len(BANDS))]
    print(f"chosen on VAL: {name}; refit {r0}-{r1 % 100:02d}:{[tuple(round(float(x), 2) for x in p) for p in P]}", flush=True)
    ac_dev, n_dev = truth(LIDAR, lidar_day, 2022, 2023, a.per_year, LAGS, 3)
    err = np.array([np.abs(law(name, np.array(P[b]), LAGS) - ac_dev[b]) for b in range(len(BANDS))])
    for b, (lo, hi) in enumerate(BANDS):
        print(f"DEV {lo/1e3:.0f}-{hi/1e3:.0f} km truth " + " ".join(f"{x:.2f}" for x in ac_dev[b]) + "  model "
              + " ".join(f"{x:.2f}" for x in law(name, np.array(P[b]), LAGS)) + f"  max err {err[b].max():.3f} (pairs {n_dev[b, 0]:.0f})")
    print(f"verdict: {'PASS' if err.max() <= 0.1 else 'FAIL'} (max err {err.max():.3f})", flush=True)
    if a.no_rwp:
        return
    ac_r, n_r = truth(RWP, rwp_day, 1998, 2019, a.rwp_per_year, np.array([60.0, 120.0]), 4)
    print("profiler 1998-2019 (hourly) lag 60 / 120 min: " + " | ".join(
        f"{lo/1e3:.0f}-{hi/1e3:.0f} km {ac_r[b, 0]:.2f} / {ac_r[b, 1]:.2f} (pairs {n_r[b, 0]:.0f})" for b, (lo, hi) in enumerate(BANDS)))


def run_per_band(a, names, ac_fit, ac_val):
    """variant 5: choose the law per band on VAL (min max-err), refit each band with its law, score DEV once."""
    (r0, r1) = a.refit
    pick = []
    for b, (lo, hi) in enumerate(BANDS):
        errs = {n: float(np.abs(law(n, np.array(fit(n, ac_fit[b])), LAGS) - ac_val[b]).max()) for n in names}
        nb = min(errs, key=errs.get)
        pick.append(nb)
        print(f"  band {lo/1e3:.0f}-{hi/1e3:.0f} km VAL max err " + " ".join(f"{n} {e:.3f}" for n, e in errs.items()) + f" -> {nb}", flush=True)
    ac_all, _ = truth(LIDAR, lidar_day, r0, r1, a.per_year, LAGS, 2)
    P = [fit(pick[b], ac_all[b]) for b in range(len(BANDS))]
    print(f"chosen per band on VAL: {pick}; refit {r0}-{r1 % 100:02d}: {[tuple(round(float(x), 2) for x in p) for p in P]}", flush=True)
    ac_dev, n_dev = truth(LIDAR, lidar_day, 2022, 2023, a.per_year, LAGS, 3)
    err = np.array([np.abs(law(pick[b], np.array(P[b]), LAGS) - ac_dev[b]) for b in range(len(BANDS))])
    for b, (lo, hi) in enumerate(BANDS):
        print(f"DEV {lo/1e3:.0f}-{hi/1e3:.0f} km truth " + " ".join(f"{x:.2f}" for x in ac_dev[b]) + "  model "
              + " ".join(f"{x:.2f}" for x in law(pick[b], np.array(P[b]), LAGS)) + f"  max err {err[b].max():.3f} (pairs {n_dev[b, 0]:.0f})")
    print(f"verdict: {'PASS' if err.max() <= 0.1 else 'FAIL'} (max err {err.max():.3f})", flush=True)


def _check():
    rng = np.random.default_rng(0)
    z = np.arange(0, 3000, 26.0)
    # AR(1) in time with phi = 0.8 per 15 min on a smooth-free field: residual lag-1 correlation ~0.8
    T, x = 400, np.zeros((400, z.size))
    x[0] = rng.standard_normal(z.size)
    for i in range(1, T):
        x[i] = 0.8 * x[i - 1] + 0.6 * rng.standard_normal(z.size)
    t = np.datetime64("2020-01-01T00:00") + np.arange(T) * np.timedelta64(15, "m")
    acc = Acc(len(BANDS), 2)
    add_day(acc, t, z, x + 5.0, x.copy(), np.array([15.0, 30.0]))
    c, _ = acc.corr()
    assert np.all(np.abs(c[:, 0] - 0.8) < 0.05) and np.all(np.abs(c[:, 1] - 0.64) < 0.06), c
    assert np.allclose(law("ou", np.array([30.0]), 30.0), np.exp(-1))
    p = fit("ou_nug", 0.7 * np.exp(-LAGS / 50))
    assert abs(p[0] - 50) < 5 and abs(p[1] - 0.3) < 0.03, p
    tt = np.datetime64("2020-01-01T00:00") + np.arange(0, 1440, 3) * np.timedelta64(1, "m")
    assert thin15(tt).size == 96, "3-min cadence -> 96 marks"
    q = fit("ou_floor", 0.5 * np.exp(-LAGS / 30) + 0.2)
    assert np.abs(law("ou_floor", np.array(q), LAGS) - (0.5 * np.exp(-LAGS / 30) + 0.2)).max() < 0.02, q
    y = 0.8 * np.exp(-(LAGS / 60) ** 0.5)
    r = fit("sexp", y)
    assert np.abs(law("sexp", np.array(r), LAGS) - y).max() < 0.02, r
    print("self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--per-year", type=int, default=60)
    ap.add_argument("--rwp-per-year", type=int, default=15)
    # variants (defaults = the first run): fit / VAL / refit windows, the floor law, skip the profiler cross-check
    ap.add_argument("--fit", type=int, nargs=2, default=[2010, 2017])
    ap.add_argument("--val", type=int, nargs=2, default=[2018, 2021])
    ap.add_argument("--refit", type=int, nargs=2, default=[2010, 2021])
    ap.add_argument("--floor", action="store_true")
    ap.add_argument("--no-rwp", action="store_true")
    ap.add_argument("--sexp", action="store_true", help="variant: add the stretched-exponential law")
    ap.add_argument("--per-band", action="store_true", help="variant: choose the law per band on VAL")
    ap.add_argument("--qc", type=float, default=None, help="variant: max u/v retrieval error (m/s) kept")
    ap.add_argument("--thin", action="store_true", help="variant: thin each day to the 15 min marks (all periods, DEV included)")
    ap.add_argument("--years", action="store_true", help="per-year truth table only (2010-2021), to see regime breaks")
    a = ap.parse_args()
    THIN, QC_MS = a.thin, a.qc
    if a.cmd == "check":
        _check()
    elif a.years:
        for y in range(2010, 2022):
            ac, n = truth(LIDAR, lidar_day, y, y, a.per_year, LAGS, y)
            print(f"{y}: " + " | ".join(" ".join(f"{x:.2f}" for x in ac[b]) + f" ({n[b, 0]:.0f})" for b in range(len(BANDS))), flush=True)
    else:
        run(a)
