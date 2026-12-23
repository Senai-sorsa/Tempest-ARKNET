"""V3 s1.32 (P-08): can the BL climatology table (data/kit/v3/bl/d22_clim_v1.npz, blh_med 7471 points x 12 months x 24 h,
FIT 2012-2021 medians) be shipped as a low-rank SVD of log10(BLH)?

Rule (set before): rank 24 reaches RMSE <= 0.013 log10 against the stored table, and the 0s6 lookup parity holds to
0.5 m (600 / 600), or the deviation is listed. Variants: global rank 24-128 over (point, month x hour), a diurnal basis
over (point x month, hour), and plain fp16 storage. Reads only the FIT table; no DEV / 2024+ data.

    PYTHONPATH=. python scripts/global/blh_svd_s1_32.py [--table data/kit/v3/bl/d22_clim_v1.npz]
"""
import argparse

import numpy as np


def low_rank(X, r):
    m = X.mean(0)
    U, S, Vt = np.linalg.svd(X - m, full_matrices=False)
    return (U[:, :r] * S[:r]) @ Vt[:r] + m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", default="data/kit/v3/bl/d22_clim_v1.npz")
    a = ap.parse_args()
    with np.load(a.table) as z:
        b = z["blh_med"].astype(float)
        assert int(z["fit"][1]) <= 2021, z["fit"]
    N = len(b)
    L = np.log10(b)
    raw = N * 288 * 4

    def ev(R, name, nbytes):
        e = R - L
        d = np.abs(10 ** R - b)
        print(f"{name:22s} rmse_log10 {np.sqrt((e ** 2).mean()):.4f}  cells>0.5m {np.mean(d > 0.5):6.1%}  p99 {np.percentile(d, 99):7.1f} m"
              f"  max {d.max():7.1f} m  {nbytes / 2**20:5.2f} MB ({nbytes / raw:.2f} of f32 blh)", flush=True)

    for r in (24, 48, 64, 96, 128):
        ev(low_rank(L.reshape(N, -1), r).reshape(N, 12, 24), f"global rank {r}", (N * r + r * 288 + 288) * 4)
    for r in (6, 8, 12):
        ev(low_rank(L.reshape(N * 12, 24), r).reshape(N, 12, 24), f"diurnal rank {r}", (N * 12 * r + r * 24 + 24) * 4)
    ev(np.log10(b.astype(np.float16).astype(float)), "fp16 blh", N * 288 * 2)


if __name__ == "__main__":
    main()
