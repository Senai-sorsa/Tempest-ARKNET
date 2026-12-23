"""CM1 (2026-12-09): mixture of model members and station-climatology members on the sonde bench (DP10m lesson on HRES Mode F:
two different-information members mix well when their skill is close; 0g8: Tempest/clim ~1.0 at u/v 0-2 km).
Model arm = S2 (s2_gx19b_i17c) + RV1 V3 (u+v per-band mean shrink, k refit on B5 <= 2021, as S3). Clim arm = the station's own
1991-2020 balloons (same month, launch hour +-2 h; B5 bank and DEV bank as in rv1_vshrink / rebuild_bench).
Mixture weight w on the model per var (u, v, T) x band (0-1/1-5/5-12/12-18 km), grid 0..1 step 0.05, fit on B5 (<= 2021),
judged on DEV 2022-23 vs the model arm alone (w = 1), station-block CI. Exact fair mixture CRPS:
CRPS = w a_X + (1-w) a_C - 0.5 [w^2 b_XX + (1-w)^2 b_CC + 2 w (1-w) b_XC], b_XX / b_CC fair (/ m(m-1)), NaN members ignored.
Rule (set before, MASTER_PLAN 0i5): PASS if >= 2 of the u/v/T 0-1 km cells are >= 0.5 pt better with CI < 0 and no var x band cell
is > 0.3 pt worse with CI > 0. Read-only; CPU. Env CM1_MODEL (default s2_gx19b_i17c).
CM1b (opt-in CM1_FITYEARS=2021): fit w (and V3 k) on B5 2021 cases only; the 2019-20 cases can sit in their own 1991-2020 clim bank,
which flatters the clim arm in the fit (CM1 picked w = 0 at u/v 0-1 km). Default: all B5 years, as CM1."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import rebuild_bench as RB
import rv1_vshrink as R1
from tempest.profiles.to_heights import HEIGHTS
K = "data/kit/rebuild/"
MODEL = os.environ.get("CM1_MODEL", "s2_gx19b_i17c")
WG = np.round(np.arange(0, 1.0001, 0.05), 2)


def fair_self(E):   # (n, m, L) with NaN members -> fair mean |Ei - Ej| over i != j, (n, L); NaN if < 10 members
    e = np.sort(E, 1); m = np.isfinite(e).sum(1); i = np.arange(1, e.shape[1] + 1)[None, :, None]
    w = np.where(i <= m[:, None], 2 * i - m[:, None] - 1, 0)
    s = 2 * (w * np.nan_to_num(e)).sum(1)
    return np.where(m >= 10, s / np.maximum(m * (m - 1), 1), np.nan)


def terms(X, C, y, chunk=8):   # -> a_X, a_C, b_XX, b_CC, b_XC, each (n, L)
    aX = np.nanmean(np.abs(X - y[:, None]), 1); aC = np.nanmean(np.abs(C - y[:, None]), 1)
    bXC = np.empty_like(aX)
    for s in range(0, len(X), chunk):
        bXC[s:s + chunk] = np.nanmean(np.abs(X[s:s + chunk, :, None] - C[s:s + chunk, None]), (1, 2))
    return aX, aC, fair_self(X), fair_self(C), bXC


def mix(t, w):
    aX, aC, bXX, bCC, bXC = t
    return w * aX + (1 - w) * aC - 0.5 * (w * w * bXX + (1 - w) ** 2 * bCC + 2 * w * (1 - w) * bXC)


def selfcheck():
    r = np.random.default_rng(2); X = r.normal(size=(5, 40, 3)); C = r.normal(1, 2, size=(5, 30, 3)); y = r.normal(size=(5, 3))
    t = terms(X, C, y)
    assert np.allclose(mix(t, 1.0), R1.crps(X, y)) and np.allclose(mix(t, 0.0), R1.crps(C, y))
    # equal-size check: w = 0.5 mixture of two 30-member sets == fair CRPS of the pooled 60 up to the cross-pair weighting -> use brute force
    X2 = X[:, :30]; t2 = terms(X2, C, y); P = np.concatenate([X2, C], 1)
    brute = np.mean(np.abs(P - y[:, None]), 1) - 0.5 * (0.25 * t2[2] + 0.25 * t2[3] + 0.5 * t2[4])
    assert np.allclose(mix(t2, 0.5), brute)
    Cn = C.copy(); Cn[:, 20:] = np.nan; assert np.allclose(mix(terms(X, Cn, y), 0.0), R1.crps(C[:, :20], y))
    print("selfcheck ok")


def main():
    selfcheck()
    cb = pd.read_csv(K + "b5_cases.csv"); assert (cb.year <= 2021).all()
    zb = np.load(K + f"b5_{MODEL}.npz"); tb = np.load(K + "b5_truth.npz"); zc = np.load(K + "b5_clim.npz")
    assert list(zb["case"]) == cb.case.tolist() == list(tb["case"]) == list(zc["case"])
    fy = os.environ.get("CM1_FITYEARS")
    fr = cb.year.isin([int(x) for x in fy.split(",")]).to_numpy() if fy else np.ones(len(cb), bool)
    assert (cb.year[fr] <= 2021).all()
    zb, tb, zc = ({v: z[v][fr] for v in "uvT"} for z in (zb, tb, zc)); cb = cb[fr].reset_index(drop=True)
    c, y, _, cl = RB.load(); m = RB.load_model(MODEL, c); dev = c.year.isin([2022, 2023]).to_numpy()
    assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c[dev].station.to_numpy()
    print(f"CM1 {MODEL}: B5 fit cases {len(cb)} (<= 2021), DEV cases {dev.sum()}, stations {len(np.unique(st))}")
    win, bad, out = 0, 0, []
    for v in "uvT":
        Xb, yb, Cb = zb[v].astype(float), tb[v].astype(float), zc[v].astype(float)
        Xd, yd, Cd = m[v][dev].astype(float), y[v][dev].astype(float), cl[v][dev].astype(float)
        cmb = np.nanmean(Cb, 1); cmd = np.nanmean(Cd, 1)
        cmb = np.where(np.isfinite(cmb), cmb, np.nanmean(Xb, 1)); cmd = np.where(np.isfinite(cmd), cmd, np.nanmean(Xd, 1))
        if v in "uv":   # RV1 V3: k per band fit on B5 (as S3)
            kp = np.ones(len(HEIGHTS))
            for b in R1.BANDS:
                cols = R1.band_mask(b); kp[cols] = R1.fit_k(Xb, cmb, yb, cols)
            Xb, Xd = R1.shrink(Xb, cmb, kp), R1.shrink(Xd, cmd, kp)
        tB, tD = terms(Xb, Cb, yb), terms(Xd, Cd, yd)
        for b in R1.BANDS:
            cols = R1.band_mask(b)
            sc = [np.nanmean(mix(tB, w)[:, cols]) for w in WG]; w = WG[int(np.nanargmin(sc))]
            a, a0 = np.nanmean(mix(tD, w)[:, cols], 1), np.nanmean(mix(tD, 1.0)[:, cols], 1)
            g = np.isfinite(a) & np.isfinite(a0)
            e = 100 * (a[g].mean() / a0[g].mean() - 1); lo, hi = R1.block_ci(a[g], a0[g], st[g])
            out.append(f"{v}{b} w{w:.2f} {e:+.2f}[{lo:+.2f},{hi:+.2f}] n{g.sum()}")
            win += b == "0-1" and e <= -0.5 and hi < 0
            bad += e > 0.3 and lo > 0
    print("CM1 % CRPS vs model arm (S2 + RV1 V3), DEV 2022-23: " + "  ".join(out))
    print(f"u/v/T 0-1 km cells >= 0.5 pt better with CI < 0: {win}/3; cells > 0.3 pt worse with CI > 0: {bad}  RULE {'PASS' if win >= 2 and bad == 0 else 'FAIL'}")


if __name__ == "__main__":
    main()
