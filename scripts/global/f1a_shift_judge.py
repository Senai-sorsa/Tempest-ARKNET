"""V3 0qq / F1a input-shift judge: does the upper net still beat relax and shipped when its inputs are what the api has?

F1a was trained on MERRA-2 analysis inputs (T / U / V and O3 at 18-34 km, ln p at 34 km). The api has none of these at run
time: 19-34 km T / U / V come from the balloon-trained extension draws and there is no O3 source. This judge reuses the MLS
DEV collocations (f1a_mls_judge.collect) and degrades the inputs:
  o3     O3 18-34 km -> the fit <= 2021 D6 MERRA-2 climatology (month, hour, nearest grid point)
  lo     o3 + T / U / V 18-34 km noise sd 1 K / 2 m/s
  mid    o3 + noise sd 2 K / 4 m/s                                  (the rule arm)
  hi     o3 + noise sd 3 K / 6 m/s
  warm   mid + T +1.5 K at every input level (the base model's known warm bias near 18 km)
Noise is vertically correlated (Gaussian correlation, length 6 km) and fixed per profile (seeded), so the 34 km knot of
relax and shipped moves with it: relax is recomputed from the degraded column, shipped = shipped + dknot exp(-dz / 10 km).

Rule (set before, V3_WORKPLAN 0qq): in arm mid the net must beat relax and shipped on MLS DEV 2022-23 36-70 km T CRPS with
paired-bootstrap CI < 0, else F1a needs an input-shift retrain (train on degraded inputs) before api wiring.

    PYTHONPATH=. python scripts/global/f1a_shift_judge.py --test
    PYTHONPATH=. python scripts/global/f1a_shift_judge.py --pt models/global/f1a/f1a_s23_e_lst.pt \
        --sd-scale data/kit/v3/f1a/f1a_s23_e_lst_sdk_2021.json --out data/kit/v3/f1a/shift_e_lst_2223.json
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


J = _mod("f1a_mls_judge")
T = J.T
ZO = J.ZO
KK = int(np.flatnonzero(T.Z == 34_000.0)[0])
ARMS = {"clean": (False, 0.0, 0.0, 0.0), "o3": (True, 0.0, 0.0, 0.0), "lo": (True, 1.0, 2.0, 0.0),
        "mid": (True, 2.0, 4.0, 0.0), "hi": (True, 3.0, 6.0, 0.0), "warm": (True, 2.0, 4.0, 1.5)}
RULE_ARM = "mid"


def corr_noise(n, sd, seed, L=6_000.0):
    """-> (n, 3, 9) vertically correlated noise on the 9 input levels, T sd sd[0], U / V sd sd[1]."""
    z = T.Z[T.IN_K]
    R = np.exp(-0.5 * ((z[:, None] - z[None]) / L) ** 2) + 1e-9 * np.eye(z.size)
    Lc = np.linalg.cholesky(R)
    e = np.random.default_rng(seed).standard_normal((n, 3, z.size)) @ Lc.T
    return e * np.array([sd[0], sd[1], sd[1]])[None, :, None]


def o3_clim(clim_path, c):
    """-> (n, 9) O3 18-34 km from the D6 climatology (fit <= 2021) at each profile's month, hour, nearest grid point."""
    with np.load(clim_path) as z:
        assert int(z["fit_last"]) <= 2021
        lat, lon, hours = z["lat"], z["lon"], z["hours"]
        vi = list(z["vars"]).index("O3")
        m = z["mean"][:, :, vi][:, :, T.IN_K]                              # (12, 2, 9, N)
    hi = np.where(np.isin(c["hour"], hours), np.searchsorted(hours, c["hour"]), 0)
    g = np.array([J.nearest(lat, lon, la, lo) for la, lo in zip(c["lat"], c["lon"])])
    out = m[c["month"].astype(int), hi, :, g]                               # (n, 9); month 0-based in both
    bad = ~np.isfinite(out)
    if bad.any():                                                           # missing clim cells: keep the analysis value
        out[bad] = c["X"][:, 3, T.IN_K][bad]
    return out


def degrade(c, arm, o3c, seed=7):
    use_o3, sdT, sdW, warm = ARMS[arm]
    d = dict(c)
    X = c["X"].astype(np.float64).copy()
    if use_o3:
        X[:, 3, T.IN_K] = o3c
    if sdT or sdW:
        X[:, :3, T.IN_K] += corr_noise(len(X), (sdT, sdW), seed)
    X[:, 0, T.IN_K] += warm
    d["X"] = X.astype(c["X"].dtype)
    dk = X[:, 0, KK] - c["X"][:, 0, KK]
    d["shipped"] = c["shipped"] + dk[:, None] * np.exp(-(ZO - 34_000.0) / 10_000.0)[None]
    return d


def score_arm(pt, d, k, sd_rx_T):
    rx, mu, sd = T.predict(pt, d)
    rx, mu, sd = rx[:, 0], mu[:, 0], sd[:, 0] * (k if k is not None else 1.0)
    y = d["y"]
    ok = np.isfinite(y)
    yy = np.nan_to_num(y)
    cr = {"shipped": np.abs(d["shipped"] - y), "relax": T.crps_gauss(rx, np.broadcast_to(sd_rx_T, rx.shape), yy),
          "net": T.crps_gauss(mu, sd, yy)}
    out = {"bands": {nm: J.band_scores(np.zeros_like(v), np.nan_to_num(v), ok) for nm, v in cr.items()}, "ci": {}}
    pn = J.per_profile(cr["net"], ok)
    for ref in ("shipped", "relax"):
        out["ci"][f"net-{ref}"] = J.boot(pn - J.per_profile(cr[ref], ok))
    return out


def selftest():
    e = corr_noise(4000, (2.0, 4.0), 0)
    assert e.shape == (4000, 3, 9)
    assert abs(e[:, 0].std() - 2.0) < 0.1 and abs(e[:, 1].std() - 4.0) < 0.2
    r = np.corrcoef(e[:, 0, 0], e[:, 0, 1])[0, 1]
    assert r > 0.8, r                                                       # 2 km apart, L 6 km -> corr ~0.95
    n = 3
    c = {"X": np.zeros((n, 5, T.Z.size), np.float32), "shipped": np.zeros((n, ZO.size)), "hour": np.zeros(n, np.int8)}
    d = degrade(c, "warm", np.ones((n, 9)), seed=1)
    dk = d["X"][:, 0, KK].astype(float)
    assert np.allclose(d["X"][:, 3, T.IN_K], 1.0) and np.allclose(d["shipped"][:, 0], dk * np.exp(-0.2), atol=1e-5)
    assert np.all(d["X"][:, :, ~T.IN_K] == 0) and np.all(c["X"] == 0)       # outputs untouched, input not mutated
    print("f1a_shift_judge selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pt")
    ap.add_argument("--sd-scale", default=None)
    ap.add_argument("--years", nargs=2, type=int, default=[2022, 2023])
    ap.add_argument("--mls", default="data/raw/sat_d8/mls")
    ap.add_argument("--m2", default="data/raw/merra2_d6")
    ap.add_argument("--clim", default="data/kit/v3/e12/e12e_mls_v3_clim.npz")
    ap.add_argument("--d6clim", default="data/kit/v3/d6/merra2_clim.npz")
    ap.add_argument("--per-day", type=int, default=150)
    ap.add_argument("--cache", default="data/kit/v3/f1a/shift_mls_cache_2223.npz")
    ap.add_argument("--out")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        return
    if a.years[1] > 2023:
        sys.exit("years > 2023 are locked")
    if not a.pt or not a.out or os.path.exists(a.out):
        sys.exit("give --pt and a new --out")
    if os.path.exists(a.cache):
        with np.load(a.cache) as z:
            c = {k: z[k] for k in z.files}
        assert list(c["years"]) == a.years
        print(f"cache {a.cache}: {len(c['y'])} profiles", flush=True)
    else:
        from tempest.output.upper_msis import column
        Cm = np.load(a.clim)["T"].astype(float)
        c = J.collect(a.mls, a.m2, a.years, a.per_day, 31, lambda z, la, lo, t: column(z, la, lo, t), Cm)
        np.savez_compressed(a.cache, **c, years=np.array(a.years))
        c["years"] = np.array(a.years)
    print(f"{len(c['y'])} collocated MLS profiles", flush=True)
    import torch
    ck = torch.load(a.pt, weights_only=False)
    sd_rx_T = ck["rs"].reshape(3, -1)[0]
    k = np.asarray(json.load(open(a.sd_scale))["k"], float)[0] if a.sd_scale else None
    o3c = o3_clim(a.d6clim, c)
    print(f"O3 clim vs analysis 18-34 km: mean abs diff {np.nanmean(np.abs(o3c - c['X'][:, 3, T.IN_K])):.3f} ppmv", flush=True)
    res = {"pt": a.pt, "sd_scale": a.sd_scale, "years": a.years, "n": int(len(c["y"])), "arms": {}, "rule_arm": RULE_ARM}
    for arm in ARMS:
        r = score_arm(a.pt, degrade(c, arm, o3c), k, sd_rx_T)
        res["arms"][arm] = r
        b = {nm: r["bands"][nm]["36-70"][1] for nm in r["bands"]}
        print(f"{arm:6s} 36-70 CRPS net {b['net']:.2f} relax {b['relax']:.2f} shipped {b['shipped']:.2f} | "
              f"net-shipped {r['ci']['net-shipped']} net-relax {r['ci']['net-relax']}", flush=True)
    ci = res["arms"][RULE_ARM]["ci"]
    res["pass"] = bool(ci["net-shipped"][2] < 0 and ci["net-relax"][2] < 0)
    print(f"0qq rule ({RULE_ARM}): {'PASS' if res['pass'] else 'FAIL'}", flush=True)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
