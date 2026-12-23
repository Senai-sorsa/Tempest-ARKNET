"""Why w2 and w5 disagree on the shrink: w2 drops levels where fewer than 50 of 100 sampled climatology profiles have a value, w5 keeps them. DEV, stack a, shrink a = 0.6 on v, 0.4 on u."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells")
import wc
C = wc.Clim(); c, k = wc.cases("dev"); q = c[k].reset_index(drop=True); t = pd.DatetimeIndex(q.time_utc); y = wc.bench("dev", "dev_truth", k); st = q.station.map({n: i for i, n in enumerate(C.names)}).to_numpy()
cm = np.full(y.shape, np.nan); fr = cm.copy(); nn = cm.copy()
for n in range(len(q)):
    x = C.x[C.pool(st[n], t.dayofyear[n], t.hour[n], 2020, 30)]; g = np.isfinite(x); cm[n] = np.nanmean(x, 0); fr[n] = g.mean(0); nn[n] = g.sum(0)
X = wc.bench("dev", wc.STACK[0], k); dm = X.mean(1) - cm; a = np.array([.4, .6])[None, :, None]; F0 = wc.fair(X, y); F1 = wc.fair(X - (a * dm)[:, None], y); bo = wc.Boot(st); ok = np.isfinite(F0) & np.isfinite(F1)
print("entries", ok.sum(), "with clim fraction < 0.5:", (ok & (fr < .5)).sum(), "< 0.8:", (ok & (fr < .8)).sum(), "fewer than 30 soundings:", (ok & (nn < 30)).sum())
for nm, w in (("all", ok), ("fraction >= .5", ok & (fr >= .5)), ("fraction >= .8", ok & (fr >= .8)), ("n >= 30", ok & (nn >= 30))):
    A, B = np.where(w, F1, np.nan), np.where(w, F0, np.nan); print(f"{nm:15s}", {z: bo.txt(wc.band(A)[z], wc.band(B)[z]) for z in ("u 1-5", "v 1-5", "u 5-12", "v 5-12")})
w = ok & (fr < .5)
for s in np.unique(st[w.any((1, 2))]): j = st == s; print(C.names[s], "heights", wc.h[w[j].any((0, 1))].astype(int), "cases", int(w[j].any((1, 2)).sum()), "clim n median", np.median(nn[j][w[j]]), "mean |dm|", np.abs(dm[j][w[j]]).mean().round(2), "CRPS before/after", F0[j][w[j]].mean().round(2), F1[j][w[j]].mean().round(2), "| truth mean u,v", [np.nanmean(np.where(w[j], y[j], np.nan)[:, i]).round(1) for i in (0, 1)], "clim", [np.nanmean(np.where(w[j], cm[j], np.nan)[:, i]).round(1) for i in (0, 1)], "model", [np.nanmean(np.where(w[j], X.mean(1)[j], np.nan)[:, i]).round(1) for i in (0, 1)])
