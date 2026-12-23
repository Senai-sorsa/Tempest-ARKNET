"""Plan 1.0, T at 19-22 km: is the old loss still there? CPU, no training, no Earth-GRAM run.
Tops at 16-18 km from (served) the default bundle_v3 bench, (recipe) the recipe bench, (balloon) the balloon itself; each feeds
strat_v2_fit2021. Reference: the station's own soundings of the same month and hour (years before the test years).
Rule set before the run, T at 19-22 km:
  R1 the old cause is gone if the recipe top has |bias| at 18 km under .3 K and the mean at 19-22 km under .5 K, in both periods;
  R2 'no known loss' if the recipe beats the station's own climatology (CI below 0) overall in both periods and is nowhere worse in a
     belt with CI above 0 in both periods;
  R3 link to Earth-GRAM without running it: at 16-18 km (existing 2022-23 benches) the same climatology is not worse than either
     Earth-GRAM version. Ratios only are printed.
    python y1_temp_19_22.py dev|b5 <recipe npz>"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd()
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import strat_ext as SE  # noqa: E402
import v3_u2_strat_e2e as U  # noqa: E402
from earthgram_global import boot, heights  # noqa: E402
from tempest.output.strat_ext import EXT_M, VARS, StratExt  # noqa: E402

per, rec = sys.argv[1], sys.argv[2]
M = 100
c = pd.read_csv(f"{U.REB}/{per}_cases.csv")
years = {"dev": (2022, 2023), "b5": (2019, 2020, 2021)}[per]
d = SE.load_rows()
H = heights()
ic = [int(np.flatnonzero(H == h)[0]) for h in SE.COND]
ri = U.match(d, c)
k = c.year.isin(years).to_numpy() & (ri >= 0)
caseid = c.case.to_numpy(str)
c, ri = c[k].reset_index(drop=True), ri[k]
assert set(pd.to_datetime(c.time_utc).dt.year) <= set(years)


def bench(p):
    z = np.load(p)
    assert (z["case"] == caseid).all()
    return {v: z[v][k][:, :M][:, :, ic].astype(float) for v in VARS}


top = {"recipe": bench(rec)}
if per == "dev":
    top["served"] = bench(f"{U.REB}/dev_model.npz")
ot = {v: d[v + "_c"][ri].astype(float) for v in VARS}
ok = np.all([np.isfinite(ot[v]).all(1) for v in VARS] + [np.isfinite(t[v]).all((1, 2)) for t in top.values() for v in VARS], 0)
yr = d["time"].astype("datetime64[Y]").astype(int) + 1970
hist = yr < min(years) if per == "b5" else yr <= 2020
old = {x: (y[hist] if getattr(y, "ndim", 0) and len(y) == len(yr) else y) for x, y in d.items()}
st = c.station.map({nm: i for i, nm in enumerate(d["station"])}).to_numpy()
clim = SE.clim(old, st, pd.to_datetime(c.time_utc), np.random.default_rng(3), M)["T"]
n = len(c)
tab = SE.qbo_table()
ext = StratExt("models/global/strat_v2_fit2021")


def rep(x):
    return np.repeat(np.asarray(x), M)


top["balloon"] = {v: np.repeat(ot[v][:, None], M, 1) for v in VARS}
e4 = EXT_M <= 22_000
clim = clim[:, :, e4]
ok &= np.isfinite(clim).mean(1).min(1) > .5
y = d["T_e"][ri][:, e4].astype(float)
ok &= np.isfinite(y).any(1)
out = {}
for nm, t in top.items():
    s = SE.sample_ext(ext, rep(c.lat), rep(c.lon), rep(d["time"][ri]), rep(c.elev),
                      {v: np.nan_to_num(t[v]).reshape(n * M, 3) for v in VARS}, tab, seed=11)
    out[nm] = np.asarray(s["T"]).reshape(n, M, -1)[:, :, e4]
g = c.station.to_numpy()
la = c.lat.to_numpy()
mo = pd.to_datetime(c.time_utc).dt.month.to_numpy()
win = np.where(la >= 0, np.isin(mo, (11, 12, 1, 2, 3)), np.isin(mo, (5, 6, 7, 8, 9)))
a = np.abs(la)
belts = {"all": ok, "0-23.5": ok & (a < 23.5), "23.5-50": ok & (a >= 23.5) & (a < 50), "50-90": ok & (a >= 50),
         "cold half, >23.5": ok & win & (a >= 23.5), "warm half, >23.5": ok & ~win & (a >= 23.5)}
belts |= {str(z): ok & (c.year == z).to_numpy() for z in years}


def crps_case(x, yy):
    """fair CRPS per case and height; missing members take the case median."""
    x = np.where(np.isfinite(x), x, np.nanmedian(x, 1, keepdims=True))
    xs = np.sort(x, 1)
    m = x.shape[1]
    w = (2 * np.arange(1, m + 1) - m - 1)[None, :, None]
    return np.abs(x - yy[:, None]).mean(1) - (w * xs).sum(1) / (m * (m - 1))


def rel(f, r, w):
    q = np.isfinite(f) & np.isfinite(r) & w
    b = boot((f - r)[q], g[q], np.random.default_rng(1), 1000)
    return "%+6.1f [%+.1f,%+.1f]" % tuple(100 * np.array(b) / r[q].mean())


print(f"{per}: {ok.sum()} cases, {len(set(g[ok]))} stations")
f = {nm: np.nanmean(crps_case(x, y), 1) for nm, x in out.items()}
fc = np.nanmean(crps_case(clim, y), 1)
bias = {nm: np.nanmean(x.mean(1) - y, 1) for nm, x in out.items()}
bias["clim"] = np.nanmean(np.nanmean(clim, 1) - y, 1)
print("T 18 km bias of the top:", {nm: round(float((t["T"].mean(1)[:, 2] - ot["T"][:, 2])[ok].mean()), 2) for nm, t in top.items() if nm != "balloon"})
print("T 19-22 km: bias K, share inside 5-95 %, and CRPS against the station's own climatology in %")
for b, w in belts.items():
    if w.sum() < 30:
        continue
    r = f"{b:18s}{w.sum():5d}  clim bias {np.nanmean(bias['clim'][w]):+.2f}"
    for nm, x in out.items():
        lo, hi = np.percentile(x[w], [5, 95], 1)
        cv = np.nanmean(np.where(np.isfinite(y[w]), (y[w] >= lo) & (y[w] <= hi), np.nan))
        r += f" | {nm} {np.nanmean(bias[nm][w]):+.2f} {cv:.2f} {rel(f[nm], fc, w)}"
    print(r, flush=True)
if per == "dev":
    print("16-18 km T, 2022-23, against Earth-GRAM (CRPS difference in %; below 0 = better than Earth-GRAM)")
    bx = {q: bench(f"{U.REB}/{q}.npz")["T"] for q in ("dev_gram", "dev_gram26m", "dev_clim")}
    good = np.isfinite(bx["dev_clim"]).all((1, 2)) & ok
    fx = {q: np.nanmean(crps_case(v, ot["T"]), 1) for q, v in bx.items() if q != "dev_clim"}
    fx["dev_clim"] = np.full(n, np.nan)
    fx["dev_clim"][good] = np.nanmean(crps_case(bx["dev_clim"][good], ot["T"][good]), 1)
    for q in ("recipe", "served"):
        fx[q] = np.nanmean(crps_case(top[q]["T"], ot["T"]), 1)
    for b, w in belts.items():
        w = w & good
        if w.sum() >= 30:
            print(f"{b:18s}" + "".join(f" | {q} vs {r_[4:]} {rel(fx[q], fx[r_], w)}" for r_ in ("dev_gram", "dev_gram26m")
                                       for q in ("dev_clim", "recipe", "served")))
