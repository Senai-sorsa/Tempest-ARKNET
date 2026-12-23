"""Part 1b. How does an error at 16-18 km travel up? No pass rule (measurement). Labels fixed before running:
 A  net wrong about real tops   if the slope of (balloon - net mean) on the top anomaly is outside +-0.05 (val 2019-21 far stations; not in the net's comparison set, but the net was trained on such stations to 2020)
 B  climatology draw treated as observation (error in variables) if the calibration slope balloon ~ ensemble mean (both minus station climatology) is < 0.9 and falls with height
 C  mean error copied up  if station-mean chain error at z regresses on station-mean error at 18 km with slope > the oracle's own transfer
Usage: issue2_slopes.py a|b|c (seed)"""
from co import *
s = sys.argv[1]
def an(x, st): # remove station means
    u, g = np.unique(st, return_inverse=True); m = np.isfinite(x); return x - (np.bincount(g, np.where(m, x, 0), len(u)) / np.maximum(np.bincount(g, m, len(u)), 1))[g]
def slope(x, y, st):
    m = np.isfinite(x) & np.isfinite(y); x, y, q = x[m], y[m], st[m]
    if len(x) < 40: return "   n/a          "
    u, g = np.unique(q, return_inverse=True); w = np.random.default_rng(0).multinomial(len(u), np.ones(len(u)) / len(u), 500); f = lambda a: np.bincount(g, a, len(u))
    n, sx, sy, xx, xy = f(np.ones(len(x))), f(x), f(y), f(x * x), f(x * y); h = lambda w: ((w @ xy) - (w @ sx) * (w @ sy) / (w @ n)) / ((w @ xx) - (w @ sx) ** 2 / (w @ n)); return "%+.2f[%+.2f,%+.2f]" % (h(np.ones(len(u))), *np.percentile(h(w), [2.5, 97.5]))
hs = [19, 20, 22, 24, 26, 28, 30, 32]; J = [int(np.flatnonzero(ZE == h)[0]) for h in hs]
print("== response of the net mean to a uniform +1 K / +5 m/s at 16-18 km, share of the input still present at each height; and to 18 km only (val rows)")
d = big("val"); q = SE.qbo_at(TAB, d["t"]); from tempest.output.strat_ext import features
def mu(top): return EXT.predict(features(d["lat"], d["lon"], d["t"], d["elev"], top, q))[0].reshape(-1, 3, E) + np.stack([top[v][:, 2] for v in VARS], 1)[:, :, None]
top = {v: d["A"][:, i, 6:9].astype(float) for i, v in enumerate(VARS)}; m0 = mu(top); lb = lat_band(d["lat"])
for i, (v, dx) in enumerate((("u", 5.), ("v", 5.), ("T", 2.))):
    for nm, w in (("16-18 all", [1, 1, 1]), ("18 only", [0, 0, 1])):
        R = (mu({k: top[k] + (dx * np.array(w) if k == v else 0) for k in VARS})[:, i] - m0[:, i]) / dx
        for b in range(3): print(f"{v} {nm:9s} {BN[b]:6s} " + " ".join(f"{h}:{R[lb == b][:, j].mean():+.2f}" for h, j in zip(hs, J)))
print("\n== A: slope of (balloon - net mean) on the top 16-18 mean anomaly, own balloon top, val 2019-21")
for i, v in enumerate(VARS):
    x = an(top[v].mean(1), d["s"])
    for b in range(3):
        m = lb == b; print(f"{v} {BN[b]:6s} " + " ".join(f"{h}:{slope(x[m], (d['A'][:, i, 9 + j] - m0[:, i, j])[m], d['s'][m])}" for h, j in zip(hs, J)))
F = big("fit", True)
for nm in ("b5", "dev"):
    c, X, tp, ot, oe, B = cases(nm, s); K = np.nanmean(clim_cols(c, F), 1); S = ext(c, tp, 11); O = ext(c, {v: np.repeat(ot[v][:, None], 100, 1) for v in VARS}, 11); st = c.station.to_numpy(); lb2 = lat_band(c.lat)
    print(f"\n== {nm} {s} B: slope balloon anomaly ~ ensemble-mean anomaly (station-season climatology removed); 1 = ensemble mean deserves its weight. 16-18 first"); 
    for i, v in enumerate(VARS):
        for b in range(3):
            m = lb2 == b; k = K[:, i]; r = [f"16-18:{slope((tp[v].mean((1, 2)) - k[:, 6:9].mean(1))[m], (ot[v].mean(1) - k[:, 6:9].mean(1))[m], st[m])}"]
            r += [f"{h}:{slope((S[v].mean(1)[:, j] - k[:, 9 + j])[m], (oe[v][:, j] - k[:, 9 + j])[m], st[m])}" for h, j in zip(hs, J)]; print(f"{v} {BN[b]:6s} " + " ".join(r))
    print(f"== {nm} {s} C: single-case transfer: slope of chain mean error at z on its error at 18 km | same for station means (n=44)")
    for i, v in enumerate(VARS):
        e0 = tp[v].mean(1)[:, 2] - ot[v][:, 2]; u, g = np.unique(st, return_inverse=True)
        r1 = [f"{h}:{slope(e0, S[v].mean(1)[:, j] - oe[v][:, j], st)}" for h, j in zip(hs, J)]; print(v, "case   ", " ".join(r1))
        r2 = []
        for h, j in zip(hs, J):
            e = S[v].mean(1)[:, j] - oe[v][:, j]; f = np.isfinite(e); N = np.bincount(g[f], minlength=len(u)); a, bb = np.bincount(g[f], e0[f], len(u)) / np.maximum(N, 1), np.bincount(g[f], e[f], len(u)) / np.maximum(N, 1); w = N >= 6
            r2.append(f"{h}:r{np.corrcoef(a[w], bb[w])[0, 1]:+.2f} sl{np.polyfit(a[w], bb[w], 1)[0]:+.2f} (sd {a[w].std():.2f}->{bb[w].std():.2f})")
        print(v, "station", " ".join(r2))
    print(f"== {nm} {s} actual input error -> output: rms of (chain mean - oracle mean) by height, and share of chain mean's error variance it explains")
    for i, v in enumerate(VARS):
        dd = S[v].mean(1) - O[v].mean(1); r = []
        for h, j in zip(hs, J): e = S[v].mean(1)[:, j] - oe[v][:, j]; f = np.isfinite(e); r.append(f"{h}:{np.sqrt((dd[f, j] ** 2).mean()):.2f} ({1 - np.nanmean((O[v].mean(1)[:, j] - oe[v][:, j]) ** 2) / np.nanmean(e ** 2):+.0%})")
        print(v, f"18:{np.sqrt(((tp[v].mean(1) - ot[v])[:, 2] ** 2).mean()):.2f}", " ".join(r))
