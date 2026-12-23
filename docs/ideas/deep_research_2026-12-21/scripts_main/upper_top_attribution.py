"""Where does the 18 km top's cost at 19-34 km come from, and is the 23-34 km bias weather? CPU only, no training, no gate.
Part A (DEV 2022-23, matching and scoring of v3_u2_strat_e2e): strat_v2_fit2021 fed with
  strat    the recipe members' 16-18 km
  climtop  the station's own <= 2020 soundings' 16-18 km (same month, hour within 2 h): what a station climatology would feed it
  a50, a0  model ensemble mean + 0.5 / 0 x member deviation (s1.118 as a look, nothing is fitted)
  oracle   the balloon's own 16-18 km
all on the same cases. Part B (s1.115): mean bias with the balloon's own top, fit years 2019-21 vs DEV 2022-23, comparison
stations (never trained on), per year, QBO sign and latitude band; station bootstrap.
    PYTHONPATH=. python -W ignore <this file>   (from the repo root)"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd()
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import strat_ext as SE  # noqa: E402
import v3_u2_strat_e2e as U  # noqa: E402
from earthgram_global import boot, heights  # noqa: E402
from tempest.output.strat_ext import EXT_M, VARS, StratExt, features  # noqa: E402

M = 50
d = SE.load_rows()
tab = SE.qbo_table()
ext = StratExt(os.path.join(ROOT, "models/global/strat_v2_fit2021"))
yr = d["time"].astype("datetime64[Y]").astype(int) + 1970
fin = np.all([np.isfinite(d[v + "_c"]).all(1) for v in VARS], 0)


def part_a():
    c = pd.read_csv(os.path.join(U.REB, "dev_cases.csv"))
    b = np.load(os.path.join(U.REB, "lr4nf4k_msw3a_lqm70s50_sshigh_uv.npz"))
    assert (b["case"] == c.case.to_numpy(str)).all()
    H = heights()
    ic = [int(np.flatnonzero(H == h)[0]) for h in SE.COND]
    ri = U.match(d, c)
    k = c.year.isin([2022, 2023]).to_numpy() & (ri >= 0)
    c, ri = c[k].reset_index(drop=True), ri[k]
    assert set(yr[ri]) <= {2022, 2023}
    top = {v: b[v][k][:, :M][:, :, ic].astype(float) for v in VARS}
    rng = np.random.default_rng(3)
    T = pd.DatetimeIndex(d["time"])
    ct = {v: np.full_like(top[v], np.nan) for v in VARS}
    for i in range(len(c)):
        t = T[ri[i]]
        j = np.flatnonzero((d["st"] == d["st"][ri[i]]) & (yr <= 2020) & fin)
        j = j[(T.month[j] == t.month) & (np.abs((T.hour[j] - t.hour + 12) % 24 - 12) <= 2)]
        if len(j) >= M:
            p = rng.choice(j, M, replace=False)
            for v in VARS:
                ct[v][i] = d[v + "_c"][p]
    use = fin[ri] & np.all([np.isfinite(ct[v]).all((1, 2)) & np.isfinite(top[v]).all((1, 2)) for v in VARS], 0)
    c, ri = c[use], ri[use]
    top = {v: top[v][use] for v in VARS}
    ct = {v: ct[v][use] for v in VARS}
    n = len(c)
    obs = {v: d[v + "_e"][ri] for v in VARS}
    ot = {v: d[v + "_c"][ri] for v in VARS}
    mean = {v: top[v].mean(1, keepdims=True) for v in VARS}
    arms = {"strat": top, "climtop": ct,
            "a50": {v: mean[v] + .5 * (top[v] - mean[v]) for v in VARS},
            "a0": {v: np.repeat(mean[v], M, 1) for v in VARS},
            "oracle": {v: np.repeat(ot[v][:, None], M, 1) for v in VARS}}

    def rep(x):
        return np.repeat(np.asarray(x), M)

    src = {}
    for nm, a in arms.items():                      # same seed: the same extension noise in every arm
        s = SE.sample_ext(ext, rep(c.lat), rep(c.lon), rep(d["time"][ri]), rep(c.elev),
                          {v: a[v].reshape(n * M, 3) for v in VARS}, tab, seed=11)
        src[nm] = {v: np.asarray(s[v]).reshape(n, M, -1) for v in VARS}
    g = c.station.to_numpy()
    print(f"A: {n} cases, {len(set(g))} stations")
    for v in VARS:                                  # the top itself, 18 km
        y = ot[v][:, 2]
        f = {x: SE.crps(arms[x][v][:, :, 2:3], y[:, None])[:, 0] for x in ("strat", "climtop")}
        m, lo, hi = (100 * x / f["climtop"].mean() for x in boot(f["strat"] - f["climtop"], g, np.random.default_rng(1), 2000))
        sd = {x: arms[x][v][:, :, 2].std(1, ddof=1).mean() for x in f}
        e = {x: arms[x][v][:, :, 2].mean(1) - y for x in f}
        rm = {x: np.sqrt((e[x] ** 2).mean()) for x in f}
        print(f"18 km {v}: model vs climatology CRPS {m:+.1f}% [{lo:+.1f},{hi:+.1f}]  spread {sd['strat']:.2f}/{sd['climtop']:.2f}"
              f"  rmse {rm['strat']:.2f}/{rm['climtop']:.2f}  bias {e['strat'].mean():+.2f}/{e['climtop'].mean():+.2f}")
    r, pairs = SE.score(src, obs, g, np.random.default_rng(7))
    print("strat = model top; rel = strat / base - 1, %")
    print(pairs.assign(rel=(100 * pairs.rel).round(1)).round(3).to_string(index=False))
    print(r.pivot_table(index=["var", "band"], columns="source", values="cov90").round(3))


def part_b():
    tst = SE.test_station_mask(d)[d["st"]]
    cells = [(v, bd) for v in ("u", "T") for bd in ("23-26", "27-30", "32-34")]
    rng = np.random.default_rng(5)
    pick = []
    for y in range(2015, 2024):
        i = np.flatnonzero(fin & tst & (yr == y))
        pick.append(rng.choice(i, min(8000, len(i)), replace=False))
    idx = np.sort(np.concatenate(pick))
    q = SE.qbo_at(tab, d["time"][idx])
    X = features(d["lat"][idx], d["lon"][idx], d["time"][idx], d["elev"][idx], {v: d[v + "_c"][idx] for v in VARS}, q)
    mu = np.asarray(ext.predict(X)[0]).reshape(len(idx), 3, -1)
    e = {v: mu[:, i] + d[v + "_c"][idx][:, -1:] - d[v + "_e"][idx] for i, v in enumerate(VARS)}
    y_, st, la, q30 = yr[idx], d["st"][idx], np.abs(d["lat"][idx]), q[:, 0]
    fit, dev = (y_ >= 2019) & (y_ <= 2021), y_ >= 2022
    rows = [(str(y), y_ == y) for y in range(2015, 2024)] + [("fit 19-21", fit), ("DEV 22-23", dev)]
    for t, w in (("fit", fit), ("DEV", dev)):
        rows += [(t + " QBO W", w & (q30 > 0)), (t + " QBO E", w & (q30 <= 0))]
        rows += [(f"{t} |lat| {a}-{z}", w & (la >= a) & (la < z)) for a, z in ((0, 20), (20, 50), (50, 91))]
    print("\nB: bias of the extension mean with the balloon's own top [station bootstrap 95 %]")
    print(f"{'':16s}{'n':>7s}" + "".join(f"{v + ' ' + bd:>22s}" for v, bd in cells))
    for nm, w in rows:
        s = f"{nm:16s}{w.sum():7d}"
        for v, bd in cells:
            z0, z1 = SE.BANDS[bd]
            a = e[v][w][:, (EXT_M >= z0) & (EXT_M <= z1)]
            ok = np.isfinite(a).any(1)
            if ok.sum() < 50:
                s += f"{'-':>22s}"
                continue
            m, lo, hi = boot(np.nanmean(a[ok], 1), st[w][ok], np.random.default_rng(2), 500)
            s += f"{m:+7.2f} [{lo:+.2f},{hi:+.2f}]".rjust(22)
        print(s, flush=True)


if __name__ == "__main__":
    part_a()
    part_b()
