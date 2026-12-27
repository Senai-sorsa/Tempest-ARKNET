"""Blind worldwide comparison: global model (G5 v3 bundle) vs Earth-GRAM 2016 (NCEP) vs the station's own balloon climatology,
all against IGRA balloons in 2024-25 (never 2026). REPORT ONLY (changes nothing in the tool).

Blind in what sense: the global model never saw a balloon (ERA5-trained, no balloon correction) and never saw 2024-25 (trained to
2023, calibrated 2021-23). It did see ERA5 at these places before 2024 (IGRA sites are training points). The locked G6 holdout
stations are not in data/igra_heights and are never read here.

    python scripts/global/earthgram_global.py cases              # stations + cases -> data/kit/global_cases.csv
    python scripts/global/earthgram_global.py gram --jobs 12     # Earth-GRAM NCEP, 100 MC per case -> data/kit/global_earthgram_ncep.npz
    python scripts/global/earthgram_global.py model              # global model, needs models/global/bundle_v3 -> data/kit/global_model.npz
    python scripts/global/earthgram_global.py score              # -> docs/results/global_gram/*.csv + printed summary
    python scripts/global/earthgram_global.py selfcheck

Sources (m = 100 members each; CRPS depends on m):
  model  GlobalAtmosphere.sample at the station's place and launch hour (199 drawn: the calibration block; the first 100 kept)
  gram   Earth-GRAM 2016 v2.0, NCEP 1997-2015 climatology, 100 Monte Carlo profiles at the 44 heights above the station elevation
  clim   the station's own balloons 1991-2020, same calendar month, launch hour within 2 h: 100 drawn (with replacement if fewer)
         The hardest climatological bar: a site-specific record GRAM and the model do not have.
Scores on u, v, T at the 44 heights (10 m - 18 km above ground), per band 0-1 / 1-5 / 5-12 / 12-18 km: CRPS, bias, 90 % coverage;
paired differences with a station-block bootstrap (2,000 draws): a difference counts only when the 95 % interval excludes 0.
Heights: balloons and GRAM above the launch site, the model above its grid orography (the gap per station is in the cases file).
"""
import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "new_plan_kit")]
KIT = os.path.join(ROOT, "data", "kit")
CASES = os.path.join(KIT, "global_cases.csv")
OUTDIR = os.path.join(ROOT, "docs", "results", "global_gram")
VARS = ("u", "v", "T")
BANDS = (("0-1 km", 0, 1000), ("1-5 km", 1000, 5000), ("5-12 km", 5000, 12000), ("12-18 km", 12000, 18001))
M = 100


def heights():
    from tempest.profiles.to_heights import HEIGHTS
    return np.asarray(HEIGHTS, float)


def load_station(path):
    """igra_heights npz -> time (S,), lat, lon, elev, u, v, T (S, 44); years 1991-2025 only."""
    from tempest.ingest.igra_to_heights import load
    d = load(path)
    t = pd.DatetimeIndex(d["time"])
    k = (t.year >= 1991) & (t.year <= 2025)                     # never 2026 (the files stop at 2025; re-checked)
    nh = len(heights())
    return t[k], d["lat"][k], d["lon"][k], d["elev"][k], {v: d[v][k, :nh] for v in VARS}


def good(p, need=36):
    """soundings with u, v and T at >= need of the 44 heights."""
    return np.all([np.isfinite(p[v]).sum(1) >= need for v in VARS], 0)


def cmd_cases(a):
    """One station per 30 deg lat x 45 deg lon cell (most usable 2024-25 soundings, >= 60), then per station
    a cases from 2024-25, half each year, spread over the months (seeded)."""
    rng = np.random.default_rng(a.seed)
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "igra_heights", "*.npz"))):
        t, la, lo, el, p = load_station(f)
        k = good(p) & (t.year >= 2024)
        if k.sum() < 60:
            continue
        rows.append(dict(station=os.path.basename(f)[:-4], lat=float(np.median(la[k])), lon=float(np.median(lo[k])),
                         elev=float(np.median(el[k])), n_test=int(k.sum())))
    st = pd.DataFrame(rows)
    st["cell"] = ((st.lat + 90) // 30).astype(int).astype(str) + "_" + (((st.lon + 180) % 360) // 45).astype(int).astype(str)
    pick = st.sort_values("n_test", ascending=False).groupby("cell").head(1).sort_values(["lat", "lon"])
    print(f"{len(st)} stations with >= 60 usable 2024-25 soundings; {len(pick)} cells -> {len(pick)} stations")
    cases = []
    for r in pick.itertuples():
        t, la, lo, el, p = load_station(os.path.join(ROOT, "data", "igra_heights", r.station + ".npz"))
        k = good(p)
        for yr in (2024, 2025):
            idx = np.flatnonzero(k & (t.year == yr))
            # spread over the year: sort by time, take evenly spaced picks with a random offset
            take = idx[(np.linspace(0, len(idx), a.per_station // 2, endpoint=False) + rng.integers(0, max(1, len(idx) // (a.per_station // 2)))).astype(int) % len(idx)]
            for i in take:
                cases.append(dict(case=f"{r.station}|{t[i]:%Y-%m-%dT%H}", station=r.station, lat=float(la[i]), lon=float(lo[i]),
                                  elev=float(el[i]), time_utc=f"{t[i]:%Y-%m-%d %H:00}"))
    c = pd.DataFrame(cases)
    assert (pd.to_datetime(c.time_utc).dt.year <= 2025).all()
    os.makedirs(KIT, exist_ok=True)
    c.to_csv(CASES, index=False)
    pick.to_csv(os.path.join(KIT, "global_stations.csv"), index=False)
    print(f"wrote {CASES}: {len(c)} cases at {c.station.nunique()} stations")


def cmd_gram(a):
    from concurrent.futures import ThreadPoolExecutor
    from b9_earthgram_run import COLS, run_case
    c = pd.read_csv(CASES)
    if a.limit:
        c = c.iloc[:a.limit]
    H = heights()
    work = os.path.join(ROOT, "data", "earthgram", "runs", "global_ncep")
    os.makedirs(work, exist_ok=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        out = list(ex.map(lambda ir: run_case(ir[0], ir[1], ir[1].elev + H, "ncep", M, work), c.iterrows()))
    A = np.stack(out)
    j = {k: i for i, k in enumerate(COLS)}
    tag = "_smoke" if a.limit else ""
    np.savez_compressed(os.path.join(KIT, f"global_earthgram_ncep{tag}.npz"), case=c.case.to_numpy(str),
                        u=A[..., j["EWpert"]].astype(np.float32), v=A[..., j["NSpert"]].astype(np.float32), T=A[..., j["Tpert"]].astype(np.float32))
    print(f"wrote global_earthgram_ncep{tag}.npz: {A.shape}; median T {np.median(A[..., j['Tpert']]):.1f} K")


def cmd_model(a):
    """Default: u, v, T (first M of 199 draws) -> data/kit/global_model.npz + _info.csv. --model-out names other files; --full keeps
    all 179 columns (key x); --site-elev passes the station elevation to the runtime (the site-elevation shift); --limit N the first N cases."""
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.scoring.score import physical_names
    c = pd.read_csv(CASES)
    if a.limit:
        c = c.iloc[:a.limit]
    ga = GlobalAtmosphere(a.bundle)
    names = physical_names()
    H = heights()
    col = {v: [names.index(f"{v}_{int(h)}") for h in H] for v in VARS}
    out = {v: np.empty((len(c), M, len(H)), np.float32) for v in VARS}
    full = np.empty((len(c), M, len(names)), np.float32) if a.full else None
    info = []
    for i, r in enumerate(c.itertuples()):
        kw = dict(elevation=float(r.elev), site_shift=a.site_shift) if a.site_elev else {}
        x, inf = ga.sample(r.lat, r.lon, r.time_utc, 199, seed=i, **kw)
        for v in VARS:
            out[v][i] = x[:M, col[v]]
        if full is not None:
            full[i] = x[:M]
        row = dict(case=r.case, ground_m=inf["ground_m"], aoa_r=inf["aoa_r"], aoa=inf["aoa"], drivers=inf["drivers"])
        if a.site_elev:
            row.update(elevation_m=inf["elevation_m"], dz_m=inf["dz_m"], site_shift=inf["site_shift"])
        info.append(row)
        if i % 100 == 0:
            print(f"{i}/{len(c)}", flush=True)
    extra = dict(x=full, names=np.array(names)) if full is not None else {}
    np.savez_compressed(os.path.join(KIT, a.model_out + ".npz"), case=c.case.to_numpy(str), **out, **extra)
    pd.DataFrame(info).to_csv(os.path.join(KIT, a.model_out + "_info.csv"), index=False)
    print(f"wrote {a.model_out}.npz: {len(c)} cases")


def crps(ens, y):
    """ens (n, m, D), y (n, D) -> (n, D) CRPS; NaN members ignored per column, NaN where y is NaN or < 10 members."""
    e = np.sort(ens, 1)                                        # NaN sorts last
    k = np.isfinite(e).sum(1)                                  # (n, D)
    i = np.arange(1, e.shape[1] + 1)[None, :, None]
    e0 = np.nan_to_num(e)
    w = np.where(i <= k[:, None], 2 * i - k[:, None] - 1, 0)
    kk = np.maximum(k, 1)
    t1 = np.nansum(np.abs(e - y[:, None]), 1) / kk
    t2 = (w * e0).sum(1) / kk ** 2
    out = t1 - t2
    return np.where(np.isfinite(y) & (k >= 10), out, np.nan)


def clim_bank(c, rng, last=2020):
    """station's own 1991-2020 balloons, same month, launch hour within 2 h -> {v: (n, M, 44)}."""
    out = {v: np.full((len(c), M, len(heights())), np.nan, np.float32) for v in VARS}
    for s, g in c.groupby("station"):
        t, *_, p = load_station(os.path.join(ROOT, "data", "igra_heights", s + ".npz"))
        base = t.year <= last
        for i, r in zip(g.index, g.itertuples()):
            tc = pd.Timestamp(r.time_utc)
            dh = np.abs(((t.hour - tc.hour) + 12) % 24 - 12)
            idx = np.flatnonzero(base & (t.month == tc.month) & (dh <= 2))
            if len(idx) < 10:
                continue
            pick = rng.choice(idx, M, replace=len(idx) < M)
            for v in VARS:
                out[v][i] = p[v][pick]
    return out


def boot(d, groups, rng, nb=2000):
    """mean of d with a group-block bootstrap 95 % interval; d (n,) per case, groups (n,) station ids."""
    d = np.asarray(d, float)
    ok = np.isfinite(d)
    d, groups = d[ok], np.asarray(groups)[ok]
    u = np.unique(groups)
    s = np.array([d[groups == g].sum() for g in u]); n = np.array([(groups == g).sum() for g in u])
    b = rng.integers(0, len(u), (nb, len(u)))
    m = s[b].sum(1) / n[b].sum(1)
    return d.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def cmd_score(a):
    from tempest.output.global_atmosphere import GlobalAtmosphere  # noqa: F401 - fail early when run without the repo
    c = pd.read_csv(CASES)
    H = heights()
    rng = np.random.default_rng(1)
    src = {}
    for name, f in (("model", a.model_file), ("gram", "global_earthgram_ncep.npz")):
        z = np.load(f if os.path.isabs(f) or os.path.exists(f) else os.path.join(KIT, f))
        assert list(z["case"]) == c.case.tolist(), f"{f}: cases differ from {CASES}"
        src[name] = {v: z[v].astype(float) for v in VARS}
    src["clim"] = {k: v.astype(float) for k, v in clim_bank(c, rng).items()}
    truth = {v: np.full((len(c), len(H)), np.nan) for v in VARS}
    for s, g in c.groupby("station"):
        t, *_, p = load_station(os.path.join(ROOT, "data", "igra_heights", s + ".npz"))
        pos = pd.Series(np.arange(len(t)), index=t.strftime("%Y-%m-%d %H:00"))
        pos = pos[~pos.index.duplicated()]
        for i, r in zip(g.index, g.itertuples()):
            for v in VARS:
                truth[v][i] = p[v][pos[r.time_utc]]
    info = pd.read_csv(os.path.join(KIT, "global_model_info.csv"))      # grid ground per case: the same for any model file
    c = c.merge(info[["case", "ground_m", "aoa_r", "aoa"]], on="case")
    if a.years:                                                          # after the clim bank, so its draws match the all-years run
        k = pd.to_datetime(c.time_utc).dt.year.isin(a.years).to_numpy()
        src = {n: {v: e[v][k] for v in VARS} for n, e in src.items()}
        truth = {v: truth[v][k] for v in VARS}
        c = c[k].reset_index(drop=True)
    c["zone"] = pd.cut(c.lat.abs(), [0, 23.5, 60, 91], labels=["tropics", "mid-lat", "polar"], right=False)
    c["dz_ground"] = c.ground_m - c.elev
    rows, per_case, per_bias = [], {}, {}
    for v in VARS:
        for b, lo, hi in BANDS:
            j = (H >= lo) & (H < hi)
            for name, e in src.items():
                y = truth[v][:, j]
                x = e[v][:, :, j]
                cr = np.nanmean(crps(x, y), 1)
                per_case[(v, b, name)] = cr
                per_bias[(v, b, name)] = np.nanmean(np.nanmean(x, 1) - y, 1)
                q5, q95 = np.nanpercentile(x, 5, 1), np.nanpercentile(x, 95, 1)
                with np.errstate(invalid="ignore"):
                    cov = np.nanmean(np.where(np.isfinite(y), (y >= q5) & (y <= q95), np.nan), 1)
                bias = np.nanmean(np.nanmean(x, 1) - y, 1)
                rows.append(dict(var=v, band=b, source=name, crps=np.nanmean(cr), bias=np.nanmean(bias), cov90=np.nanmean(cov),
                                 n=int(np.isfinite(cr).sum())))
    tab = pd.DataFrame(rows)
    diffs = []
    for v in VARS:
        for b, *_ in BANDS:
            for p, q in (("model", "gram"), ("model", "clim"), ("gram", "clim")):
                d = per_case[(v, b, p)] - per_case[(v, b, q)]
                for grp, sel in [("all", np.ones(len(c), bool))] + [(f"zone {z}", (c.zone == z).to_numpy()) for z in ("tropics", "mid-lat", "polar")] + \
                                [(f"aoa {f}", (c.aoa == f).to_numpy()) for f in sorted(c.aoa.unique())]:
                    if sel.sum() < 20:
                        continue
                    m, l, h = boot(d[sel], c.station[sel], rng)
                    ref = np.nanmean(per_case[(v, b, q)][sel])
                    diffs.append(dict(var=v, band=b, pair=f"{p}-{q}", group=grp, n=int(sel.sum()), stations=int(c.station[sel].nunique()),
                                      diff=m, lo=l, hi=h, skill=-m / ref, verdict="better" if h < 0 else "worse" if l > 0 else "tie"))
    dt = pd.DataFrame(diffs)
    per_st = []
    for s, g in c.groupby("station"):
        i = g.index.to_numpy()
        r = dict(station=s, lat=g.lat.iloc[0], lon=g.lon.iloc[0], elev=g.elev.iloc[0], dz_ground=g.dz_ground.median(), aoa_r=g.aoa_r.median(), n=len(i))
        for name in src:
            r[f"crps_{name}"] = np.nanmean([np.nanmean(per_case[(v, b, name)][i]) for v in VARS for b, *_ in BANDS])
        per_st.append(r)
    ps = pd.DataFrame(per_st)
    os.makedirs(a.outdir, exist_ok=True)
    tab.to_csv(os.path.join(a.outdir, "scores.csv"), index=False)
    dt.to_csv(os.path.join(a.outdir, "paired.csv"), index=False)
    ps.to_csv(os.path.join(a.outdir, "stations.csv"), index=False)
    c.to_csv(os.path.join(a.outdir, "cases.csv"), index=False)
    if a.percase:                                                        # per case x var x band x source: CRPS and mean bias (diagnostics)
        pc = pd.DataFrame([dict(case=c.case[i], station=c.station[i], var=v, band=b, source=n, crps=per_case[(v, b, n)][i], bias=per_bias[(v, b, n)][i])
                           for (v, b, n) in per_case for i in range(len(c))])
        pc.to_csv(os.path.join(a.outdir, "percase.csv"), index=False)
    pd.set_option("display.width", 200)
    print(tab.pivot_table(index=["var", "band"], columns="source", values=["crps", "cov90", "bias"]).round(3).to_string())
    print(dt[dt.group == "all"].round(3).to_string(index=False))
    print(dt[dt.group != "all"].groupby(["pair", "group"]).verdict.value_counts().unstack(fill_value=0).to_string())
    print(f"stations where the model's mean CRPS beats GRAM: {(ps.crps_model < ps.crps_gram).sum()} of {len(ps)}; beats clim: {(ps.crps_model < ps.crps_clim).sum()}")


def selfcheck():
    rng = np.random.default_rng(0)
    y = np.zeros((1, 1))
    e = rng.standard_normal((1, 4000, 1))
    assert abs(crps(e, y)[0, 0] - (np.sqrt(2) - 1) / np.sqrt(np.pi)) < 0.02   # CRPS of N(0,1) at 0 = 0.2337
    e2 = e.copy(); e2[0, :2000] = np.nan
    assert abs(crps(e2, y)[0, 0] - crps(e[:, 2000:], y)[0, 0]) < 1e-9          # NaN members ignored
    assert np.isnan(crps(e, np.full((1, 1), np.nan))[0, 0])
    m, lo, hi = boot(np.r_[np.ones(50), -np.ones(50)] + 0.0, np.repeat(np.arange(10), 10), rng)
    assert lo <= m <= hi
    print("selfcheck ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("cases", "gram", "model", "score", "selfcheck"))
    ap.add_argument("--per-station", type=int, default=16)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--bundle", default=os.path.join(ROOT, "models", "global", "bundle_v3"))
    ap.add_argument("--model-out", default="global_model", help="model: output name under data/kit (+ _info.csv)")
    ap.add_argument("--full", action="store_true", help="model: also keep all 179 columns (key x)")
    ap.add_argument("--site-elev", action="store_true", help="model: pass the station elevation to the runtime (site-elevation shift)")
    ap.add_argument("--site-shift", default=None, help="model: shift variant with --site-elev (default: the runtime's)")
    ap.add_argument("--model-file", default="global_model.npz", help="score: model npz (under data/kit unless a path)")
    ap.add_argument("--outdir", default=OUTDIR, help="score: output directory")
    ap.add_argument("--years", type=int, nargs="*", default=None, help="score: only cases in these years (default all)")
    ap.add_argument("--percase", action="store_true", help="score: also write percase.csv (CRPS and bias per case, var, band, source)")
    a = ap.parse_args()
    if a.cmd == "selfcheck":
        return selfcheck()
    {"cases": cmd_cases, "gram": cmd_gram, "model": cmd_model, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    main()
