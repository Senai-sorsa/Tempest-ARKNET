"""CMP scorer (docs/plans/COMPARISON_TEST_PLAN.md): every source in data/kit/cmp/ on one period, paired vs V2 with a station-block bootstrap.
  python scripts/global/cmp_score.py dev                  # DEV 2022-23 (first; the plan is fixed before this)
  python scripts/global/cmp_score.py y2024 --locked       # locked years only after the DEV run (user go 2026-12-12)
  python scripts/global/cmp_score.py y2025 --locked
Prints (and appends to data/kit/rebuild/results.jsonl via rebuild_exp.report): CRPS per var / band, vario, derived quantities, ballistic
wind, threshold-weighted tails, miss rates; then strata (zone, season, hour, terrain), bias, spread / skill and rank-histogram shape.
Earth-GRAM numbers stay in these logs (data/, gitignored); repo docs quote ratios only."""
import argparse, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_exp as RE
import cmp_models as CM

SOURCES = (("V2", "cmp_v2"), ("V2raw", "cmp_v2raw"), ("V1", "cmp_v1"), ("clim", "cmp_clim"), ("G24m", "cmp_gram24m"),
           ("G24n", "cmp_gram24n"), ("G16n", "cmp_gram16n"), ("G26m", "cmp_gram26m"), ("G26n", "cmp_gram26n"))
PERIODS = {"dev": (2022, 2023), "y2024": (2024,), "y2025": (2025,), "all": (2022, 2023, 2024, 2025)}
V, H, BAND = EG.VARS, RE.H, RE.BAND


def load(only=None):
    c = CM.load_cases()
    z = np.load(CM.TRUTH); assert list(z["case"]) == c.case.tolist()
    y = {v: z[v].astype(float) for v in V}
    src = {}
    for k, f in SOURCES:
        p = os.path.join(CM.OUT, f + ".npz")
        if os.path.exists(p) and (not only or k in only):
            zz = np.load(p); assert list(zz["case"]) == c.case.tolist(), p
            src[k] = {v: zz[v].astype(float) for v in V}
    return c, y, src


def repaired():
    """cases whose Earth-GRAM run hit the MERRA-2 NaN bug and was rerun without the NaN heights (earthgram2024.run_case24 nan_band.log)."""
    out = set()
    for k, f in SOURCES:
        p = os.path.join(ROOT, "data", "earthgram", "runs", "cmp_g" + f[len("cmp_gram"):], "nan_band.log") if k[0] == "G" else None
        if p and os.path.exists(p):
            out |= {l.split(",")[1] for l in open(p) if l.count(",") >= 1}
    return out


def strata(c):
    lat = c.lat.to_numpy(); m = pd.to_datetime(c.time_utc).dt.month.to_numpy()
    m = np.where(lat < 0, (m + 5) % 12 + 1, m)                       # local season: SH months shifted by 6
    seas = np.select([np.isin(m, (12, 1, 2)), np.isin(m, (3, 4, 5)), np.isin(m, (6, 7, 8))], ["winter", "spring", "summer"], "autumn")
    hr = pd.to_datetime(c.time_utc).dt.hour.to_numpy()
    return {"zone": np.array(["tropics", "mid-lat", "polar"])[RE.zone(c)], "season": seas,
            "hour": np.where((hr >= 6) & (hr < 18), "06-18Z", "18-06Z"), "elev": np.where(c.elev.to_numpy() > 500, ">500m", "<=500m")}


def crps_cells(e, y, sel):
    out = {}
    for v in V:
        cr = EG.crps(e[v][sel], y[v][sel])
        for b, j in BAND.items():
            out[(v, b)] = np.nanmean(cr[:, j], 1)
    return out


def extras(c, y, src, sel, st, base="V2"):
    rng = np.random.default_rng(5)
    cc = {k: crps_cells(e, y, sel) for k, e in src.items()}
    S = {k: g[sel] for k, g in strata(c).items()}
    print("\n### strata: mean CRPS ratio vs base over the 12 var x band cells (each cell its own mean ratio; < 1 = better than " + base + ")")
    rows = []
    for sk, g in S.items():
        for lv in np.unique(g):
            m = g == lv
            r = {"stratum": f"{sk}={lv}", "n": int(m.sum())}
            for k in cc:
                if k != base:
                    r[k] = np.mean([np.nanmean(cc[k][q][m]) / np.nanmean(cc[base][q][m]) for q in cc[base]])
            rows.append(r)
    print(pd.DataFrame(rows).to_string(index=False, float_format="%.3f"))
    print("\n### per cell: CRPS ratio vs base, station-block 95% CI (* = CI excludes 1)")
    rows = []
    for q in cc[base]:
        r = {"cell": f"{q[0]} {q[1]}"}
        b0 = np.nanmean(cc[base][q])
        for k in cc:
            if k != base:
                mm, lo, hi = EG.boot(cc[k][q] - cc[base][q], st[sel], rng, 1000)
                r[k] = f"{1 + mm / b0:.3f}{'*' if lo > 0 or hi < 0 else ' '}"
        rows.append(r)
    print(pd.DataFrame(rows).to_string(index=False))
    print("\n### bias (ensemble mean - truth) per var x band; spread/skill = mean member sd / RMSE of the ensemble mean (1 = matched)")
    rows = []
    for k, e in src.items():
        for v in V:
            for b, j in BAND.items():
                x, yy = e[v][sel][:, :, j], y[v][sel][:, j]
                mu, sd = np.nanmean(x, 1), np.nanstd(x, 1, ddof=1)
                ok = np.isfinite(yy) & np.isfinite(mu)
                rows.append(dict(source=k, cell=f"{v} {b}", bias=np.mean((mu - yy)[ok]), rmse=np.sqrt(np.mean(((mu - yy) ** 2)[ok])),
                                 spread=np.sqrt(np.mean(sd[ok] ** 2)), ss=np.sqrt(np.mean(sd[ok] ** 2)) / np.sqrt(np.mean(((mu - yy) ** 2)[ok]))))
    t = pd.DataFrame(rows)
    for col in ("bias", "ss"):
        print(f"\n{col}:\n" + t.pivot(index="cell", columns="source", values=col).loc[[f"{v} {b}" for v in V for b in BAND]].to_string(float_format="%.3f"))
    print("\n### rank histogram (truth rank among members, 10 bins; ideal 0.10 each): low tail / high tail / middle-4 share per var")
    rows = []
    for k, e in src.items():
        for v in V:
            x, yy = e[v][sel], y[v][sel]
            ok = np.isfinite(yy) & np.isfinite(x).all(1)
            r = ((x < yy[:, None]).sum(1) + 0.5 * (x == yy[:, None]).sum(1))[ok] / x.shape[1]
            h = np.histogram(r, np.linspace(0, 1, 11))[0] / ok.sum()
            rows.append(dict(source=k, var=v, low=h[0], high=h[-1], mid4=h[3:7].sum()))
    print(pd.DataFrame(rows).pivot(index="source", columns="var", values=["low", "high", "mid4"]).to_string(float_format="%.3f"))


def deep(c, y, src, sel, base="V2"):
    """--deep (opt-in): where each source wins or loses against base. Per station (mean ratio over the 12 var x band cells, as strata),
    per height (CRPS ratio at each of the profile heights) and per calendar month."""
    st, mon = c.station.to_numpy()[sel], pd.to_datetime(c.time_utc).dt.month.to_numpy()[sel]
    cr = {k: {v: EG.crps(e[v][sel], y[v][sel]) for v in V} for k, e in src.items()}
    oth = [k for k in src if k != base]

    def cellratio(m):
        return {k: np.mean([np.nanmean(np.nanmean(cr[k][v][m][:, j], 1)) / np.nanmean(np.nanmean(cr[base][v][m][:, j], 1))
                            for v in V for j in BAND.values()]) for k in oth}
    print("\n### deep: per station, mean CRPS ratio vs base over the 12 cells (< 1 = better than " + base + ")")
    rows = [dict(station=s_, n=int((st == s_).sum()), **cellratio(st == s_)) for s_ in np.unique(st)]
    t = pd.DataFrame(rows).sort_values(oth[-1])
    print(t.to_string(index=False, float_format="%.3f"))
    print("stations better than base (ratio < 1): " + ", ".join(f"{k} {int((t[k] < 1).sum())}/{len(t)}" for k in oth))
    print("\n### deep: per height, CRPS ratio vs base (pooled mean CRPS at each height)")
    rows = []
    for i, h in enumerate(H):
        r = {"h_m": int(h)}
        for v in V:
            b0 = np.nanmean(cr[base][v][:, i])
            for k in oth:
                r[f"{k} {v}"] = np.nanmean(cr[k][v][:, i]) / b0
        rows.append(r)
    print(pd.DataFrame(rows).to_string(index=False, float_format="%.3f"))
    print("\n### deep: per calendar month (UTC, both hemispheres pooled), mean ratio over the 12 cells")
    print(pd.DataFrame([dict(month=int(m_), n=int((mon == m_).sum()), **cellratio(mon == m_)) for m_ in np.unique(mon)]).to_string(index=False, float_format="%.3f"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("period", choices=tuple(PERIODS))
    ap.add_argument("--locked", action="store_true", help="needed for 2024 / 2025 (after the DEV run)")
    ap.add_argument("--only", nargs="*", help="sources to load (default all present)")
    ap.add_argument("--base", default="V2")
    ap.add_argument("--drop-repaired", action="store_true",
                    help="sensitivity (opt-in): leave out cases whose GRAM profile went through the NaN-band repair (nan_band.log)")
    ap.add_argument("--deep", action="store_true", help="opt-in: per-station, per-height and per-month ratios vs base")
    a = ap.parse_args()
    assert a.period == "dev" or a.locked, "2024 / 2025 need --locked (after the DEV run)"
    c, y, src = load(a.only)
    assert a.base in src, f"{a.base} not found"
    yr = c.year.to_numpy()
    sel = np.isin(yr, PERIODS[a.period]) & np.logical_and.reduce([np.isfinite(e["T"]).any((1, 2)) for e in src.values()])
    if a.drop_repaired:
        rep = repaired()
        print(f"--drop-repaired: {int((sel & c.case.isin(rep).to_numpy()).sum())} cases out ({len(rep)} repaired in any GRAM run)")
        sel &= ~c.case.isin(rep).to_numpy()
    print(f"CMP {a.period}: {sel.sum()} cases, sources {list(src)}; years {sorted(set(yr[sel]))}")
    st = c.station.to_numpy()
    RE.report(f"CMP_{a.period} vs {a.base}", {a.base: src[a.base], **{k: e for k, e in src.items() if k != a.base}}, y, sel, st, base=a.base, tw=True)
    extras(c, y, src, sel, st, a.base)
    if a.deep:
        deep(c, y, src, sel, a.base)


if __name__ == "__main__":
    main()
