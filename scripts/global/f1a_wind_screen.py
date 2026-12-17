"""0qw: screen - F1a U / V above 34 km vs the api upper wind layer (0q4 relax: clim + knot offset, e-fold 30 km), DEV 2022-23.

Cases: the 0qq MLS-collocated MERRA-2 cache (data/kit/v3/f1a/shift_mls_cache_2223.npz). Truth: MERRA-2 U / V at the F1a
output levels (geopotential 36-76 km). The inputs get the 0qq "mid" input shift (O3 from the fit <= 2021 D6 climatology,
vertically correlated T / U / V noise 2 K / 4 m/s on 18-34 km), the same shift for both arms (the layer's knot is the
shifted 34 km wind). Metrics: MAE of the mean (both arms) and the Gaussian CRPS of F1a; bands 36-46 / 46-56 / 56-66 / 66-76 km,
also split |lat| < 15 (the layer's equatorial fill) vs >= 15.

Rule (set before, V3_WORKPLAN 0qw): screen PASS = F1a mean MAE better than the layer in 36-70 km with bootstrap 95 % CI
upper < 0 for both U and V. MERRA-2 truth favours F1a (it was trained on MERRA-2), so PASS only opens step 2 (api opt-in and
an end-to-end judge on independent MLS balance winds); FAIL closes the line (winds stay on the layer).

    PYTHONPATH=. python scripts/global/f1a_wind_screen.py --out data/kit/v3/f1a/wind_screen_0qw.json
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
BANDS = ((36_000, 46_000), (46_000, 56_000), (56_000, 66_000), (66_000, 76_000))
EFOLD = 30_000.0


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def crps_gauss(mu, sd, y):
    from scipy.stats import norm
    z = (y - mu) / sd
    return sd * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))


def layer(f, zk, knot, zg, efold=EFOLD):
    """api 0q4 relax: clim(z) + (knot - clim(zk)) * exp(-(z - zk) / efold); knot (2,) u, v -> (2, L)."""
    cu, cv = f(np.array([zk]))
    hu, hv = f(zg)
    keep = np.exp(-(zg - zk) / efold)
    return np.stack([hu + (knot[0] - cu[0]) * keep, hv + (knot[1] - cv[0]) * keep])


def boot(d, n=2000, seed=0):
    d = d[np.isfinite(d)]
    r = np.random.default_rng(seed)
    m = np.array([d[r.integers(0, len(d), len(d))].mean() for _ in range(n)])
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def selftest():
    f = lambda z: (np.full(np.size(z), 10.0), np.full(np.size(z), -5.0))
    zg = np.array([34_000.0, 64_000.0])
    L = layer(f, 34_000.0, np.array([20.0, 5.0]), zg)
    assert np.allclose(L[:, 0], [20.0, 5.0]) and np.allclose(L[:, 1], [10 + 10 * np.exp(-1), -5 + 10 * np.exp(-1)])
    c = crps_gauss(np.zeros(20000), np.ones(20000), np.random.default_rng(0).normal(0, 1, 20000)).mean()
    assert abs(c - 1 / np.sqrt(np.pi)) < 0.02, c


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--d6clim", default="data/kit/v3/d6/merra2_clim.npz")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        print("selftest ok")
        return
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    SJ = _mod("f1a_shift_judge")
    from tempest_arknet import api
    from tempest.output import upper_f1a as uf
    with np.load(a.cache) as z:
        c = {k: z[k] for k in z.files}
    assert int(c["year"].max()) <= 2023 and int(c["year"].min()) >= 2022, "DEV 2022-23 only"
    n = len(c["y"])
    X = c["X"].astype(np.float64).copy()
    truth = X[:, 1:3, uf.OUT_K].copy()                                   # MERRA-2 U, V at 36-76 km (n, 2, 21)
    X[:, 3, uf.IN_K] = SJ.o3_clim(a.d6clim, c)
    X[:, :3, uf.IN_K] += SJ.corr_noise(n, (2.0, 4.0), 7)                # 0qq "mid" input shift
    B = uf.load()
    d = {"X": X.astype(np.float32), "lat": c["lat"].astype(np.float32), "lon": (((c["lon"] + 180.0) % 360.0) - 180.0).astype(np.float32),
         "month": c["month"].astype(int), "doy": c["doy"].astype(np.float32), "hour": c["hour"].astype(np.float32)}
    _, mu, sd = uf.predict(B, d)
    mu, sd = mu[:, 1:3].astype(np.float64), sd[:, 1:3].astype(np.float64)
    zg = uf.geometric(uf.Z[uf.OUT_K])
    zk = float(uf.geometric(34_000.0))
    lay = np.full_like(mu, np.nan)
    for i in range(n):
        t = pd.Timestamp(f"{int(c['year'][i])}-01-01") + pd.Timedelta(days=float(c["doy"][i])) + pd.Timedelta(hours=float(c["hour"][i]))
        f, _ = api._upper_wind_clim(api.LaunchSite("s", float(c["lat"][i]), float(d["lon"][i]), 0.0), t)
        lay[i] = layer(f, zk, X[i, 1:3, uf.K34], zg)
    ae_f, ae_l = np.abs(mu - truth), np.abs(lay - truth)
    cr_f = crps_gauss(mu, sd, truth)
    zo = uf.Z[uf.OUT_K]
    b7 = (zo >= 36_000) & (zo <= 70_000)
    eq = np.abs(c["lat"]) < 15
    out = {"n": n, "efold": EFOLD, "vars": {}}
    verdict = True
    for j, v in enumerate(("U", "V")):
        dd = ae_f[:, j][:, b7].mean(1) - ae_l[:, j][:, b7].mean(1)
        m, lo, hi = boot(dd)
        verdict &= hi < 0
        rows = {}
        for name, sel in (("all", np.ones(n, bool)), ("eq", eq), ("ex", ~eq)):
            rows[name] = {f"{b[0] // 1000}-{b[1] // 1000}": {"mae_f1a": float(np.nanmean(ae_f[sel, j][:, (zo >= b[0]) & (zo <= b[1])])),
                                                           "mae_layer": float(np.nanmean(ae_l[sel, j][:, (zo >= b[0]) & (zo <= b[1])])),
                                                           "crps_f1a": float(np.nanmean(cr_f[sel, j][:, (zo >= b[0]) & (zo <= b[1])]))} for b in BANDS}
            rows[name]["n"] = int(sel.sum())
        out["vars"][v] = {"d_mae_36_70": [m, lo, hi], "mae_36_70": {"f1a": float(ae_f[:, j][:, b7].mean()), "layer": float(ae_l[:, j][:, b7].mean())},
                          "bands": rows}
        print(f"{v}: 36-70 km MAE f1a {ae_f[:, j][:, b7].mean():.2f} layer {ae_l[:, j][:, b7].mean():.2f} d {m:+.2f} [{lo:+.2f}, {hi:+.2f}] m/s", flush=True)
        for name in ("all", "eq", "ex"):
            print(f"   {name} (n {rows[name]['n']}): " + "  ".join(f"{b}: {r['mae_f1a']:.2f} vs {r['mae_layer']:.2f} (crps {r['crps_f1a']:.2f})"
                                                              for b, r in rows[name].items() if b != "n"), flush=True)
    out["verdict"] = "PASS" if verdict else "FAIL"
    print("0qw screen:", out["verdict"], flush=True)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
