"""V3 0r8 (offline, no MC): does the actual-day surface heat flux add skill to the ERA5 BL-depth climatology?

h = clim * (S_act / S_clim)^(w/2): S = accumulated upward sensible heat (J/m2) since the last hour with H <= 0
(encroachment, h ~ sqrt(S)); S_act from that day's ERA5 hourly sshf (D22, DEV years: an ORACLE stand-in for a flux
forecast), S_clim from the FIT 2012-2021 mean H by month and UTC hour; ratio clipped to [0.1, 10]; clim when either
S < S_MIN. clim = FIT median blh at the point, month and UTC hour (build_d22_clim.point_tables). Pick w on --seed,
confirm on --confirm-seed. Rule in docs/plans/V3_WORKPLAN.md (0r8 plan). Reads data/raw/era5_d22_ts only.

Run: python scripts/global/bl_heatflux_0r8.py --out data/kit/v3/bl/bl_heatflux_0r8.json
     python scripts/global/bl_heatflux_0r8.py --test
"""
import argparse, json, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_d22_clim import D22, SSHF_STEP, keys, point_tables   # noqa: E402

DEV = (2022, 2023)
S_MIN = 36e3                                   # J/m2 (10 W/m2 for one hour)
WS = np.round(np.arange(0, 1.51, 0.1), 2)


def accum(h_up, k):
    """S at index k: sum of H+ (W/m2 x 3600 s) back from k while H > 0 (at most 24 h)."""
    s = 0.0
    for j in range(k, max(k - 24, -1), -1):
        if not h_up[j] > 0:
            break
        s += h_up[j] * 3600.0
    return s


def accum_clim(hmean_mo, hr):
    """The same on the (24,) climatological mean-H day of one month, cycling back through UTC hours."""
    s = 0.0
    for j in range(24):
        v = hmean_mo[(hr - j) % 24]
        if not v > 0:
            break
        s += float(v) * 3600.0
    return s


def predict(clim, s_act, s_clim, w):
    ok = (s_act >= S_MIN) & (s_clim >= S_MIN)
    r = np.clip(np.where(ok, s_act, 1.0) / np.where(ok, s_clim, 1.0), 0.1, 10.0)
    return np.where(ok, clim * r ** (w / 2.0), clim)


def err(h, blh):
    return np.abs(np.log10(np.maximum(h, 1.0) / np.maximum(blh, 1.0)))


def boot(d, n=2000, seed=0):
    r = np.random.default_rng(seed)
    b = d[r.integers(0, d.size, (n, d.size))].mean(1)
    return [float(d.mean()), float(np.quantile(b, .025)), float(np.quantile(b, .975))]


def cases(seed, n_points, n_times):
    from tempest.geo.statics import statics
    vt = np.load(os.path.join(D22, "times.npz"))["valid_time"].astype("datetime64[h]")
    fit, mo, hr = keys(vt)
    yr = vt.astype("datetime64[Y]").astype(int) + 1970
    dev = np.flatnonzero((yr >= DEV[0]) & (yr <= DEV[1]))
    files = sorted(f for f in os.listdir(D22) if f.startswith("p") and f.endswith(".npz"))
    rng = np.random.default_rng(seed)
    rows = {k: [] for k in ("file", "blh", "clim", "s_act", "s_clim", "land")}
    for f in rng.choice(files, min(n_points, len(files)), replace=False):
        with np.load(os.path.join(D22, f)) as d:
            sshf, blh = d["sshf"], d["blh"].astype(float)
            lat, lon = float(d["store_lat"]), float(d["store_lon"])
        med, hmean = point_tables(sshf, blh, fit, mo, hr)
        h_up = -sshf.astype(float) * SSHF_STEP / 3600.0
        land = float(statics([lat], [lon])["lsm"][0]) >= 0.5
        for k in rng.choice(dev, n_times, replace=False):
            rows["file"].append(f); rows["blh"].append(blh[k]); rows["clim"].append(float(med[mo[k], hr[k]]))
            rows["s_act"].append(accum(h_up, k)); rows["s_clim"].append(accum_clim(hmean[mo[k]], hr[k]))
            rows["land"].append(land)
    return {k: np.array(v) for k, v in rows.items()}


def cells(c, e):
    conv = c["s_act"] >= S_MIN
    m = {"land": c["land"], "sea": ~c["land"], "convective": conv, "not_convective": ~conv}
    return {k: float(e[v].mean()) for k, v in m.items() if v.any()}


def selftest():
    h = np.array([-5.0, 10.0, 20.0, -1.0, 30.0])
    assert accum(h, 2) == 30.0 * 3600 and accum(h, 3) == 0.0 and accum(h, 4) == 30.0 * 3600
    hm = np.zeros(24); hm[10:14] = 100.0
    assert accum_clim(hm, 12) == 3 * 100.0 * 3600 and accum_clim(hm, 2) == 0.0
    c = np.array([1000.0, 1000.0]); sa = np.array([4 * S_MIN, 0.0]); sc = np.array([S_MIN, S_MIN])
    assert np.allclose(predict(c, sa, sc, 1.0), [2000.0, 1000.0]) and np.allclose(predict(c, sa, sc, 0.0), c)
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
    grid = {float(w): float(err(predict(pk["clim"], pk["s_act"], pk["s_clim"], w), pk["blh"]).mean()) for w in WS}
    w = min(grid, key=grid.get)
    ec = err(cf["clim"], cf["blh"]); eb = err(predict(cf["clim"], cf["s_act"], cf["s_clim"], w), cf["blh"])
    d = boot(eb - ec); cc, cb = cells(cf, ec), cells(cf, eb)
    worse = {k: cb[k] - cc[k] for k in cc}
    ok = w > 0 and d[2] < 0 and max(worse.values()) <= 0.005
    out = {"pick_grid": grid, "w": w, "n_pick": int(pk["blh"].size), "n_confirm": int(cf["blh"].size),
           "convective_share": float((cf["s_act"] >= S_MIN).mean()),
           "confirm": {"clim": float(ec.mean()), "heatflux": float(eb.mean()), "d_vs_clim": d, "cells_clim": cc,
                       "cells_heatflux": cb, "cell_worse": worse}, "verdict": "PASS" if ok else "FAIL"}
    print(json.dumps(out, indent=1), flush=True)
    json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
