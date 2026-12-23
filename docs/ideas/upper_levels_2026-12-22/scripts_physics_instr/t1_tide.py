"""Idea 21: the served wind has no hour of day. Add the 24 h tide (MERRA-2 1991-2021, half of 00 minus 12 UTC, wave 1 in longitude) to it.
Judge: rocketsondes 1969-88 (never in any fit). Served v = MLS climatology layer + (34 km rocket value + 6 m/s error) fading over 30 km.
Spread: honest constant per level = rms error of the served arm on ODD years, scored on EVEN years, one common sd for both arms.
RULE (before the run): v at 36-70 km, |lat| >= 15: CRPS lower, station-month CI < 0, better at >= 80 % of stations with >= 200 soundings.
Same for |lat| < 15 (5 stations). BREAKTHROUGH >= 5 %. Size check: slope of rocket v on the tide, both as departures from their
station x month mean (so only the hour of day counts), must lie in 0.5-1.5. u: only the slope is reported.
Repair allowed: one (scale by latitude band, fitted on odd years, scored on even)."""
from rk import *
from w1_wind import layer
d = rockets(); n = len(d["lat"]); z = d["z"] * 1e3; print("soundings", n)
at = lambda a: np.stack([np.interp(ZG, z, r, left=np.nan, right=np.nan) for r in a])
at34 = lambda a: np.array([np.interp(uf.geometric(34e3), z, r) for r in a])
odd = d["year"] % 2 == 1; q = bi(36, 70); aL = np.abs(d["lat"])
clu = np.unique(np.char.add(np.char.add(d["st"], "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
ZN = [("<15", aL < 15), ("15-30", (aL >= 15) & (aL < 30)), ("30-50", (aL >= 30) & (aL < 50)), (">=50", aL >= 50), (">=15", aL >= 15)]
for var in ("V", "U"):
    f, A = tide(var); amp = np.hypot(A[..., 0], A[..., 1]).mean(0)
    print(f"\n{var} tide amplitude (year mean of months), rows km 40 50 60 70 76, columns lat -40 -20 -8 0 8 20 30 40 60")
    for k in (40, 50, 60, 70, 76): print("  ", k, " ".join("%5.1f" % amp[(k - 18) // 2, int((x + 90) / 2)] for x in (-40, -20, -8, 0, 8, 20, 30, 40, 60)))
    y = at(d[var]); W = f(d["month"], d["lat"], d["lst"])[:, uf.OUT_K]; W = np.where(np.isfinite(W), W, 0)
    g = np.unique(np.char.add(np.char.add(d["st"], "_"), d["month"].astype(str)), return_inverse=True)[1]
    def an(a, o):                                            # departure from the station x month mean
        c = np.zeros((g.max() + 1, a.shape[1])); m = c.copy(); np.add.at(c, g, np.where(o, a, 0)); np.add.at(m, g, o); return a - (c / np.maximum(m, 1))[g]
    o = np.isfinite(y); ya, Wa = an(np.where(o, y, 0), o), an(W, o)
    for nm, s in ZN:
        out = []
        for B in BANDS:
            b = bi(*B); num = (np.where(o, ya * Wa, 0)[:, b]).sum(1); den = (np.where(o, Wa * Wa, 0)[:, b]).sum(1); c = clu[s]; k = c.max() + 1
            N, D = np.bincount(c, num[s], k), np.bincount(c, den[s], k); u = np.unique(c); rng = np.random.default_rng(0)
            r = [N[i].sum() / D[i].sum() for i in (rng.choice(u, len(u)) for _ in range(300))]; out.append("%5.2f [%5.2f,%5.2f]" % (N.sum() / D.sum(), *np.percentile(r, [2.5, 97.5])))
        print(f"  {var} slope rocket on tide, hour-of-day only, lat {nm:6s} n {s.sum():5d}", " | ".join(out), flush=True)
    if var == "U": continue
    kn = at34(d[var]); ok = np.isfinite(kn); knot = np.where(ok, kn, 0) + 6.0 * np.random.default_rng(0).standard_normal(n)
    dd = {k: d[k] for k in ("lat", "lon", "month")}; L, keep = layer(dd, "v", knot); o = o & ok[:, None]
    W34 = f(d["month"], d["lat"], d["lst"])[:, uf.K34][:, None]; Wt = W - W34 * keep       # knot already carries its own tide
    sc = np.zeros((n, 1))
    for nm, s in ZN[:4]:
        h = s & odd; a, b = np.where(o, y - L, 0)[h][:, q], np.where(o, Wt, 0)[h][:, q]; sc[s] = (a * b).sum() / (b * b).sum(); print("  scale fitted on odd years", nm, "%.2f" % sc[s][0, 0])
    E = {"served": L, "tide x1": L + Wt, "tide x scale": L + sc * Wt}
    for nm, s in ZN:
        sd = np.sqrt(np.nanmean(np.where(o, y - L, np.nan)[s & odd] ** 2, 0)); e = s & ~odd
        C = {k: np.where(o[e], crps_g(y[e], m[e], sd), np.nan) for k, m in E.items()}; P = {k: np.nanmean(v[:, q], 1) for k, v in C.items()}
        print(f"\n v lat {nm} even years n {e.sum()} served rms", " ".join("%.1f" % np.sqrt(np.nanmean(np.where(o, y - L, np.nan)[e][:, bi(*B)] ** 2)) for B in BANDS))
        for k in list(E):
            bias = " ".join("%5.1f" % np.nanmean(np.where(o, E[k] - y, np.nan)[e][:, bi(*B)]) for B in BANDS)
            S = [x for x in np.unique(d["st"][e]) if (d["st"][e] == x).sum() >= 100]; r = [np.nanmean(P[k][d["st"][e] == x]) / np.nanmean(P["served"][d["st"][e] == x]) < 1 for x in S]
            print(f"  {k:13s} %6.2f %% [%6.2f, %6.2f] |" % boot_ratio(P[k], P["served"], clu[e]), " ".join("%6.1f" % (100 * np.nanmean(C[k][:, bi(*B)]) / np.nanmean(C["served"][:, bi(*B)]) - 100) for B in BANDS), "| bias", bias, "| stations better %d/%d" % (sum(r), len(r)), flush=True)
