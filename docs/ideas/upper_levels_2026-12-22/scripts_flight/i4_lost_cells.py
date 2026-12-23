"""The four cells where Earth-GRAM 2016 / 2026 beats the recipe significantly (map h1): model fault or the weather of two years? Look only, no fit.
A fault of the model must show the same sign of mean error in each year of 2019-21 (fit-set members) AND in 2022 and 2023, and at most stations. Per cell and year: mean error of the member mean (m/s) with a station bootstrap; share of stations with that sign.
Rule set before the run: 'fault' = same sign in at least 4 of 5 years and the pooled 2019-21 range excludes 0 with the DEV sign. Otherwise 'weather of the years'.
Earth-GRAM only as: closer to / further from the balloons than the recipe in the mean, per DEV year."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
H = np.asarray(EG.heights(), float); R = "data/kit/rebuild/"; c, y, _, _ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); b = pd.read_csv(R + "b5_cases.csv"); yb = np.load(R + "b5_truth.npz")
def mm(f, v): return np.load(R + f + ".npz")[v]
z = lambda x, h: (np.nanmean(x[..., h], -1))
def shear(u, v): k = [(i, int(np.argmin(abs(H - H[i] - 1000)))) for i in np.flatnonzero((H >= 12000) & (H <= 17000))]; return np.nanmax(np.stack([np.hypot(u[..., j] - u[..., i], v[..., j] - v[..., i]) for i, j in k], -1), -1)
cells = [("mean u 12-18 km, 35-55 deg, MAM", "u", 12000, 18000, 35, 55, (3, 4, 5)), ("mean v 1-5 km, 55-90 deg, SON", "v", 1000, 5000, 55, 90, (9, 10, 11)), ("speed 5-12 km, 55-90 deg, MAM", "s", 5000, 12000, 55, 90, (3, 4, 5)), ("top 1 km shear 12-18 km, 0-23 deg, MAM", "d", 12000, 18000, 0, 23, (3, 4, 5))]
F = {"fit": "b5_lr4nf4k_msw3a", "dev": "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap", "g16": "dev_gram", "g26": "dev_gram26m"}; M = {k: {v: mm(f, v).astype(np.float32) for v in "uv"} for k, f in F.items()}; print("months are calendar months, southern stations flipped by 6")
def val(q, u, v, h): return z(u, h) if q == "u" else z(v, h) if q == "v" else z(np.hypot(u, v), h) if q == "s" else shear(u, v)
for n, q, a, e, l0, l1, mo in cells:
    h = (H >= a) & (H <= e); print("==", n); keep = []; pooled = {}
    for w, cc, t in (("fit", b, yb), ("dev", c, y)):
        tm = pd.to_datetime(cc.time_utc); m = np.where(cc.lat < 0, (tm.dt.month + 5) % 12 + 1, tm.dt.month); s = (abs(cc.lat) >= l0) & (abs(cc.lat) < l1) & np.isin(m, mo) & (dev if w == "dev" else True); s = s.to_numpy(); yr = tm.dt.year.to_numpy()[s]; st = cc.station.to_numpy()[s]
        T = val(q, t["u"][s].astype(float), t["v"][s].astype(float), h); P = {k: val(q, M[k]["u"][s].astype(float), M[k]["v"][s].astype(float), h).mean(1) for k in ([w] if w == "fit" else ["dev", "g16", "g26"])}; ok = np.isfinite(T) & np.isfinite(np.stack(list(P.values()))).all(0)
        for Y in [*sorted(set(yr[ok])), "all"]:
            k = ok & ((yr == Y) if Y != "all" else True); E = P[w][k] - T[k]; us = np.unique(st[k]); sm = np.array([E[st[k] == u].mean() for u in us]); g = np.random.default_rng(0).integers(0, len(us), (2000, len(us))); lo, hi = np.quantile(sm[g].mean(1), [.025, .975]); r = ""
            if Y != "all": keep.append(E.mean())
            else: pooled[w] = (E.mean(), lo, hi)
            if w == "dev": r = " | mean closer to the balloons than the recipe: " + ", ".join(f"{G} {'yes' if abs((P[G][k] - T[k]).mean()) < abs(E.mean()) else 'no'}" for G in ("g16", "g26"))
            print(f"  {w} {Y}: n {k.sum():3d}, stations {len(us):2d}, model minus balloon {E.mean():+.2f} [{lo:+.2f},{hi:+.2f}] of sd {T[k].std():.2f}, stations with that sign {np.mean(np.sign(sm) == np.sign(E.mean())):.2f}{r}")
    sg = np.sign(pooled["dev"][0]); f = np.sum(np.sign(keep) == sg) >= 4 and np.sign(pooled["fit"][1]) == np.sign(pooled["fit"][2]) == sg; print("  verdict:", "FAULT" if f else "weather of the years")
