"""V3 E10 (0pw): vertical wind w (m/s, up positive) on the 44 heights for every row of a global build.

    python scripts/global/add_w_sidecar.py [--data data/train/rebuild_g4v3_1M_vfad.npz] [--out ..._w.npz] [--test]

Each row's store point and hour come from the build's own row_point / row_time sidecar (exact, no replay); omega
(Pa/s, 13 levels) comes from the global extra store (data/raw/era5_global_extra, same points and hours). The row's
own target (T, RH, sp, t2m, rh2m) gives p and rho at each height via profiles.thermo, and build_wdata.omega_to_w
does the same omega -> w physics as the V2 side head data (w = -omega / (rho g), omega = 0 at the ground).
Output npz (new file, never overwrites): w (N, 44) float32 aligned with the build rows (NaN = no w for that row),
plus base_npz and heights. Opt-in: nothing reads it unless an E10 arm asks for it.
"""
import argparse
import os
import sys

import numpy as np

from tempest.generator.build_wdata import omega_to_w
from tempest.generator.train import load_npz
from tempest.geo import global_store as gs
from tempest.profiles import thermo
from tempest.profiles.to_heights import HEIGHTS, PROFILE

NH = len(HEIGHTS)


def month_w(name, store=gs.EXTRA):
    """Store month -> (valid_time (D,), levels Pa ascending (13,), omega (D, 13, P) Pa/s in that level order)."""
    m = gs.extra(name, store=store)
    lv = np.asarray(m["pressure_level"], np.float64) * 100.0
    order = np.argsort(lv)
    return np.asarray(m["valid_time"]).astype("datetime64[h]"), lv[order], np.asarray(m["w"], np.float64)[:, order]


def rows_w(target_phys, omega, levels, elev):
    """Physical targets (n, 179), omega (n, 13) at ascending levels, elevation (n,) -> w (n, 44), NaN where unusable."""
    iT, iR = PROFILE.index("T") * NH, PROFILE.index("RH") * NH
    x = np.asarray(target_phys, np.float64)
    T, RH = x[:, iT:iT + NH], x[:, iR:iR + NH]
    t2m, sp, rh2m = x[:, 4 * NH], x[:, 4 * NH + 1], x[:, 4 * NH + 2]
    out = np.full((len(x), NH), np.nan, np.float32)
    ok = np.isfinite(T).all(1) & np.isfinite(RH).all(1) & np.isfinite(sp) & np.isfinite(omega).all(1)
    if ok.any():
        th = thermo.column(HEIGHTS, T[ok], RH[ok], sp[ok], t_sfc=t2m[ok], rh_sfc=rh2m[ok], z_sfc=elev[ok])
        out[ok] = omega_to_w(omega[ok], levels, sp[ok], th["p"], th["rho"]).astype(np.float32)
    return out


def _selftest():
    lv = np.array([5000., 10000., 20000., 50000., 85000., 100000.])
    n = 3
    T = np.tile(np.linspace(290, 220, NH), (n, 1))
    RH = np.full((n, NH), 50.0)
    sfc = np.tile([[292.0, 98000.0, 60.0]], (n, 1))
    tgt = np.concatenate([np.zeros((n, 2 * NH)), T, RH, sfc], 1)
    om = np.zeros((n, len(lv)))
    om[0] = -1.0                       # rising air everywhere -> w > 0 aloft
    om[1] = 1.0                        # sinking -> w < 0
    om[2, 0] = np.nan                  # unusable row -> NaN
    w = rows_w(tgt, om, lv, np.zeros(n))
    assert (w[0, 1:] > 0).all() and (w[1, 1:] < 0).all() and np.isnan(w[2]).all(), w[:, :3]
    assert abs(w[0, -1] + w[1, -1]) < 1e-6                         # sign symmetric
    rho_top = 1.0 / (9.80665 * w[0, -1])                           # w = 1 / (rho g) -> plausible rho at 18 km
    assert 0.05 < rho_top < 0.3, rho_top
    print("selftest ok", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="data/train/rebuild_g4v3_1M_vfad.npz")
    ap.add_argument("--out", default=None, help="default: <data>_w.npz")
    ap.add_argument("--store", default=gs.EXTRA)
    ap.add_argument("--test", action="store_true", help="selftest + the first month only, no file written")
    a = ap.parse_args()
    _selftest()
    out_path = a.out or a.data[:-4] + "_w.npz"
    if os.path.exists(out_path) and not a.test:
        sys.exit(f"{out_path} exists: pick a new --out (never overwrite)")
    d = load_npz(a.data)                       # activates the build's humidity target (dpd) for to_physical
    from tempest.generator.features import FEATURES
    from tempest.generator.sample import to_physical
    rp = np.asarray(d["row_point"], np.int64)
    rt = np.asarray(d["row_time"]).astype("datetime64[h]")
    elev = np.asarray(d["cond"][:, FEATURES.index("elev_grid")], np.float64)
    N = len(rp)
    w = np.full((N, NH), np.nan, np.float32)
    mon = rt.astype("datetime64[M]")
    months = np.unique(mon)
    miss = 0
    for k, m in enumerate(months):
        rows = np.nonzero(mon == m)[0]
        name = str(m)
        if not os.path.exists(os.path.join(a.store, f"{name}.npz")):
            miss += len(rows)
            continue
        vt, lv, om = month_w(name, a.store)
        ti = np.searchsorted(vt, rt[rows])
        hit = (ti < len(vt)) & (vt[np.minimum(ti, len(vt) - 1)] == rt[rows])
        miss += int((~hit).sum())
        rows, ti = rows[hit], ti[hit]
        if len(rows):
            omr = om[ti, :, rp[rows]]                                  # (n, 13)
            w[rows] = rows_w(to_physical(np.asarray(d["target"][rows])), omr, lv, elev[rows])
        if k % 24 == 0 or a.test:
            fin = np.isfinite(w[rows]).all(1).mean() if len(rows) else 0
            print(f"{name}: {len(rows):,} rows, {fin:.1%} finite, |w| p99 {np.nanpercentile(np.abs(w[rows]), 99) if len(rows) else 0:.3f} m/s", flush=True)
        if a.test:
            print("test ok (first month only, nothing written)")
            return
    good = np.isfinite(w).all(1)
    print(f"rows {N:,}: {good.mean():.2%} with w, {miss:,} without a store hour", flush=True)
    for z0, z1 in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)):
        b = (HEIGHTS >= z0) & (HEIGHTS < z1)
        print(f"  {z0/1000:g}-{z1/1000:g} km: w sd {np.nanstd(w[:, b]):.4f} m/s, |w| p99 {np.nanpercentile(np.abs(w[:, b]), 99):.4f}", flush=True)
    tmp = out_path[:-4] + ".part.npz"
    np.savez(tmp, w=w, base_npz=np.array(a.data), heights=HEIGHTS.astype(np.float32))
    os.replace(tmp, out_path)
    print(f"wrote {out_path}: {w.shape}", flush=True)


if __name__ == "__main__":
    main()
