"""Gap 11 (FINAL_INVESTIGATION): fit the shipped rh_spread factor on <= 2021 (b5 2019-21), confirm once on DEV 2022-23.

Rule (set before the scan, 2026-12-12):
  f* = argmin over F of the mean RH CRPS 0-5 km on b5 2019-21 (shipped bundle members, rh_b5_bundle.npz).
  Flip the default rh_spread to f* only if, on DEV 2022-23 (rh_dev_model.npz = shipped bundle), the 0-5 km RH CRPS at f*
  is lower than at f = 1 with a case-bootstrap 95 % CI below 0, and no band (0-1, 1-5, 5-12, 12-18 km) is > 0.3 % worse.
  Otherwise the default stays 1.0 (no scaling).
Scaling = rh_spread_members (member deviations about the member mean below 5 km, clipped to 0..100) at the bench heights.

  python data/kit/rebuild/fi/rh_spread_fit.py [--b5 rh_b5_bundle] [--dev rh_dev_model]
"""
import argparse, os, sys
import numpy as np, pandas as pd

sys.path.insert(0, "scripts/global")
import rebuild_rh as RR
import rebuild_bench as RB
import earthgram_global as EG

F = np.round(np.arange(1.0, 1.61, 0.05), 2)


def scale(X, f, H, top=5000.0):
    """X (cases, M, K) RH members -> deviations about the member mean scaled by f at H < top, clipped 0..100."""
    Y = np.array(X, float, copy=True)
    k = H < top
    m = np.nanmean(Y[:, :, k], 1, keepdims=True)
    Y[:, :, k] = np.clip(m + f * (Y[:, :, k] - m), 0.0, 100.0)
    return Y


def crps_cells(X, y, rows, H):
    out = np.full(y.shape, np.nan)
    for i in rows:
        for k in range(len(H)):
            out[i, k] = RR.crps_nan(X[i, :, k], y[i, k])
    return out


def band_means(cr, H):
    return [np.nanmean(cr[:, (H >= lo) & (H < hi)]) for lo, hi in RR.BANDS]


def case_mean(cr, H, lo=0, hi=5000):
    return np.nanmean(cr[:, (H >= lo) & (H < hi)], 1)


def load(tag, name):
    fc, ftr, yrs = RR.tag_set(tag)
    c = pd.read_csv(fc)
    z = np.load(os.path.join(RB.OUT, name + ".npz"))
    assert list(z["case"]) == c.case.tolist(), f"{name}: other cases"
    rows = np.flatnonzero(c.year.isin(list(yrs)).to_numpy())
    assert not c.year.iloc[rows].isin([2024, 2025, 2026]).any()
    return z["RH"].astype(float), np.load(ftr)["RH"].astype(float), rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b5", default="rh_b5_bundle")
    ap.add_argument("--dev", default="rh_dev_model")
    a = ap.parse_args()
    H = EG.heights()
    X, y, rows = load("b5", a.b5)
    print(f"b5 2019-21: {len(rows)} cases; RH CRPS per band at f (0-5 km mean decides)")
    best = None
    for f in F:
        cr = crps_cells(scale(X, f, H), y, rows, H)
        s = np.nanmean(cr[:, H < 5000])
        print(f"  f {f:.2f}  0-5 km {s:.4f}  bands " + "  ".join(f"{v:6.3f}" for v in band_means(cr, H)))
        if best is None or s < best[1]:
            best = (f, s)
    f = best[0]
    print(f"f* = {f:.2f} (b5 0-5 km CRPS {best[1]:.4f})")
    Xd, yd, rd = load("dev", a.dev)
    c1, cf = crps_cells(Xd, yd, rd, H), crps_cells(scale(Xd, f, H), yd, rd, H)
    b1, bf = band_means(c1, H), band_means(cf, H)
    d = (case_mean(cf, H) - case_mean(c1, H))[rd]
    ok = np.isfinite(d); d = d[ok]
    base = np.nanmean(case_mean(c1, H)[rd][ok])
    g = np.random.default_rng(0)
    bs = np.array([d[g.integers(0, len(d), len(d))].mean() for _ in range(2000)]) / base * 100
    lo, hi = np.percentile(bs, [2.5, 97.5])
    worse = [100 * (q / p - 1) for p, q in zip(b1, bf)]
    print(f"DEV 2022-23 ({len(d)} cases): 0-5 km {100 * d.mean() / base:+.2f} % [{lo:+.2f}, {hi:+.2f}]; bands % "
          + "  ".join(f"{w:+.2f}" for w in worse))
    ok = f != 1.0 and hi < 0 and max(worse) <= 0.3
    print(f"VERDICT: {'FLIP default rh_spread to %.2f' % f if ok else 'KEEP default 1.0'}")


def _selfcheck():
    H = np.array([100.0, 3000.0, 6000.0])
    X = np.array([[[10.0, 50.0, 50.0], [30.0, 70.0, 90.0]]])
    Y = scale(X, 2.0, H)
    assert np.allclose(Y[0, :, 0], [0.0, 40.0]) and np.allclose(Y[0, :, 1], [40.0, 80.0]) and np.allclose(Y[0, :, 2], X[0, :, 2])
    assert np.array_equal(scale(X, 1.0, H), X)


if __name__ == "__main__":
    _selfcheck()
    main()
