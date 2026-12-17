"""V3 F1a spread calibration (0qk): fit a per-variable, per-level scale k on the net sd so the Gaussian CRPS is lowest
on fit-year columns (<= 2021 only) against the MERRA-2 truth the net was trained toward. Writes k (3, 21) to a new JSON;
f1a_mls_judge.py --sd-scale <json> then rescores MLS DEV with sd * k (opt-in; the model file and its default sd are
unchanged).

    PYTHONPATH=. python scripts/global/f1a_calib.py --test
    PYTHONPATH=. python scripts/global/f1a_calib.py --pt models/global/f1a/f1a_s23_d.pt --years 2020 2021 \
        --out data/kit/v3/f1a/f1a_s23_d_sdk_2021.json
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("f1a_train", os.path.join(HERE, "f1a_train.py"))
T = importlib.util.module_from_spec(_s)
_s.loader.exec_module(T)

KGRID = np.round(np.arange(0.40, 3.001, 0.02), 2)


def fit_k(mu, sd, y, grid=KGRID):
    """mu, sd, y (n, 3, L) -> k (3, L): the grid value with the lowest mean CRPS per output (NaN y masked; k = 1 if empty)."""
    k = np.ones(mu.shape[1:])
    for v in range(mu.shape[1]):
        for j in range(mu.shape[2]):
            ok = np.isfinite(y[:, v, j]) & np.isfinite(mu[:, v, j])
            if ok.sum() < 50:
                continue
            m, s, t = mu[ok, v, j], sd[ok, v, j], y[ok, v, j]
            c = [np.mean(T.crps_gauss(m, s * g, t)) for g in grid]
            k[v, j] = grid[int(np.argmin(c))]
    return k


def spread_skill(mu, sd, y):
    """per variable and band: mean sd / RMSE."""
    zo = T.Z[T.OUT_K]
    out = {}
    for v, nm in enumerate(T.NAMES):
        out[nm] = {}
        for lo, hi in T.BANDS:
            b = (zo >= lo) & (zo <= hi)
            e, s = (mu[:, v, b] - y[:, v, b]), sd[:, v, b]
            ok = np.isfinite(e)
            out[nm][f"{lo / 1e3:.0f}-{hi / 1e3:.0f}"] = float(s[ok].mean() / np.sqrt((e[ok] ** 2).mean()))
    return out


def selftest():
    rng = np.random.default_rng(0)
    n, L = 4000, 21
    y = rng.normal(0, 2.0, (n, 3, L))
    mu = np.zeros_like(y)
    sd = np.full_like(y, 1.0)                     # under-dispersed by 2x
    k = fit_k(mu, sd, y)
    assert np.all(np.abs(k - 2.0) <= 0.12), k.min()
    y[:10, 0, 0] = np.nan
    assert np.isfinite(fit_k(mu, sd, y)).all()
    ss = spread_skill(mu, sd * k, y)
    assert abs(ss["T"]["36-50"] - 1.0) < 0.08
    print("f1a_calib selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pt")
    ap.add_argument("--years", nargs=2, type=int, default=[2020, 2021])
    ap.add_argument("--cache", default="data/kit/v3/f1a/cache")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        return
    if a.years[1] > 2021:
        sys.exit("calibration years must be <= 2021")
    if not a.pt or not a.out or os.path.exists(a.out):
        sys.exit("give --pt and a new --out")
    d, yrs = T.load(a.cache, a.years)
    rx, mu, sd = T.predict(a.pt, d, a.threads)
    y = d["X"][:, :3, T.OUT_K]
    k = fit_k(mu, sd, y)
    res = {"pt": a.pt, "years": yrs, "n": int(len(y)), "k": k.tolist(),
           "ss_raw": spread_skill(mu, sd, y), "ss_cal": spread_skill(mu, sd * k, y),
           "crps_raw": T.report(mu, sd, y), "crps_cal": T.report(mu, sd * k, y)}
    for v, nm in enumerate(T.NAMES):
        print(nm, "k", " ".join(f"{x:.2f}" for x in k[v]), flush=True)
    print("ss raw", res["ss_raw"]); print("ss cal", res["ss_cal"])
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
