"""S2: does the size of SABER's short T waves at 40-60 km depend on the MERRA-2 wind and stability of the same place and hour? usage: s2_saber.py <pairs dir>
SABER is not used by MERRA-2 (MLS T is, above 5 hPa, from 2004), so the predictor cannot hold the wave being measured except where MERRA-2 truly has it.
Size: log mean square of the 3 km second difference of SABER T minus that of MERRA-2 T, centres 40-60 km (stratopause bend taken out).
Base: 10 deg latitude x month + solar hour (the fixed map). Sets: below (u, v, N at 18-34 km), column (18-60 km, slopes, open share), column + mountains (longitude waves).
Fit 2002-14, judge 2015-21; 2022-23 looked at only. Control other: MERRA-2 column of another day, same 10 deg band and month (refitted, 3 shuffles). Ranges: whole days.
Ceiling: covariance of the base's errors of two neighbours on the orbit = the part of the size shared by a region, free of sampling noise.
RULE (before the run): HOLDS if R2(own) - R2(other) >= .05 on 2015-21 with its range above 0; STOP if < .02. Also printed: size (as a factor on the sd) at the 5 and 95 %
points of the prediction. If that span is under 1.25 the rule cannot matter for a draw whatever R2 is."""
import sys, numpy as np
g = np.load(sys.argv[1] + "/pairs.npz"); T, X, la, lo, day, hr, pair = (g[k] for k in "T X lat lon day hr pair".split()); nf = ~np.isfinite(X).all(1); print("MERRA-2 levels missing, share by level from 18 km:", nf.mean(0).round(4)); bad = nf[:, :27].any(1); u_, k_ = np.unique(pair, return_inverse=True); bad = np.bincount(k_, bad)[k_] > 0; print("profiles dropped (missing below 71 km, with neighbour)", bad.sum(), "of", len(bad)); T, X, la, lo, day, hr, pair = (q[~bad] for q in (T, X, la, lo, day, hr, pair))
for k in range(27, 30): q = ~np.isfinite(X[:, :, k]); X[:, :, k][q] = X[:, :, k - 1][q]   # top missing: hold the level below (matters only for the 60-74 km look)
Z = np.arange(20, 86); zm = np.arange(18, 77, 2.); n = len(T); rng = np.random.default_rng(1)
dt = day.astype("datetime64[D]"); yr = dt.astype("datetime64[Y]").astype(int) + 1970; mo = dt.astype("datetime64[M]").astype(int) % 12; tr, te, dv = yr <= 2014, (yr >= 2015) & (yr <= 2021), yr >= 2022
gp = 6356.766 * Z / (6356.766 + Z); from scipy.interpolate import CubicSpline
D = np.empty((n, 0)); w = np.empty((n, 60), np.float32)
for a in range(0, n, 20000): s = slice(a, a + 20000); q = T[s] - CubicSpline(zm, X[s, 0], axis=1)(np.clip(gp, 18, 76)); w[s] = q[:, :-6] - 2 * q[:, 3:-3] + q[:, 6:]
zc = Z[3:-3]; size = lambda a, b: np.log((np.clip(w[:, (zc >= a) & (zc <= b)], -40, 40) ** 2).mean(1)); Y = np.stack([size(40, 60), size(30, 40), size(60, 74)], 1)
T_, U, V = (X[:, i].astype(float) for i in range(3)); bd = lambda A, a, b: A[:, (zm >= a) & (zm <= b)].mean(1); N2 = 9.8 / T_[:, 1:-1] * ((T_[:, 2:] - T_[:, :-2]) / 4000 + .0098); zn = zm[1:-1]; nb = lambda a, b: N2[:, (zn >= a) & (zn <= b)].mean(1) * 1e4
BL, BH = [(18, 20), (24, 26), (30, 34)], [(38, 42), (48, 52), (56, 60)]
def feat(b): u, v = [bd(U, *x) for x in b], [bd(V, *x) for x in b]; return u + v + [np.hypot(p, q) for p, q in zip(u, v)] + [nb(*x) for x in b]
az = np.arange(8) * np.pi / 4; al = U[:, :22, None] * np.cos(az) + V[:, :22, None] * np.sin(az); rise = np.maximum.accumulate(al - al[:, :1], 1); op = [np.exp(-rise[:, k] / 15).mean(1) for k in (8, 16)]; sh = [np.hypot(U[:, k + 5] - U[:, k], V[:, k + 5] - V[:, k]) for k in (0, 6, 11, 16)]; sg = [(U[:, 3] * U[:, k] < 0) * 1. for k in (11, 16)]
FB = np.stack(feat(BL), 1); FC = np.column_stack([FB] + feat(BH) + op + sh + sg); NC = [f"{a}{h}" for h_ in ((19, 25, 32), (40, 50, 58)) for a in ("u", "v", "speed", "N2 ") for h in h_] + ["open34", "open50", "change18-28", "change30-40", "change40-50", "change50-60", "reversal20-40", "reversal20-50"]
lb = np.clip(((la + 90) // 10).astype(int), 0, 17); h = 2 * np.pi * ((hr + lo / 15) % 24) / 24; C = np.eye(216, dtype=np.float32)[lb * 12 + mo]; C = np.column_stack([C] + [f(k * h) * m for k in (1, 2) for f in (np.sin, np.cos) for m in (np.ones(n), abs(la) < 30)]).astype(np.float32); reg = np.stack([abs(la) < 25, la >= 25, la <= -25], 1)
def inter(M): M = np.clip((M - M[tr].mean(0)) / M[tr].std(0), -4, 4); M = np.column_stack([M, M ** 2 - 1]).astype(np.float32); return np.concatenate([M * reg[:, [q]] for q in range(3)], 1)
def pred(M, y):
    F = C if M is None else np.column_stack([C, M]); it = np.flatnonzero(tr); mu = y[it].mean(0); G = 5 * np.eye(F.shape[1]); B = 0
    for q in range(0, len(it), 20000): f = F[it[q:q + 20000]].astype(float); G += f.T @ f; B = B + f.T @ (y[it[q:q + 20000]] - mu)
    return F @ np.linalg.solve(G, B) + mu
def R2(e0, e1, m, e2=None):
    u, k = np.unique(day[m], return_inverse=True); f = lambda x: np.bincount(k, x[m] ** 2); a, b, d = f(e0), f(e1), f(e0 if e2 is None else e2); W = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), 1000); return "%.3f [%.3f, %.3f]" % ((d - b).sum() / a.sum(), *np.percentile(W @ (d - b) / (W @ a), [2.5, 97.5]))
def shuf(M):
    o = M.copy(); key = (lb * 12 + mo) * 2 + te
    for q in np.unique(key): a = np.flatnonzero(key == q); o[a] = M[rng.permutation(a)]
    return o
lon = 2 * np.pi * lo / 360; ML = np.concatenate([np.stack([f(k * lon) for k in (1, 2, 3, 4) for f in (np.sin, np.cos)], 1) * (lb == b)[:, None] for b in range(18)], 1)
p0 = pred(None, Y); e0 = Y - p0; print("profiles fit / judge / look", tr.sum(), te.sum(), dv.sum()); o = np.argsort(pair, kind="stable"); a, b = o[::2], o[1::2]; assert (pair[a] == pair[b]).all()
zones = (("all", abs(la) < 91), ("|lat|<15", abs(la) < 15), ("15-40", (abs(la) >= 15) & (abs(la) < 40)), ("|lat|>=40", abs(la) >= 40))
P = {}; S3 = [shuf(FC) for _ in range(3)]
for nm, M in (("below", inter(FB)), ("column", inter(FC)), ("longitude waves only", ML), ("column + longitude waves", np.column_stack([inter(FC), ML]))): P[nm] = pred(M, Y)
O = {"below": [pred(inter(s[:, :FB.shape[1]]), Y) for s in S3], "column": [pred(inter(s), Y) for s in S3]}
for j, t in enumerate(("40-60 km", "30-40 km (look)", "60-74 km (look)")):
    print(f"\n== {t}: sd of log size {Y[te, j].std():.2f}, base R2 {1-(e0[te, j]**2).mean()/Y[te, j].var():.2f}")
    for zn_, m0 in zones if j == 0 else zones[:1]:
        m = te & m0; k = m[a]; c = np.cov(e0[a[k], j], e0[b[k], j]); ce = c[0, 1] / e0[m, j].var(); print(f" {zn_}: left after base sd {e0[m, j].std():.2f}, ceiling {ce:.2f}")
        for nm in P:
            e1 = Y[:, j] - P[nm][:, j]; s = f"   {nm:25s} R2 own {R2(e0[:, j], e1, m)}"; f = np.exp((P[nm] - p0)[m, j] / 2)
            if nm in O: es = np.sqrt(np.mean([(Y[:, j] - q[:, j]) ** 2 for q in O[nm]], 0)); s += f" other {R2(e0[:, j], es, m)} own - other {R2(e0[:, j], e1, m, es)}"
            print(s, "| size factor 5/95 %% points %.2f %.2f" % tuple(np.percentile(f, [5, 95])))
    print("   2022-23 look, column", R2(e0[:, j], Y[:, j] - P["column"][:, j], dv))
one = sorted(((1 - ((Y[:, 0] - pred(inter(FC[:, [q]]), Y[:, :1])[:, 0])[te] ** 2).sum() / (e0[te, 0] ** 2).sum(), NC[q]) for q in range(FC.shape[1])), reverse=True)[:8]; print("\nbest single terms, 40-60 km:", ", ".join("%s %.3f" % (b_, a_) for a_, b_ in one))
