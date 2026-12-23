"""V3 s1.36: kNNDM 5-fold spatial folds over the training IGRA stations (P-07 rows and the Grace fold array).

    PYTHONPATH=. python scripts/global/build_knndm_folds.py --tag s1_36 [--k 5] [--pred-n 20000] [--seed 0]
    PYTHONPATH=. python scripts/global/build_knndm_folds.py --test

Training points: the store IGRA stations minus holdout ids and locked radii (add_i8b_loo_clim.bank_stations), only
those with a height file. Prediction points: a Fibonacci sphere of pred_n points kept on land (lsm > 0.5: launch
sites); --pred offnet keeps only land points more than --offnet-km (150) from every station, the off-network sites
of P-07. Folds come from
tempest.scoring.spatial.knndm (Linnenbrink 2024). Check: Wasserstein W of the CV nearest-neighbour distances vs the
prediction-to-training distances must be below random k-fold's W, and the quantiles are printed side by side.
Output (never overwritten): data/kit/v3/folds/knndm_<tag>.npz (sid, lat, lon, fold, w, w_rand, quantiles).
"""
import argparse
import importlib.util
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from tempest.scoring.spatial import R_KM, _nnd_cv, knndm, xyz  # noqa: E402

OUT = os.path.join(ROOT, "data", "kit", "v3", "folds")
Q = (0.1, 0.25, 0.5, 0.75, 0.9, 0.99)


def fib(n):
    i = np.arange(n) + 0.5
    return np.rad2deg(np.arcsin(1 - 2 * i / n)), (np.rad2deg(np.pi * (1 + 5 ** 0.5) * i) + 180) % 360 - 180


def chord_km(c):
    return 2 * R_KM * np.arcsin(np.minimum(c / 2, 1.0))


def check(lat, lon, plat, plon, fold):
    """-> (cv nnd quantiles km, prediction nnd quantiles km)."""
    from scipy.spatial import cKDTree
    Xt = xyz(lat, lon)
    tgt = chord_km(cKDTree(Xt).query(xyz(plat, plon))[0])
    cv = chord_km(_nnd_cv(Xt, fold))
    return np.quantile(cv, Q), np.quantile(tgt, Q)


def selftest():
    # clustered training network (3 dense clusters), predictions spread uniformly: kNNDM must beat random k-fold.
    rng = np.random.default_rng(0)
    c = np.array([[45, -100], [50, 10], [35, 110]])
    lat = np.concatenate([rng.normal(a, 3, 80) for a, _ in c])
    lon = np.concatenate([rng.normal(b, 4, 80) for _, b in c])
    plat, plon = fib(3000)
    f, w, wr = knndm(lat, lon, plat, plon, k=5, seed=0)
    assert set(np.unique(f)) == set(range(5)) and w < wr, (w, wr)
    qcv, qp = check(lat, lon, plat, plon, f)
    assert np.all(np.diff(qcv) >= 0) and qp[2] > 1000          # prediction points sit far from the 3 clusters
    assert abs(chord_km(np.array([2.0]))[0] - np.pi * R_KM) < 1e-6
    print("build_knndm_folds selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--pred-n", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--pred", choices=["land", "offnet"], default="land",
                    help="offnet: land points more than --offnet-km from every training station (P-07's off-network sites)")
    ap.add_argument("--offnet-km", type=float, default=150.0)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        return selftest()
    if not a.tag:
        raise SystemExit("--tag needed")
    out = os.path.join(OUT, f"knndm_{a.tag}.npz")
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: use a new tag")
    spec = importlib.util.spec_from_file_location("i8", os.path.join(os.path.dirname(__file__), "add_i8b_loo_clim.py"))
    i8 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(i8)
    sid, lat, lon = i8.bank_stations()
    ok = np.array([os.path.exists(os.path.join(ROOT, "data", "igra_heights", s + ".npz")) for s in sid])
    sid, lat, lon = sid[ok], lat[ok], lon[ok]
    from tempest.geo.statics import statics
    plat, plon = fib(a.pred_n)
    land = statics(plat, plon)["lsm"] > 0.5
    plat, plon = plat[land], plon[land]
    if a.pred == "offnet":
        from scipy.spatial import cKDTree
        far = chord_km(cKDTree(xyz(lat, lon)).query(xyz(plat, plon))[0]) > a.offnet_km
        plat, plon = plat[far], plon[far]
    fold, w, wr = knndm(lat, lon, plat, plon, k=a.k, seed=a.seed)
    qcv, qp = check(lat, lon, plat, plon, fold)
    qr = check(lat, lon, plat, plon, np.random.default_rng(a.seed).integers(0, a.k, len(lat)))[0]
    os.makedirs(OUT, exist_ok=True)
    np.savez(out, sid=sid, lat=lat, lon=lon, fold=fold.astype(np.int8), w=w, w_rand=wr, q=np.array(Q),
             q_cv=qcv, q_pred=qp, q_rand=qr, pred_n=len(plat), pred=a.pred, offnet_km=a.offnet_km)
    print(f"{len(sid)} stations, {len(plat)} {a.pred} prediction points, k={a.k}; fold sizes {np.bincount(fold).tolist()}")
    print(f"W kNNDM {w:.5f} vs random k-fold {wr:.5f} ({'better' if w < wr else 'NOT better'})")
    print("quantile   " + " ".join(f"{q:>6}" for q in Q))
    for name, v in (("pred->train", qp), ("kNNDM CV", qcv), ("random CV", qr)):
        print(f"{name:11s}" + " ".join(f"{x:6.0f}" for x in v) + " km")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
