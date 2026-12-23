"""VD1 (2026-12-09): premise test for a model-side v 0-1 km input, after VS1 closed (0ij). Question: is the S2 + RV1 V3 v 0-1 km gap
a spread (dispersion) problem rather than a station-climate shape problem? Diagnostic: spread-skill ratio (ensemble SD / error of the
mean, member-count corrected) below 1 km on B5 2021 and DEV 2022-23, plus one spread scale k (members stretched about the ensemble mean,
v < 1 km only) fit on B5 2021 (grid 0.6-1.6) and applied to DEV.
Rule (set before, MASTER_PLAN 0ik): premise PASS if the DEV gain is >= 0.3 pt fair CRPS with station-block CI < 0 AND the B5 2021 and
DEV spread-skill ratios sit on the same side of 1 by >= 5 % (persistent dispersion error). PASS -> queue a model-side near-ground
variance input/loss term; FAIL -> dispersion is not the v 0-1 km gap. Read-only, CPU; no 2024-26 data."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rv1_vshrink as R1
from vs1_station_route import crps_low, LOW, H, K, MODEL
GRID = np.round(np.arange(0.6, 1.61, 0.05), 2)


def stretch(X, k):
    """members about the ensemble mean, v < 1 km only."""
    out = X.copy(); mu = np.nanmean(X[:, :, LOW], 1, keepdims=True)
    out[:, :, LOW] = mu + k * (X[:, :, LOW] - mu)
    return out


def ssr(X, y):
    """spread / root-mean-square error of the mean below 1 km, with the (M+1)/M correction."""
    M = np.isfinite(X).any(2).sum(1).mean()
    mu = np.nanmean(X[:, :, LOW], 1); sd = np.nanvar(X[:, :, LOW], 1, ddof=1)
    e = (mu - y[:, LOW]) ** 2; k = np.isfinite(e) & np.isfinite(sd)
    return np.sqrt(np.mean(sd[k]) * (M + 1) / M) / np.sqrt(np.mean(e[k]))


def selfcheck():
    r = np.random.default_rng(0); n, M, L = 4000, 50, len(H)
    y = r.normal(size=(n, L)); X = r.normal(size=(n, M, L))     # calibrated -> ssr ~ 1
    assert abs(ssr(X, y) - 1) < 0.05, ssr(X, y)
    assert np.allclose(stretch(X, 1.0), X)
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    cb = pd.read_csv(K + "b5_cases.csv"); fr = (cb.year == 2021).to_numpy(); assert (cb.year[fr] <= 2021).all()
    zb, tb, zc = (np.load(K + f) for f in (f"b5_{MODEL}.npz", "b5_truth.npz", "b5_clim.npz"))
    m = RB.load_model(MODEL, c)
    Xb, yb, Cb = zb["v"][fr].astype(float), tb["v"][fr].astype(float), zc["v"][fr].astype(float)
    Xd = m["v"].astype(float)
    cmb = np.nanmean(Cb, 1); cmb = np.where(np.isfinite(cmb), cmb, np.nanmean(Xb, 1))
    cmd = np.nanmean(cl["v"], 1); cmd = np.where(np.isfinite(cmd), cmd, np.nanmean(Xd, 1))
    kp = np.ones(len(H))
    for b in R1.BANDS:
        cols = R1.band_mask(b); kp[cols] = R1.fit_k(Xb, cmb, yb, cols)
    Xb, Xd = R1.shrink(Xb, cmb, kp), R1.shrink(Xd, cmd, kp)
    Xd, yd, std = Xd[dev], y["v"][dev].astype(float), c.station.to_numpy()[dev]
    rb, rd = ssr(Xb, yb), ssr(Xd, yd)
    sc = [np.nanmean(crps_low(stretch(Xb, k), yb)) for k in GRID]; kf = GRID[int(np.argmin(sc))]
    sdv = [np.nanmean(crps_low(stretch(Xd, k), yd)) for k in GRID]
    sm, sk = crps_low(Xd, yd), crps_low(stretch(Xd, kf), yd)
    d, lo, hi = EG.boot(sk - sm, std, np.random.default_rng(3)); base = np.nanmean(sm)
    print(f"VD1 {MODEL} + V3: spread-skill v 0-1 km B5 2021 {rb:.3f}, DEV {rd:.3f}")
    print(f"k fit on B5 2021 {kf} (B5 curve min {min(sc):.3f} vs k=1 {sc[list(GRID).index(1.0)]:.3f}); DEV-best k {GRID[int(np.argmin(sdv))]} (diagnostic)")
    print(f"DEV v 0-1 km fair CRPS {base:.3f}; k-stretched vs model {100 * d / base:+.2f} % [{100 * lo / base:+.2f}, {100 * hi / base:+.2f}]")
    same = (rb - 1) * (rd - 1) > 0 and abs(rb - 1) >= 0.05 and abs(rd - 1) >= 0.05
    okr = 100 * d / base <= -0.3 and hi < 0 and same
    print(f"persistent dispersion error: {same}; RULE {'PASS' if okr else 'FAIL'}")


if __name__ == "__main__":
    main()
