"""V3 s1.44 screen: post-hoc Kelvin-Helmholtz relaxation on generated members (no retraining).
For each layer with mid-height in [zmin, 16 km], stable (N^2 > 0) and bulk Ri < ric, shrink the wind difference between its two
levels so Ri = ric, keeping the layer mean (equal weights) of u and v; a few top-down sweeps because neighbours interact.
T is untouched, so N^2 is fixed and Ri only rises. Below zmin a C1 smoothstep gate (zmin - 1 km .. zmin) fades it out.
Usage (repo root): python scripts/global/v3_khi_screen.py BASE [--zmin 1500] [--ric 0.25] [--conv N2 | --both N2] [--test]
Prints Ri < 0.25 share (truth / base / relaxed) and u, v CRPS per band, relaxed - base with station-block CI."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
from v3_bl_score import p_hydro
from v3_gap_table import ri_share

G = 9.80665


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def relax(z, T, u, v, zmin=1500.0, zmax=16000.0, ric=0.25, sweeps=3):
    """(..., L) arrays -> relaxed (u, v); NaN levels left alone."""
    u, v = u.copy(), v.copy()
    th = T * (1e5 / p_hydro(z, T)) ** 0.2857
    dz = np.diff(z); zm = 0.5 * (z[1:] + z[:-1])
    n2 = G / (0.5 * (th[..., 1:] + th[..., :-1])) * np.diff(th, axis=-1) / dz
    gate = smoothstep((zm - (zmin - 1000.0)) / 1000.0) * (zm <= zmax)
    for _ in range(sweeps):
        for k in np.flatnonzero(gate > 0)[::-1]:
            du, dv = u[..., k + 1] - u[..., k], v[..., k + 1] - v[..., k]
            s2 = (du ** 2 + dv ** 2) / dz[k] ** 2
            with np.errstate(divide="ignore", invalid="ignore"):
                f = np.sqrt(np.clip(n2[..., k] / (ric * s2), 0.0, 1.0))      # du scale so Ri = ric
            f = np.where((n2[..., k] > 0) & np.isfinite(f), f, 1.0)
            f = 1.0 - gate[k] * (1.0 - f)
            for w, d in ((u, du), (v, dv)):
                m = 0.5 * (w[..., k] + w[..., k + 1])
                w[..., k], w[..., k + 1] = np.where(np.isfinite(d), m - 0.5 * f * d, w[..., k]), np.where(np.isfinite(d), m + 0.5 * f * d, w[..., k + 1])
    return u, v


def adjust_static(z, T, n2min=0.0, zmin=1500.0, zmax=16000.0, sweeps=5):
    """Dry convective adjustment: layers (mid-height in [zmin, zmax], same smoothstep gate) with N^2 < n2min get theta moved
    apart symmetrically to N^2 = n2min (layer mean theta kept); p from the input T, held fixed. (..., L) -> T."""
    p = p_hydro(z, T); ex = (p / 1e5) ** 0.2857
    th = T / ex
    dz = np.diff(z); zm = 0.5 * (z[1:] + z[:-1])
    gate = smoothstep((zm - (zmin - 1000.0)) / 1000.0) * (zm <= zmax)
    for _ in range(sweeps):
        for k in np.flatnonzero(gate > 0):
            a, b = th[..., k], th[..., k + 1]
            m = 0.5 * (a + b)
            need = n2min * m * dz[k] / G                          # theta difference for N^2 = n2min
            d = b - a
            new = np.where(np.isfinite(d) & (d < need), d + gate[k] * (need - d), d)
            th[..., k], th[..., k + 1] = np.where(np.isfinite(d), m - 0.5 * new, a), np.where(np.isfinite(d), m + 0.5 * new, b)
    return th * ex


def selftest():
    z = np.array([10.0, 1000, 2000, 3000, 4000, 5000])
    T = 290 - 0.0065 * (z - 10)
    u = np.array([0.0, 0, 0, 60, 60, 60])[None]
    v = np.zeros((1, 6))
    ur, vr = relax(z, T[None], u, v, sweeps=10)
    assert ri_share(z, T[None], u, v, 1500, 16000) > 0 and ri_share(z, T[None], ur, vr, 1500, 16000) == 0.0
    assert abs(ur.mean() - u.mean()) < 1e-9                # momentum kept (equal weights)
    ur0, _ = relax(z, T[None], np.zeros((1, 6)), v)
    assert (ur0 == 0).all()                                # calm stays calm
    Tu = T.copy(); Tu[3] = Tu[2] - 15.0                    # superadiabatic 2-3 km layer
    Ta = adjust_static(z, Tu[None], 1e-5, sweeps=20)[0]
    th = Ta * (1e5 / p_hydro(z, Tu[None])[0]) ** 0.2857
    assert (np.diff(th)[2:] > 0).all() and abs(Ta[0] - Tu[0]) < 1e-9
    assert np.allclose(adjust_static(z, T[None], 0.0)[0], T)   # already stable: unchanged
    print("v3_khi_screen selftest ok")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 2:
        return
    import rebuild_bench as RB, earthgram_global as EG
    base = sys.argv[1]
    zmin = float(sys.argv[sys.argv.index("--zmin") + 1]) if "--zmin" in sys.argv else 1500.0
    ric = float(sys.argv[sys.argv.index("--ric") + 1]) if "--ric" in sys.argv else 0.25
    H = EG.heights()
    c, y, _, _ = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()[dev]
    e = {k: x[dev] for k, x in RB.load_model(base, c).items()}
    yd = {k: y[k][dev] for k in EG.VARS}
    if "--conv" in sys.argv:   # static-stability screen instead of the shear relaxation
        n2min = float(sys.argv[sys.argv.index("--conv") + 1])
        Ta = adjust_static(H, e["T"], n2min, zmin=zmin)
        th = lambda T: T * (1e5 / p_hydro(H, T)) ** 0.2857
        zm = 0.5 * (H[1:] + H[:-1]); j = (zm >= zmin) & (zm <= 16000)
        for nm, T in (("truth", yd["T"]), ("base", e["T"]), ("adjusted", Ta)):
            d = np.diff(th(T), axis=-1)[..., j]; ok = np.isfinite(d)
            print(f"  {nm:8s} theta-decreasing layers >= {zmin:.0f} m: {(d[ok] <= 0).mean():.4f}  Ri<0.25 {ri_share(H, T, e['u'] if nm != 'truth' else yd['u'], e['v'] if nm != 'truth' else yd['v']):.4f}")
        rng = np.random.default_rng(7); worst = 0.0
        cb, ca = EG.crps(e["T"], yd["T"]), EG.crps(Ta, yd["T"])
        for name, lo, hi in EG.BANDS:
            jj = (H >= lo) & (H < hi)
            b, r = np.nanmean(cb[:, jj], 1), np.nanmean(ca[:, jj], 1)
            mu, l, h = EG.boot(r - b, st, rng); s0 = np.nanmean(b); worst = max(worst, mu / s0)
            print(f"  crps T {name:8s} base {s0:.4f} adjusted {mu / s0:+.2%} [{l / s0:+.2%}, {h / s0:+.2%}]")
        print(f"RESULT conv n2min {n2min:g}: worst T band {worst:+.2%}")
        return
    if "--both" in sys.argv:   # convective adjustment of T first (T CRPS as in --conv), then the shear relaxation on it
        e["T"] = adjust_static(H, e["T"], float(sys.argv[sys.argv.index("--both") + 1]), zmin=zmin)
        print(f"  T convectively adjusted first (n2min {sys.argv[sys.argv.index('--both') + 1]})")
    ur, vr = relax(H, e["T"], e["u"], e["v"], zmin=zmin, ric=ric)
    print(f"KHI relax {base} zmin {zmin:.0f} ric {ric} on DEV, n = {dev.sum()}")
    print(f"Ri<0.25 share 1.5-16 km: truth {ri_share(H, yd['T'], yd['u'], yd['v']):.4f}  base {ri_share(H, e['T'], e['u'], e['v']):.4f}  "
          f"relaxed {ri_share(H, e['T'], ur, vr):.4f}")
    rng = np.random.default_rng(7); worst = 0.0
    for v, xr in (("u", ur), ("v", vr)):
        cb, cr = EG.crps(e[v], yd[v]), EG.crps(xr, yd[v])
        for name, lo, hi in EG.BANDS:
            j = (H >= lo) & (H < hi)
            b, r = np.nanmean(cb[:, j], 1), np.nanmean(cr[:, j], 1)
            mu, l, h = EG.boot(r - b, st, rng); s = np.nanmean(b)
            worst = max(worst, mu / s)
            print(f"  crps {v} {name:8s} base {s:.4f} relaxed {mu / s:+.2%} [{l / s:+.2%}, {h / s:+.2%}]")
        sh_b = np.nanmean(np.abs(np.diff(e[v], axis=-1)), (0, 1)); sh_r = np.nanmean(np.abs(np.diff(xr, axis=-1)), (0, 1))
        sh_t = np.nanmean(np.abs(np.diff(yd[v], axis=-1)), 0)
        jj = (0.5 * (H[1:] + H[:-1]) >= 1500)
        print(f"  mean |d{v}| per layer >= 1.5 km: truth {sh_t[jj].mean():.3f} base {sh_b[jj].mean():.3f} relaxed {sh_r[jj].mean():.3f}")
    print(f"RESULT worst u/v band {worst:+.2%}")


if __name__ == "__main__":
    main()
