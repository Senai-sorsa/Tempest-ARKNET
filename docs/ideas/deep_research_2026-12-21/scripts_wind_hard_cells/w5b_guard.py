"""Which part of model mean - station climatology is worth shrinking: the fixed part (station x half-year average) or the conditional rest; and does a station deficit repeat.
Factors fitted on b5 (climatology <= 2018), read on DEV (<= 2020), stacks a, b, c. Truth is never used to form the parts."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells")
import wc
C = wc.Clim(); AS = np.round(np.arange(.1, 1.01, .1), 1); O = {}; cells = ("u 1-5", "u 5-12", "v 1-5", "v 5-12")
for tag, last in (("b5", 2018), ("dev", 2020)):
    c, k = wc.cases(tag); q = c[k].reset_index(drop=True); t = pd.DatetimeIndex(q.time_utc); y = wc.bench(tag, tag + "_truth", k); st = q.station.map({n: i for i, n in enumerate(C.names)}).to_numpy(); cm = np.full(y.shape, np.nan)
    for n in range(len(q)):
        x = C.x[C.pool(st[n], t.dayofyear[n], t.hour[n], last, 30)]
        g = np.isfinite(x).sum(0); cm[n] = np.where(g >= 30, np.nanmean(x, 0) if len(x) else np.nan, np.nan)   # per level: at least 30 soundings
    gi = st * 2 + np.isin(t.month, range(4, 10)); O[tag] = [], st, q.year.to_numpy()
    for r in "abc":
        X = wc.bench(tag, f"lr4nf4k_msw3{r}_lqm70s50_sshigh_uv" if tag == "dev" else f"b5_lr4nf4k_msw3{r}", k); m = X.mean(1); dm = np.where(np.isfinite(cm), m - cm, 0);   # no own climatology: nothing is moved, the entry stays in the score
        fx = np.stack([np.nanmean(dm[gi == g], 0) if (gi == g).any() else np.zeros(dm.shape[1:]) for g in range(88)])[gi]
        P = {"base": wc.band(wc.fair(X, y))}
        for nm, d in (("both", dm), ("fixed", fx), ("conditional", dm - fx)):
            for a in AS: P[nm, a] = wc.band(wc.fair(X - (a * d)[:, None], y))
        # mean change of the slope: regress truth - clim on the conditional rest
        O[tag][0].append(P); e = y - cm - fx; w = dm - fx; ok = np.isfinite(e); print(tag, r, "slope of truth on the conditional part", {f"{v} {b}": round(float((e * w)[:, i][:, j][ok[:, i][:, j]].sum() / (w[:, i][:, j][ok[:, i][:, j]] ** 2).sum()), 2) for i, v in enumerate("uv") for b, j in wc.BD.items()}, flush=True)
bo = wc.Boot(O["dev"][1])
for z in cells:
    for nm in ("both", "fixed", "conditional"):
        cv = [np.mean([100 * (np.nanmean(P[nm, a][z]) / np.nanmean(P["base"][z]) - 1) for P in O["b5"][0]]) for a in AS]; a = AS[int(np.argmin(cv))] if min(cv) < 0 else 0
        dv = [np.mean([100 * (np.nanmean(P[nm, b][z]) / np.nanmean(P["base"][z]) - 1) for P in O["dev"][0]]) for b in AS]
        print(f"{z:7s} {nm:12s} b5 best a={a} ({min(cv):+.2f}) -> DEV", "  ".join(bo.txt(P[nm, a][z], P["base"][z]) for P in O["dev"][0]) if a else "no change", "| DEV curve", " ".join(f"{x:+.2f}" for x in dv))
D = {}
for tag in O:
    P, st, yr = O[tag]
    for z in cells:
        b, a = (np.mean([p[n][z] for p in P], 0) for n in ("base", ("both", 1.0)))
        for nm, i in (("all", yr > 0), ("y1", yr == yr.min()), ("y2", yr == yr.max())): D[tag, z, nm] = np.array([100 * np.nanmean((b - a)[i & (st == s)]) / np.nanmean(b[i & (st == s)]) if np.isfinite((b - a)[i & (st == s)]).any() else np.nan for s in range(44)])
print("\nrepeatability of the station deficit in the mean (model mean against station mean, same deviations), 44 stations")
for z in cells:
    r = lambda p, q: (lambda f: f"{np.corrcoef(p[f], q[f])[0, 1]:+.2f}")(np.isfinite(p) & np.isfinite(q)); print(z, "r(b5, DEV)", r(D["b5", z, "all"], D["dev", z, "all"]), " r(2022, 2023)", r(D["dev", z, "y1"], D["dev", z, "y2"]), " r(2019, 2021)", r(D["b5", z, "y1"], D["b5", z, "y2"]))
