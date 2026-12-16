"""V3-14 (docs/plans/V3_WORKPLAN.md, Track 6): EnGMF day-of-launch update vs the Gaussian (Launch.observe-style) update.

Setting: the climate-mode V2 ensemble (mix(shrink(raw)), 100 members, u / v / T on 44 levels) is updated on the launch-day
pad reading = the balloon's own 10 m u, v, T (sd 1.0 / 1.0 m/s, 0.5 K). Baseline: perturbed-observation EnKF
(tempest.calibrate.engmf.enkf_update, the linear-Gaussian conditioning Launch.observe applies). Candidate: EnGMF
(engmf_update, kernel bandwidth beta). Both use the same vertical taper exp(-0.5 (z / Lz)^2) on Sigma H'.
Fit (no DEV): Lz on B5 2021 for the EnKF (min u + v + T 0-1 km CRPS), then beta on B5 2021 (min inversion-case T 0-1 km).
Scored without the observed 10 m level. Inversion case (set before): balloon max T at <= 1 km minus its 10 m T > 1 K.
Rule (set before the DEV run): DEV inversion-case T 0-1 km CRPS better than the EnKF with the station-block CI excluding 0,
and no u / v / T x band cell (all cases) worse with CI excluding 0 -> opt-in utility; else FAIL.
    python -I scripts/global/v3_14_engmf.py   (env EG_TAG names a variant; EG_BETA / EG_LZ override the fit)"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
os.chdir(ROOT)
import numpy as np
import v3_10_lowwind as L
import earthgram_global as EG
from tempest.calibrate.engmf import enkf_update, engmf_update, hybrid_update

H, V, BAND = L.H, L.V, L.BAND
NH = len(H)
OBS = [0, NH, 2 * NH]
R = (1.0, 1.0, 0.5)
LZ_GRID = (500.0, 1000.0, 2000.0, 4000.0, np.inf)
B_GRID = (0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0)
TAG = os.environ.get("EG_TAG", "")
HYB = "EG_Z1" in os.environ                                 # 0p1 variant: localised EnGMF (EnGMF below z1, EnKF above z2)
Z1, Z2 = float(os.environ.get("EG_Z1", 1000)), float(os.environ.get("EG_Z2", 2000))
A = np.tile(np.where(H <= Z1, 1.0, np.where(H >= Z2, 0.0, 0.5 * (1 + np.cos(np.pi * (H - Z1) / max(Z2 - Z1, 1e-9))))), 3)


def gmf(X, yi, r, b, g, loc):
    return hybrid_update(X, OBS, yi, r, b, g, A, loc=loc) if HYB else engmf_update(X, OBS, yi, r, b, g, loc=loc)


def taper(lz):
    t = np.ones(NH) if not np.isfinite(lz) else np.exp(-0.5 * (H / lz) ** 2)
    return np.tile(t, 3)[:, None] * np.ones((1, 3))


def run(F, y, fn, seed=11):
    n, M = F["u"].shape[:2]
    out = {v: np.empty_like(F[v]) for v in V}
    for i in range(n):
        yi = np.array([y[v][i, 0] for v in V])
        if not np.isfinite(yi).all():
            for v in V:
                out[v][i] = F[v][i]
            continue
        X = np.concatenate([F[v][i] for v in V], 1)
        Z = fn(X, yi, np.random.default_rng([seed, i]))
        for k, v in enumerate(V):
            out[v][i] = Z[:, k * NH:(k + 1) * NH]
    return out


def unobs(y):
    z = {v: y[v].copy() for v in V}
    for v in V:
        z[v][:, 0] = np.nan
    return z


def inversion(y):
    J = H <= 1000
    return (np.nanmax(y["T"][:, J], 1) - y["T"][:, 0]) > 1.0


def band_crps(E, y, v, b, m=None):
    cr = np.nanmean(EG.crps(E[v], y[v])[:, BAND[b]], 1)
    return np.nanmean(cr if m is None else cr[m])


def main():
    B = "data/kit/rebuild/"
    cb, rb, clb, yb = L.load(B + "b5_gx22le_s100.npz", B + "b5_clim.npz", B + "b5_truth.npz", B + "b5_cases.csv", (2021,))
    assert cb.year.max() <= 2021
    Fb = L.final(rb, clb); ys = unobs(yb); mb = inversion(yb)
    print(f"== fit on B5 2021: {len(cb)} cases, {mb.sum()} inversion")
    if "EG_LZ" in os.environ:
        lz = float(os.environ["EG_LZ"])
    else:
        best = None
        for z in LZ_GRID:
            E = run(Fb, yb, lambda X, yi, g, t=taper(z): enkf_update(X, OBS, yi, R, g, loc=t))
            s = sum(band_crps(E, ys, v, "0-1 km") for v in V)
            print(f"  EnKF Lz {z:>6.0f}: u+v+T 0-1 km {s:.4f}")
            best = (z, s) if best is None or s < best[1] - 1e-9 else best
        lz = best[0]
    tp = taper(lz)
    E0 = run(Fb, yb, lambda X, yi, g: enkf_update(X, OBS, yi, R, g, loc=tp))
    print(f"  chosen Lz {lz:.0f}; EnKF inversion T 0-1 km {band_crps(E0, ys, 'T', '0-1 km', mb):.4f}")
    if "EG_BETA" in os.environ:
        beta = float(os.environ["EG_BETA"])
    else:
        best = None
        for bt in B_GRID:
            E = run(Fb, yb, lambda X, yi, g, b=bt: gmf(X, yi, R, b, g, tp))
            s = band_crps(E, ys, "T", "0-1 km", mb); a = sum(band_crps(E, ys, v, "0-1 km") for v in V)
            print(f"  EnGMF beta {bt:.2f}: inversion T 0-1 km {s:.4f}   all u+v+T 0-1 km {a:.4f}")
            best = (bt, s) if best is None or s < best[1] - 1e-9 else best
        beta = best[0]
    print(f"  chosen beta {beta:.2f}" + (f"; localised: EnGMF <= {Z1:.0f} m, EnKF >= {Z2:.0f} m" if HYB else ""))

    # ---- DEV 2022-23, once
    D = "data/kit/cmp/"
    c, raw, C, y = L.load(D + "cmp_v2raw.npz", D + "cmp_clim.npz", D + "cmp_truth.npz", D + "cmp_cases.csv", (2022, 2023))
    assert set(c.year) <= {2022, 2023}
    F = L.final(raw, C); ys = unobs(y); m = inversion(y); st = c.station.to_numpy()
    # selfcheck: an infinite obs error leaves the members unchanged in the EnKF (K = 0)
    X = np.concatenate([F[v][0] for v in V], 1); yi = np.array([y[v][0, 0] for v in V])
    assert np.allclose(enkf_update(X, OBS, yi, (1e9,) * 3, np.random.default_rng(0)), X, atol=1e-6, equal_nan=True)
    print(f"\nselfcheck ok. DEV {len(c)} cases, {c.station.nunique()} stations, {m.sum()} inversion")
    E0 = run(F, y, lambda X, yi, g: enkf_update(X, OBS, yi, R, g, loc=tp))
    E1 = run(F, y, lambda X, yi, g: gmf(X, yi, R, beta, g, tp))
    for nm, E in (("V2 (no update)", F), ("EnKF", E0), (f"EnGMF b {beta:.2f}", E1)):
        print(f"  {nm:16s} inversion T 0-1 km {band_crps(E, ys, 'T', '0-1 km', m):.4f}   "
              + " ".join(f"{v} 0-1 {band_crps(E, ys, v, '0-1 km'):.3f}" for v in V))
    rng = np.random.default_rng(5)
    d = np.nanmean(EG.crps(E1["T"], ys["T"])[:, BAND["0-1 km"]], 1) - np.nanmean(EG.crps(E0["T"], ys["T"])[:, BAND["0-1 km"]], 1)
    mi, lo, hi = EG.boot(d[m], st[m], rng, 1000)
    ref = band_crps(E0, ys, "T", "0-1 km", m)
    print(f"\ninversion-case T 0-1 km EnGMF - EnKF: {100 * mi / ref:+.2f} % (CI {100 * lo / ref:+.2f} .. {100 * hi / ref:+.2f})")
    better, worse = L.compare(E0, E1, ys, st, f"EnGMF beta {beta:.2f} vs EnKF, all cases")
    ok = hi < 0 and not worse
    print(f"\nRULE {'PASS' if ok else 'FAIL'}: inversion T 0-1 km CI {'< 0' if hi < 0 else 'includes / above 0'}; cells worse: {worse}")
    np.savez(f"data/kit/v3/v3_14_params{TAG}.npz", beta=beta, lz=lz, r=np.asarray(R))


if __name__ == "__main__":
    main()
