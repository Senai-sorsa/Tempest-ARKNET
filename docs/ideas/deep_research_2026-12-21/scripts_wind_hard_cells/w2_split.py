"""Q2 (and the shrink / pool check of Q5). Tuned station climatology against the wind stack, both benches.
Swaps: M model; A model deviations on the climatology mean; C model deviations scaled to the climatology sd per case and height; E climatology deviations on the model mean.
mean part = M - A, spread part = M - C, shape part = C - E (> 0: the model is worse). The mean difference model - climatology is further split into a fixed part
(station x half-year average over the bench) and a conditional rest: 'cond' = CRPS with the rest left out minus CRPS with it (> 0: the rest helps).
Shrink a: mean moved by a (climatology - model); pool w: share w of the members from the climatology. a and w are fitted on b5 (pools <= 2018), read on DEV (pools <= 2020)."""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells")
import wc
from tempest.geo import global_store as gs
t0 = time.time(); C = wc.Clim(); AS = np.round(np.arange(0, 1.01, .1), 1); WS = [0, 20, 40, 60, 80, 100]; out = {}; pts = gs.points(); up = np.unique(np.load(wc.S + "pairs_meta.npz")["point"])
for tag, last in (("b5", 2018), ("dev", 2020)):
    c, k = wc.cases(tag); q = c[k].reset_index(drop=True); t = pd.DatetimeIndex(q.time_utc); y = wc.bench(tag, tag + "_truth", k); st = q.station.map({n: i for i, n in enumerate(C.names)}).to_numpy()
    doy, hr = t.dayofyear.to_numpy(), t.hour.to_numpy(); K = np.full((len(q), 100, 2, len(wc.J)), np.nan, np.float32); cm = np.full(y.shape, np.nan); cs = cm.copy()
    for n in range(len(q)):
        x = C.x[C.pool(st[n], doy[n], hr[n], last, 30)]
        if len(x) < 40: continue   # station too young for an own climatology (SPM00008383 in b5): left out everywhere
        cm[n], cs[n] = np.nanmean(x, 0), np.nanstd(x, 0, ddof=1); g = np.isfinite(x); x = x[g[:, g.mean(0) >= .8].all(1)]   # complete at the levels this station usually reports
        K[n] = x[np.random.default_rng(n).choice(len(x), 100, replace=len(x) < 100)]
    print(tag, "cases without own climatology", int((~np.isfinite(cm).any((1, 2))).sum()))
    y[~np.isfinite(cm) | (np.isfinite(K).sum(1) < 50)] = np.nan; hy = (np.abs((t.month.to_numpy() - 1) % 12 - 5.5) < 3).astype(int); gi = st * 2 + hy; Kd = K - np.nanmean(K, 1, keepdims=True); Ks = np.nanstd(K, 1, ddof=1); rows = []; acc = {}
    for r in "abc":
        X = wc.bench(tag, f"lr4nf4k_msw3{r}_lqm70s50_sshigh_uv" if tag == "dev" else f"b5_lr4nf4k_msw3{r}", k); m = X.mean(1); D = X - m[:, None]; s = X.std(1, ddof=1); dm = m - cm
        fx = np.stack([np.nanmean(dm[gi == g], 0) if (gi == g).any() else np.zeros(dm.shape[1:]) for g in range(88)])[gi]
        f = lambda dev, mu: wc.band(wc.fair(mu[:, None] + dev, y)); M = f(D, m); A = f(D, cm); Cc = f(D * (cs / s)[:, None], m); E = f(Kd * (cs / Ks)[:, None], m)
        P = dict(model=M, clim=f(Kd * (cs / Ks)[:, None], cm), mean=A, spread=Cc, shape=E, nocond=f(D, cm + fx), nofixed=f(D, m - fx), **{f"a{a}": f(D, m - a * dm) for a in AS[1:]},
                 **{f"w{w}": wc.band(wc.fair(np.concatenate([X[:, w:], K[:, :w]], 1), y)) for w in WS[1:]})
        for n in P:
            for z in M: acc[n, z] = acc.get((n, z), 0) + P[n][z] / 3
            if r != "a" or tag == "b5": continue
        if tag == "dev": out[r] = P
        bi = wc.band((y - m) ** 2 / s ** 2)
        print(tag, r, "z2 (misfit^2 / member variance)", {z: round(float(np.nanmean(bi[z])), 3) for z in bi}, round(time.time() - t0), "s", flush=True)
    out[tag] = acc, q, st, hy
    lat = q.lat.to_numpy(); lo = q.lon.to_numpy(); r_ = np.pi / 180; den = np.array([(np.arccos(np.clip(np.sin(a * r_) * np.sin(pts["lat"][up] * r_) + np.cos(a * r_) * np.cos(pts["lat"][up] * r_) * np.cos((b - pts["lon"][up]) * r_), -1, 1)) * 6371 < 1000).sum() for a, b in zip(lat, lo)])
    win = np.where(lat >= 0, (t.month.to_numpy() % 12 < 6) & (t.month.to_numpy() != 6) & ~np.isin(t.month, [4, 5]), np.isin(t.month, [5, 6, 7, 8, 9, 10])); win = np.where(lat >= 0, np.isin(t.month, [11, 12, 1, 2, 3, 4]), win)
    G = {"all": np.ones(len(q), bool), "tropics": abs(lat) < 23.5, "mid N": (lat >= 23.5) & (lat < 60), "mid S": (lat <= -23.5) & (lat > -60), "polar N": lat >= 60, "polar S": lat <= -60, "winter half": win, "summer half": ~win,
         "< 15 stations in 1000 km": den < 15, "15-40": (den >= 15) & (den < 40), ">= 40": den >= 40, "00 UTC": np.isin(t.hour, [23, 0, 1]), "12 UTC": np.isin(t.hour, [11, 12, 13])}
    print(f"\n{tag}: % of the group's own model CRPS, > 0 = model worse than its station climatology (pools <= {last}); mean of a, b, c")
    for z in ("u 1-5", "u 5-12", "v 1-5", "v 5-12"):
        a = lambda n: acc[n, z]; T = {}
        for g, i in G.items():
            bo = wc.Boot(st[i]); b = np.nanmean(a("model")[i]); d = lambda p, q_: f"{100 * np.nanmean((a(p) - a(q_))[i]) / b:+.2f}"
            lo_, mi, hi_ = (lambda e: (-e[2], -e[0], -e[1]))(bo.rel(a("clim")[i], a("model")[i])); T[g] = dict(n=int(i.sum()), st=len(np.unique(st[i])), total=f"{mi:+.2f} [{lo_:+.2f},{hi_:+.2f}]", mean=d("model", "mean"), spread=d("model", "spread"), shape=d("spread", "shape"), cond=d("nocond", "model"), fixed_cost=d("model", "nofixed"))
        print(z + "\n" + pd.DataFrame(T).T.to_string())
print("\nstation deficits: does a loss to the own climatology repeat? correlation over 44 stations of 100 (model - clim) / model, b5 against DEV; and DEV 2022 against 2023")
ab, qb, sb, _ = out["b5"]; ad, qd, sd, _ = out["dev"]
sm = lambda a, z, s, i=None: np.array([(lambda j: 100 * np.nanmean((a["model", z] - a["clim", z])[j]) / np.nanmean(a["model", z][j]))((s == n) & (True if i is None else i)) for n in range(44)])
for z in ("u 1-5", "u 5-12", "v 1-5", "v 5-12"):
    p, r, y1, y2 = sm(ab, z, sb), sm(ad, z, sd), sm(ad, z, sd, (qd.year == 2022).to_numpy()), sm(ad, z, sd, (qd.year == 2023).to_numpy()); o = np.argsort(-r)
    print(f"{z}: r(b5, DEV) {np.corrcoef(p, r)[0, 1]:+.2f}  r(2022, 2023) {np.corrcoef(y1, y2)[0, 1]:+.2f}  sd of DEV deficits {r.std():.1f} | worst " + ", ".join(f"{C.names[i][-5:]} {r[i]:+.1f} (b5 {p[i]:+.1f})" for i in o[:6]) + " | best " + ", ".join(f"{C.names[i][-5:]} {r[i]:+.1f} (b5 {p[i]:+.1f})" for i in o[-3:]))
print("\nshrink and pool, factor fitted on b5, read on DEV (stack a, b, c), % [95 %]")
bo = wc.Boot(sd)
for z in ("u 1-5", "u 5-12", "v 1-5", "v 5-12"):
    for nm, gr in (("a", [f"a{a}" for a in AS[1:]]), ("w", [f"w{w}" for w in WS[1:]])):
        cv = [np.nanmean(ab[n, z]) / np.nanmean(ab["model", z]) * 100 - 100 for n in gr]; j = int(np.argmin(cv)); dv = [np.nanmean(ad[n, z]) / np.nanmean(ad["model", z]) * 100 - 100 for n in gr]
        print(f"{z} {nm}: b5 best {gr[j]} ({cv[j]:+.2f}) -> DEV " + " ".join(bo.txt(out[r][gr[j]][z], out[r]["model"][z]) for r in "abc") + " | DEV curve " + " ".join(f"{x:+.2f}" for x in dv))
print(round(time.time() - t0), "s")
