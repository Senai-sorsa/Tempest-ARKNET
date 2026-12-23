"""H5f: RH-only mix of model and station-clim draws below 5 km, on the rebuild bench (no sampling, no training).

    python scripts/global/h5f_rh_mix.py rh_t59p_uvrh

Per case and height, the mixed ensemble = the first (M - k) model members + the first k clim members (k = round(w * M)),
so the mix is an exact w-mixture of the two draw sets. One weight per band (0-1, 1-5 km) is picked on 2022 (fit) and
reported on 2023 (select), the rebuild_exp E-series split; 2024 is never read (dev_truth_rh.npz holds NaN there).
Gate (MASTER_PLAN H5f): RH 0-1 and 1-5 km CRPS on 2023 <= clim. Writes nothing.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]

WEIGHTS = np.round(np.arange(0, 1.01, 0.1), 1)
BANDS = [(0, 1000), (1000, 5000)]


def mix(xm, xc, w):
    """(n, M, ...) model and clim draws -> (n, M, ...) mixture with round(w * M) clim members."""
    k = int(round(w * xm.shape[1]))
    return np.concatenate([xm[:, :xm.shape[1] - k], xc[:, :k]], 1)


def main(argv=None):
    import earthgram_global as EG
    import rebuild_bench as RB
    import rebuild_rh as RR
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arm")
    a = ap.parse_args(argv)
    c = pd.read_csv(RB.CASES)
    y = np.load(RR.TRUTH)["RH"].astype(float)
    xm = np.load(os.path.join(RB.OUT, a.arm + ".npz"))["RH"].astype(float)
    xc = np.load(RR.CLIM)["RH"].astype(float)
    assert xm.shape == xc.shape, (xm.shape, xc.shape)
    H = EG.heights()
    yr = c.year.to_numpy()
    print(f"H5f {a.arm}: RH mix with station clim, weight = clim share; fit 2022, check 2023 (CRPS, %)")
    for lo, hi in BANDS:
        ks = np.flatnonzero((H >= lo) & (H < hi))
        rows = np.flatnonzero(np.isin(yr, [2022, 2023]))
        cr = {}                                                  # weight -> (n_rows, n_heights) CRPS
        for w in WEIGHTS:
            X = mix(xm[rows][:, :, ks], xc[rows][:, :, ks], w)
            cr[w] = np.array([[RR.crps_nan(X[i, :, j], y[r, k]) for j, k in enumerate(ks)] for i, r in enumerate(rows)])
        ok = np.all([np.isfinite(v) for v in cr.values()], 0)    # same cells for every weight
        f, s = ok & (yr[rows] == 2022)[:, None], ok & (yr[rows] == 2023)[:, None]
        fit = {w: v[f].mean() for w, v in cr.items()}
        best = min(fit, key=fit.get)
        sel = {w: v[s].mean() for w, v in cr.items()}
        print(f"  {lo // 1000}-{hi // 1000} km: 2022 " + " ".join(f"{w:.1f}:{v:.3f}" for w, v in fit.items()))
        print(f"           2023 model {sel[0.0]:.3f}  clim {sel[1.0]:.3f}  mix w={best:.1f} (fit on 2022) {sel[best]:.3f}"
              f" ({100 * (sel[best] / sel[1.0] - 1):+.1f}% vs clim, {100 * (sel[best] / sel[0.0] - 1):+.1f}% vs model)"
              f" -> {'PASS' if sel[best] <= sel[1.0] else 'FAIL'}")


if __name__ == "__main__":
    _m, _c = np.zeros((2, 10, 3)), np.ones((2, 10, 3))
    assert mix(_m, _c, 0.0).sum() == 0 and mix(_m, _c, 1.0).all() and mix(_m, _c, 0.3).sum() == 2 * 3 * 3
    main()
