"""RA59: user-facing derived quantities on DEV 2022-23 (read-only scorer, no defaults touched).
Density at 5 / 10 / 15 km (% of standard), layer-mean (ballistic) u / v 0-5 and 0-18 km, freezing level, tropopause
(lapse < 2 K/km over 2 km, 5-17 km), jet speed and height. CRPS change vs the station climatology ensemble, plus
spread/skill (mean member sd / RMSE of ens mean), 5-95 miss rate and bias.
    python scripts/global/rebuild_user_score.py ARM [ARM ...] > data/kit/rebuild/exp_user_X.log
    python scripts/global/rebuild_user_score.py --selftest"""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS, float); DZ = np.diff(H); WZ = np.gradient(H)
G, RD = 9.80665, 287.05


def dens(T, ps0):
    """Dry hydrostatic column from a common surface pressure ps0 (n,); T (n, M, L) in K -> density kg/m3."""
    Tm = 0.5 * (T[..., 1:] + T[..., :-1]); lnp = np.zeros(T.shape)
    lnp[..., 1:] = -np.cumsum(G * DZ / (RD * Tm), -1)
    return ps0[:, None, None] * np.exp(lnp) / (RD * T)


def first_cross(T, thr):
    b = T <= thr; i = np.argmax(b, -1); return np.where(b.any(-1), H[i], np.nan)


def trop(T):
    lap = -(T[..., 4:] - T[..., :-4]) / (H[4:] - H[:-4]) * 1000
    ok = (lap < 2) & (H[:-4] >= 5000) & (H[:-4] <= 17000); i = np.argmax(ok, -1)
    return np.where(ok.any(-1), H[:-4][i], np.nan)


def scal(u, v, T, ps0):
    """Derived scalars from (n, M, L) profiles (T in K)."""
    out = {}; rho = dens(T, ps0)
    for z in [5000, 10000, 15000]:
        j = int(np.argmin(np.abs(H - z))); out[f"rho {z // 1000} km (% std)"] = 100 * rho[..., j] / (1.225 * np.exp(-z / 8500))
    for lo, hi in [(0, 5000), (0, 18000)]:
        q = (H >= lo) & (H <= hi)
        out[f"ballistic u {lo // 1000}-{hi // 1000} km"] = (u[..., q] * WZ[q]).sum(-1) / WZ[q].sum()
        out[f"ballistic v {lo // 1000}-{hi // 1000} km"] = (v[..., q] * WZ[q]).sum(-1) / WZ[q].sum()
    out["freezing level (m)"] = first_cross(T, 273.15)
    out["tropopause (m)"] = trop(T)
    s = np.hypot(u, v); out["jet speed"] = np.nanmax(s, -1); out["jet height (m)"] = np.where(np.isfinite(s).any(-1), H[np.argmax(np.where(np.isfinite(s), s, -1), -1)], np.nan)   # audit AUD-029
    return out


def fill(a):
    """Interior gaps: linear in height; leading gap copies the first reported level; trailing gap stays NaN."""
    a = a.copy(); f = a.reshape(-1, a.shape[-1])
    for r in f:
        ok = np.isfinite(r)
        if ok.sum() >= 2 and not ok.all():
            i0, i1 = np.flatnonzero(ok)[[0, -1]]; r[i0:i1 + 1] = np.interp(H[i0:i1 + 1], H[ok], r[ok])
            r[:i0] = r[i0]   # shortcut: lowest missing levels copy the first reported one (same for obs and members); fine for scoring, not for a product
    return a


def crps(ens, ob):
    """Per-case ensemble CRPS over finite members (>= 20), mean over cases; returns (mean, n)."""
    vals = []
    for e, o in zip(ens, ob):
        e = np.sort(e[np.isfinite(e)])
        if not np.isfinite(o) or len(e) < 20: continue
        M = len(e); w = (2 * np.arange(1, M + 1) - M - 1) / M ** 2
        vals.append(np.abs(e - o).mean() - (e * w).sum())
    return (np.mean(vals) if vals else np.nan), len(vals)


def stats(e, o):
    ok = np.isfinite(o) & (np.isfinite(e).sum(1) >= 20)
    if ok.sum() < 2: return np.nan, np.nan, np.nan
    m = np.nanmean(e[ok], 1); sd = np.sqrt(np.nanmean(np.nanvar(e[ok], 1))); err = np.sqrt(np.mean((m - o[ok]) ** 2))
    lo, hi = np.nanpercentile(e[ok], 5, 1), np.nanpercentile(e[ok], 95, 1)
    return sd / err, np.mean((o[ok] < lo) | (o[ok] > hi)), np.mean(m - o[ok])


def selftest():
    # isothermal 250 K column: density follows p0 exp(-gz/RT)/(RT); tropopause from a profile with a kink at 11 km
    T = np.full((1, 1, len(H)), 250.0); ps0 = np.array([101325.0])
    r = dens(T, ps0)[0, 0]; ex = 101325 * np.exp(-G * (H - H[0]) / (RD * 250)) / (RD * 250)   # ps0 sits at the lowest level
    assert np.allclose(r, ex, rtol=1e-3), "density"
    T2 = np.where(H < 11000, 288.15 - 6.5e-3 * H, 216.65)[None, None]
    tp = trop(T2)[0, 0]; assert 9000 <= tp <= 11000, tp   # first level whose 2 km forward lapse < 2 K/km
    fz = first_cross(T2, 273.15)[0, 0]; assert abs(fz - 15 / 6.5e-3) < 600, fz
    u = np.ones((1, 1, len(H))) * 3.0; assert np.isclose(scal(u, u, T2, ps0)["ballistic u 0-5 km"][0, 0], 3.0)
    a = np.array([[np.nan, 1.0, np.nan, 3.0] + [np.nan] * (len(H) - 4)]); f = fill(a)[0]
    assert f[0] == 1.0 and np.isfinite(f[2]) and np.isnan(f[5]), f[:6]
    e = np.linspace(-1, 1, 101)[None]; c1, _ = crps(e, np.array([0.0])); assert 0 < c1 < 0.2, c1
    print("selftest ok")


def main(arms):
    import rebuild_bench as RB
    c, y, m, cl = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy()
    mods = {"clim": cl}; mods.update({k: RB.load_model(k, c) for k in arms})
    yd = {k: y[k][dev] for k in ["u", "v", "T"]}
    TK = (lambda t: t + 273.15) if np.nanmedian(yd["T"]) < 100 else (lambda t: t)
    ps0 = 101325 * (1 - 2.25577e-5 * c.elev.to_numpy()[dev]) ** 5.25588   # common ps: isolates the T-driven density part
    ok = np.isfinite(yd["u"]) & np.isfinite(yd["v"]) & np.isfinite(yd["T"])
    yo = {k: fill(np.where(ok, yd[k], np.nan)) for k in yd}
    so = {k: v[:, 0] for k, v in scal(yo["u"][:, None], yo["v"][:, None], TK(yo["T"][:, None]), ps0).items()}
    res = {}
    for a, d in mods.items():   # members see the sounding's missing levels, then the same fill
        e = {k: fill(np.where(ok[:, None, :], d[k][dev], np.nan)) for k in ["u", "v", "T"]}
        res[a] = scal(e["u"], e["v"], TK(e["T"]), ps0)
    print(f"### RA59 user-facing derived quantities - DEV 2022-23 (n = {int(dev.sum())}); CRPS change vs station clim; ss / miss5-95 / bias\n")
    print(f"{'quantity':26s} {'clim crps':>9s}  " + "  ".join(f"{a:>28s}" for a in arms))
    for k in so:
        cc, n = crps(res["clim"][k], so[k]); s0 = stats(res["clim"][k], so[k])
        row = f"{k:26s} {cc:9.3f}  "
        for a in arms:
            cm, _ = crps(res[a][k], so[k]); ss, mi, bi = stats(res[a][k], so[k])
            row += f"  {100 * (cm / cc - 1):+6.1f}% {ss:4.2f} {mi:.3f} {bi:+8.2f}"
        print(row + f"   n {n}  clim ss {s0[0]:.2f} miss {s0[1]:.3f} bias {s0[2]:+.2f}", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest()
    elif len(sys.argv) > 1: main(sys.argv[1:])
    else: sys.exit(__doc__)
