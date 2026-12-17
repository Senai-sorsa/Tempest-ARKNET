"""V3 0r8b (offline): variants of the 0r8 heat-flux anomaly on the ERA5 BL-depth climatology: separate w over land and
sea, plus a stable term h *= (C_act / C_clim)^(-v/2), C = accumulated downward heat (-H > 0) since the last hour with
H >= 0. Same cases as 0r8 (same seeds and sampling order). Rule in docs/plans/V3_WORKPLAN.md (0r8b plan).

Run: python scripts/global/bl_heatflux_0r8b.py --out data/kit/v3/bl/bl_heatflux_0r8b.json
     python scripts/global/bl_heatflux_0r8b.py --test
"""
import argparse, itertools, json, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_d22_clim import D22, SSHF_STEP, keys, point_tables   # noqa: E402
from bl_heatflux_0r8 import DEV, S_MIN, accum, accum_clim, boot, err, predict   # noqa: E402

W0 = 0.3                                       # the 0r8 pick
WG = np.round(np.arange(0, 0.81, 0.1), 2)
VG = np.round(np.arange(0, 1.01, 0.1), 2)


def cases(seed, n_points, n_times):
    """0r8 cases (identical rng order) plus c_act / c_clim (accumulated downward heat)."""
    from tempest.geo.statics import statics
    vt = np.load(os.path.join(D22, "times.npz"))["valid_time"].astype("datetime64[h]")
    fit, mo, hr = keys(vt)
    yr = vt.astype("datetime64[Y]").astype(int) + 1970
    dev = np.flatnonzero((yr >= DEV[0]) & (yr <= DEV[1]))
    files = sorted(f for f in os.listdir(D22) if f.startswith("p") and f.endswith(".npz"))
    rng = np.random.default_rng(seed)
    rows = {k: [] for k in ("blh", "clim", "s_act", "s_clim", "c_act", "c_clim", "land")}
    for f in rng.choice(files, min(n_points, len(files)), replace=False):
        with np.load(os.path.join(D22, f)) as d:
            sshf, blh = d["sshf"], d["blh"].astype(float)
            lat, lon = float(d["store_lat"]), float(d["store_lon"])
        med, hmean = point_tables(sshf, blh, fit, mo, hr)
        h_up = -sshf.astype(float) * SSHF_STEP / 3600.0
        land = float(statics([lat], [lon])["lsm"][0]) >= 0.5
        for k in rng.choice(dev, n_times, replace=False):
            rows["blh"].append(blh[k]); rows["clim"].append(float(med[mo[k], hr[k]]))
            rows["s_act"].append(accum(h_up, k)); rows["s_clim"].append(accum_clim(hmean[mo[k]], hr[k]))
            rows["c_act"].append(accum(-h_up, k)); rows["c_clim"].append(accum_clim(-hmean[mo[k]], hr[k]))
            rows["land"].append(land)
    return {k: np.array(v) for k, v in rows.items()}


def predict_b(c, wl, ws, v):
    w = np.where(c["land"], wl, ws)
    h = predict(c["clim"], c["s_act"], c["s_clim"], 1.0) / c["clim"]           # ratio^(1/2) (or 1 if fallback)
    h = c["clim"] * h ** w
    ok = (c["c_act"] >= S_MIN) & (c["c_clim"] >= S_MIN)
    r = np.clip(np.where(ok, c["c_act"], 1.0) / np.where(ok, c["c_clim"], 1.0), 0.1, 10.0)
    return np.where(ok, h * r ** (-v / 2.0), h)


def cells(c, e):
    conv = c["s_act"] >= S_MIN
    m = {"land": c["land"], "sea": ~c["land"], "convective": conv, "not_convective": ~conv}
    return {k: float(e[x].mean()) for k, x in m.items() if x.any()}


def selftest():
    c = {"clim": np.array([1000.0, 1000.0]), "s_act": np.array([4 * S_MIN, 0.0]), "s_clim": np.array([S_MIN, S_MIN]),
         "c_act": np.array([0.0, 4 * S_MIN]), "c_clim": np.array([S_MIN, S_MIN]), "land": np.array([True, False])}
    assert np.allclose(predict_b(c, 1.0, 0.0, 0.0), [2000.0, 1000.0])
    assert np.allclose(predict_b(c, 0.0, 0.0, 1.0), [1000.0, 500.0])
    assert np.allclose(predict_b(c, W0, W0, 0.0), predict(c["clim"], c["s_act"], c["s_clim"], W0))   # nests 0r8
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out"); ap.add_argument("--seed", type=int, default=4); ap.add_argument("--confirm-seed", type=int, default=5)
    ap.add_argument("--points", type=int, default=300); ap.add_argument("--times", type=int, default=20)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        return selftest()
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    pk, cf = cases(a.seed, a.points, a.times), cases(a.confirm_seed, a.points, a.times)
    grid = {(float(wl), float(ws), float(v)): float(err(predict_b(pk, wl, ws, v), pk["blh"]).mean())
            for wl, ws, v in itertools.product(WG, WG, VG)}
    best = min(grid, key=grid.get)
    e0 = err(predict_b(cf, W0, W0, 0.0), cf["blh"]); eb = err(predict_b(cf, *best), cf["blh"]); ec = err(cf["clim"], cf["blh"])
    d = boot(eb - e0); cc, cb = cells(cf, ec), cells(cf, eb)
    worse = {k: cb[k] - cc[k] for k in cc}
    ok = d[2] < 0 and max(worse.values()) <= 0.005
    out = {"best": best, "pick_err_best": grid[best], "pick_err_0r8": grid[(W0, W0, 0.0)],
           "pick_err_v_only": min(v for k, v in grid.items() if k[0] == W0 and k[1] == W0),
           "confirm": {"clim": float(ec.mean()), "0r8": float(e0.mean()), "variant": float(eb.mean()), "d_vs_0r8": d,
                       "d_vs_clim": boot(eb - ec), "cells_clim": cc, "cells_variant": cb, "cell_worse_vs_clim": worse},
           "verdict": "PASS" if ok else "FAIL"}
    print(json.dumps(out, indent=1), flush=True)
    json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
