"""V3 0r9 (offline): log-blend of ERA5 FIT climatology and the scheme BL depth, scored on saved 0r7 case CSVs.
pick w on --pick, confirm on --confirm. Rule in docs/plans/V3_WORKPLAN.md (0r9 plan)."""
import argparse, json
import numpy as np
import pandas as pd

ARM = "sea_cap1500_cn15_st08_min50"
CELLS = ("land", "sea", "day", "night")


def err(h, blh):
    return np.abs(np.log10(np.maximum(h, 1.0) / np.maximum(blh, 1.0)))


def blend(df, w):
    return 10 ** ((1 - w) * np.log10(df.clim.clip(lower=1)) + w * np.log10(df[ARM].clip(lower=1)))


def boot(d, n=2000, seed=0):
    r = np.random.default_rng(seed)
    b = d[r.integers(0, d.size, (n, d.size))].mean(1)
    return [float(d.mean()), float(np.quantile(b, .025)), float(np.quantile(b, .975))]


def cells(df, e):
    m = {"land": df.land, "sea": ~df.land, "day": df.day, "night": ~df.day}
    return {k: float(e[m[k].to_numpy()].mean()) for k in CELLS}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pick", default="data/kit/v3/bl/bl_tune_0r7_s2_cases.csv")
    a.add_argument("--confirm", default="data/kit/v3/bl/bl_tune_0r7_s3_cases.csv")
    a.add_argument("--out", required=True)
    a = a.parse_args()
    pk, cf = pd.read_csv(a.pick), pd.read_csv(a.confirm)
    ws = np.round(np.arange(0, 1.01, 0.1), 2)
    grid = {float(w): float(err(blend(pk, w), pk.blh).mean()) for w in ws}
    w = min(grid, key=grid.get)
    ec, eb, es = err(cf.clim, cf.blh), err(blend(cf, w), cf.blh), err(cf[ARM], cf.blh)
    d = boot((eb - ec).to_numpy())
    cc, cb = cells(cf, ec.to_numpy()), cells(cf, eb.to_numpy())
    worse = {k: cb[k] - cc[k] for k in CELLS}
    ok = w > 0 and d[2] < 0 and max(worse.values()) <= 0.005
    out = {"pick_grid": grid, "w": w, "confirm": {"clim": float(ec.mean()), "blend": float(eb.mean()), "scheme": float(es.mean()),
           "d_vs_clim": d, "cells_clim": cc, "cells_blend": cb, "cell_worse": worse}, "verdict": "PASS" if ok else "FAIL"}
    print(json.dumps(out, indent=1))
    json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
