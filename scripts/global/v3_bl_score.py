"""V3 s1.40 / s1.42 boundary-layer scorer on the rebuild bench (DEV 2022-23, 44 stations, 44-level grid).
Usage (repo root): python scripts/global/v3_bl_score.py BASE ARM [ARM ...]   (data/kit/rebuild/<name>.npz from rebuild_bench model)
Metrics, truth = IGRA dev_truth on the same grid:
  inv     share of profiles with T(200 m) - T(10 m) > 0 (members pooled; truth share printed for reference)
  bias    mean T bias 10-1000 m (ensemble mean - truth), K
  blh     CRPS of the bulk-Ri BLH (eval_igra_blh.blh, dry theta, hydrostatic p from T) of members vs truth, m
  crps    T CRPS 1-5 km (the B4 'not worse' band)
Station-block bootstrap (EG.boot) for arm - base. --test runs a selftest only."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

G, RD = 9.80665, 287.05


def p_hydro(z, T):
    """(..., L) heights m, T K -> p Pa from 1e5 at z[0] (theta differences only need the ratio)."""
    dz = np.diff(z)
    lnp = -np.cumsum(G * dz / (RD * 0.5 * (T[..., 1:] + T[..., :-1])), -1)
    return 1e5 * np.exp(np.concatenate([np.zeros(T.shape[:-1] + (1,)), lnp], -1))


def blh_grid(z, T, u, v):
    """(n, L) -> (n,) BLH via eval_igra_blh.blh with RH missing (dry) and no surface record."""
    from eval_igra_blh import blh
    p = p_hydro(z, T)
    rh = np.full(z.shape, np.nan)
    return np.array([blh(z, T[i], rh, p[i], u[i], v[i]) if np.isfinite(T[i, :3]).all() else np.nan for i in range(len(T))])


def crps1(ens, y):
    """(n, m), (n,) -> (n,) CRPS, NaN members dropped, NaN if y NaN or < 10 members."""
    out = np.full(len(y), np.nan)
    for i in range(len(y)):
        e = ens[i][np.isfinite(ens[i])]
        if np.isfinite(y[i]) and len(e) >= 10:
            out[i] = np.abs(e - y[i]).mean() - 0.5 * np.abs(e[:, None] - e[None, :]).mean()
    return out


def metrics(e, y, H):
    i10, i200 = int(np.flatnonzero(H == 10)[0]), int(np.flatnonzero(H == 200)[0])
    jb, j15 = (H >= 10) & (H <= 1000), (H >= 1000) & (H <= 5000)
    n, M, _ = e["T"].shape
    out = {"inv": np.nanmean(e["T"][:, :, i200] - e["T"][:, :, i10] > 0, 1),
           "bias": np.nanmean(np.nanmean(e["T"][:, :, jb], 1) - y["T"][:, jb], 1)}
    import earthgram_global as EG
    out["crps"] = np.nanmean(EG.crps(e["T"], y["T"])[:, j15], 1)
    b = blh_grid(H, e["T"].reshape(n * M, -1), e["u"].reshape(n * M, -1), e["v"].reshape(n * M, -1)).reshape(n, M)
    out["blh"] = crps1(b, blh_grid(H, y["T"], y["u"], y["v"]))
    return out


def selftest():
    z = np.array([10.0, 100, 200, 500, 1000, 1500, 2000])
    # neutral layer to 800 m then strongly stable -> BLH near 800-1000 m; calm wind floor 1 m/s
    T = 290 - 0.0098 * (z - 10) + np.where(z > 800, 0.02 * (z - 800), 0)
    b = blh_grid(z, T[None], np.full((1, 7), 2.0), np.zeros((1, 7)))
    assert 500 < b[0] <= 1000, b
    p = p_hydro(z, np.full((1, 7), 280.0))
    assert abs(p[0, -1] / 1e5 - np.exp(-G * 1990 / (RD * 280))) < 1e-9
    c = crps1(np.array([[0.0] * 20]), np.array([1.0]))
    assert abs(c[0] - 1.0) < 1e-12
    print("v3_bl_score selftest ok")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 3:
        return
    import rebuild_bench as RB, earthgram_global as EG
    base, arms = sys.argv[1], sys.argv[2:]
    H = EG.heights()
    c, y, _, _ = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()[dev]
    yd = {k: y[k][dev] for k in EG.VARS}
    i10, i200 = int(np.flatnonzero(H == 10)[0]), int(np.flatnonzero(H == 200)[0])
    print(f"truth inversion share (T200 > T10): {np.nanmean(yd['T'][:, i200] - yd['T'][:, i10] > 0):.3f} over {dev.sum()} DEV cases")
    sc = {}
    for k in [base] + arms:
        e = RB.load_model(k, c)
        sc[k] = metrics({v: e[v][dev] for v in EG.VARS}, yd, H)
        s = sc[k]
        print(f"{k}: inv {np.nanmean(s['inv']):.3f}  T bias 10-1000 m {np.nanmean(s['bias']):+.3f} K  "
              f"BLH CRPS {np.nanmean(s['blh']):.1f} m  T CRPS 1-5 km {np.nanmean(s['crps']):.4f}")
    rng = np.random.default_rng(3)
    for a in arms:
        for met in ("inv", "bias", "blh", "crps"):
            mu, lo, hi = EG.boot(sc[a][met] - sc[base][met], st, rng)
            rel = mu / abs(np.nanmean(sc[base][met])) if met in ("blh", "crps") else np.nan
            print(f"  {a} - {base} {met}: {mu:+.4f} [{lo:+.4f}, {hi:+.4f}]" + (f" ({rel:+.1%})" if np.isfinite(rel) else ""))


if __name__ == "__main__":
    main()
