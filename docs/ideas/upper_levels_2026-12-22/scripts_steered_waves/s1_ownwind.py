"""S1 decisive test: does the wave energy of a rocket column at 40-60 km depend on that column's OWN wind? usage: s1_ownwind.py <scratch dir>
Energy: log of the mean square of the 3 km second difference of u and v on 1 km levels, centres 40-60 km (peak at 6 km wavelength), rocket noise removed.
Base (what is removed): station x (year, half-year waves), sensor, trend. Judged by leaving out whole years (2-year blocks), all rockets 1969-88.
Sets  below  band means 23-27 and 30-35 km of u, v: speeds, turning, change, reversal, stability 25-35 km. No level above 35 km.
      column below + straight-line fit of u, v over 40-60 km (speed, slope), reversals and largest rise of the wind on the way up from 25 km.
Controls  other  same set taken from another column of the same station and calendar month (refitted, 5 shuffles)
          near   same set taken from another launch at the same station 12 h to 3.5 days away (waves gone, weather still there): the leak test
          sim    own set, but energies from simulated columns: smooth served mean + fixed-size SABER wave, and the same with a random size per column
R2 = share of the base's squared error removed in years not used. Ceiling = link between u energy and v energy after the base (shared, real size changes).
RULE (before the run), |lat| >= 15, either set: HOLDS if R2(own) - R2(other) >= .05 with its 95 % range above 0, AND the near-launch set keeps at least
half of that gain on the same rows, AND the fixed-size simulation shows less than a quarter of it. STOP the line if R2(own) - R2(other) < .02.
In between: weak, go on to SABER only."""
import sys, os, numpy as np
S = os.path.abspath(sys.argv[1]); r = dict(np.load(S + "/gs/rock.npz")); z = np.load(S + "/sw/prof.npz"); P = z["P"].astype(float); t = z["t"]; W = np.load(S + "/sw/sheet2.npz")["W_s2"]
st = np.char.strip(r["st"].astype(str)); al = abs(r["lat"]); n = len(st); rng = np.random.default_rng(1); zz = np.arange(20, 91.); ix = np.arange(20, 41)
NO = 1.5 * np.exp(.027 * (zz - 40)); nv = (4 * NO[ix] ** 2 + NO[ix - 3] ** 2 + NO[ix + 3] ** 2).mean()
def energy(X, noise=True):
    """X (n, 2, 71) -> raw mean squares (n, 2)"""
    d = X[..., ix - 3] - 2 * X[..., ix] + X[..., ix + 3]; k = np.isfinite(d); s = 1.4826 * np.nanmedian(abs(d), (0,)); d = np.where(abs(d) < 8 * s, d, np.nan); return np.where(np.isfinite(d).sum(-1) >= 17, np.nanmean(d ** 2, -1), np.nan)
lg = lambda e: np.log(np.maximum(e - nv, .15 * e))
bm = lambda X, a, b: np.nanmean(X[..., a - 20:b - 19], -1)
def feats(X, T):
    lo, hi = bm(X, 23, 27), bm(X, 30, 35); tl, th = bm(T, 24, 26), bm(T, 33, 35); th = np.where(np.isfinite(th - tl), th - tl, np.nanmedian(th - tl)); sp = lambda a: np.hypot(a[:, 0], a[:, 1])
    B = [lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1], sp(lo), sp(hi), sp(hi - lo), sp(lo) ** 2, sp(hi) ** 2, np.clip((lo * hi).sum(1) / (sp(lo) * sp(hi) + 5), -1, 1), th]
    zc = zz[20:41] - 50; Y = X[..., 20:41]; k = np.isfinite(Y); Y0 = np.where(k, Y, 0); c = k.sum(-1); mz = (k * zc).sum(-1) / c; my = Y0.sum(-1) / c; sl = (Y0 * (zc - mz[..., None])).sum(-1) / (k * (zc - mz[..., None]) ** 2).sum(-1); m0 = my - sl * mz
    path = np.stack([lo, hi, m0 - 5 * sl, m0 + 5 * sl], -1); az = np.arange(8) * np.pi / 4; a = path[:, 0, :, None] * np.cos(az) + path[:, 1, :, None] * np.sin(az); rise = (a - a[:, :1]).max(1); blk = np.exp(-np.maximum(rise, 0) / 15).mean(1)
    return np.stack(B, 1), np.stack(B + [m0[:, 0], m0[:, 1], sp(m0), sp(m0) ** 2, sp(sl), sp(sl) ** 2, blk, rise.max(1), (lo[:, 0] * m0[:, 0] < 0) * 1., m0[:, 0] * sl[:, 0]], 1)
E = lg(energy(P[:, :2])); FB, FC = feats(P[:, :2], P[:, 2]); ok = np.isfinite(E).all(1) & np.isfinite(FC).all(1); cnt = {s: (ok & (st == s)).sum() for s in np.unique(st)}; ok &= np.array([cnt[s] >= 100 for s in st])
yr = r["year"]; blk = (yr - 1969) // 2; ph = 2 * np.pi * r["doy"] / 365.25; H = np.stack([np.ones(n), np.cos(ph), np.sin(ph), np.cos(2 * ph), np.sin(2 * ph)], 1)
D = np.concatenate([(st == s)[:, None] * H for s in cnt if cnt[s] >= 100], 1); sen = np.char.strip(r["wsen"].astype(str)); D = np.concatenate([D] + [(sen == s)[:, None] * 1. for s in np.unique(sen) if ((sen == s) & ok).sum() >= 100] + [((yr - 1978) / 10)[:, None], ], 1)
cl = np.unique(np.char.add(np.char.add(st, "_"), (yr * 12 + r["month"]).astype(str)), return_inverse=True)[1]; cm = np.unique(np.char.add(np.char.add(st, "_"), r["month"].astype(str)), return_inverse=True)[1]
def cv(rows, y, X=None, lam=30.):
    """prediction for rows, each 2-year block from the others"""
    A = D[rows]
    if X is not None: X = X[rows]; X = np.clip((X - X.mean(0)) / X.std(0), -4, 4); tr = (al[rows] >= 40)[:, None]; A = np.concatenate([A, X, X * tr], 1)
    o = np.zeros((len(rows),) + y.shape[1:]); b = blk[rows]
    for q in np.unique(b): a = b != q; mu = y[a].mean(0); o[~a] = mu + A[~a] @ np.linalg.solve(A[a].T @ A[a] + lam * np.eye(A.shape[1]) * np.r_[np.full(D.shape[1], .1), np.ones(A.shape[1] - D.shape[1])], A[a].T @ (y[a] - mu))
    return o
def R2(e0, e1, c, nb=1000, e2=None):
    """share of e0's squared error removed by e1 (minus the share removed by e2)"""
    u, k = np.unique(c, return_inverse=True); f = lambda x: np.bincount(k, x); a, b, d = f(e0 ** 2), f(e1 ** 2), f(e2 ** 2 if e2 is not None else e0 ** 2); w = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), nb); v = (w @ (d - b)) / (w @ a); return ((d - b).sum() / a.sum(), *np.percentile(v, [2.5, 97.5]))
fm = lambda x: "%.3f [%.3f, %.3f]" % x
def shuffle(X, rows):
    o = X.copy()
    for q in np.unique(cm[rows]): a = rows[cm[rows] == q]; o[a] = X[rng.permutation(a)]
    return o
ch = np.linalg.cholesky(np.array(W) + 1e-6 * np.eye(21)); zo = np.arange(36, 77, 2.)
def simu(rows, t_):
    m = np.stack([.5 * r["F"][rows][:, i] + .5 * r["L"][rows][:, i - 1] for i in (1, 2)], 1) + rng.standard_normal((len(rows), 2, 21)) @ ch.T * np.exp(t_ * rng.standard_normal((len(rows), 1, 1)) - t_ ** 2)
    X = P[:, :2].copy(); hi = np.array([[np.interp(zz[16:57], zo, a) for a in q] for q in m]); X[rows, :, 16:57] = hi + rng.standard_normal(hi.shape) * NO[16:57]; return X
for zn, zg in (("|lat|>=15", al >= 15), ("15-40", (al >= 15) & (al < 40)), ("|lat|>=40", al >= 40), ("|lat|<15", al < 15)):
    rows = np.flatnonzero(ok & zg); y = E[rows].mean(1); y2 = E[rows]; c = cl[rows]; e0 = y - cv(rows, y); eu = y2 - cv(rows, y2); cc = np.cov(eu.T); print(f"\n{zn}: columns {len(rows)}, stations {len(set(st[rows]))} | sd of log energy {y.std():.2f}, after base {e0.std():.2f} | ceiling: shared u-v part of the variance left {cc[0,1]/e0.var():.2f}")
    for nm, X in (("below", FB), ("column", FC)):
        e1 = y - cv(rows, y, X); sh = [y - cv(rows, y, shuffle(X, rows)) for _ in range(5)]; es = np.sqrt(np.mean([q ** 2 for q in sh], 0)); print(f"  {nm:7s} R2 own {fm(R2(e0, e1, c))} other {fm(R2(e0, es, c))} own - other {fm(R2(e0, e1, c, e2=es))}")
        if zn != "|lat|>=15": continue
        T_ = (t - t.min()).astype(float) / 1440; near = np.full(n, -1)
        for s in set(st[rows]):
            a = rows[st[rows] == s]; dt = abs(T_[a][:, None] - T_[a][None]); dt[(dt < .5) | (dt > 3.5)] = 1e9; j = dt.argmin(1); g = dt[np.arange(len(a)), j] < 1e8; near[a[g]] = a[j[g]]
        q = rows[near[rows] >= 0]; Xn = X.copy(); Xn[q] = X[near[q]]; yq = E[q].mean(1); b0 = yq - cv(q, yq); b1, b2 = yq - cv(q, yq, X), yq - cv(q, yq, Xn); g1, g2 = R2(b0, b1, cl[q]), R2(b0, b2, cl[q]); print(f"          near launch, {len(q)} rows: own {fm(g1)}, wind of the near launch {fm(g2)}, kept {g2[0]/g1[0]:.2f} | link of the two energies after base", "%.2f" % np.corrcoef(e0[near[rows] >= 0], e0[np.searchsorted(rows, near[q])])[0, 1])
        for t_ in (0., .5):
            Xs = simu(rows, t_); es_ = np.full((n, 2), np.nan); es_[rows] = lg(energy(Xs[rows])); fs = feats(Xs, P[:, 2])[nm == "column"]; g = rows[np.isfinite(es_[rows]).all(1) & np.isfinite(fs[rows]).all(1)]; ys = es_[g].mean(1); a0 = ys - cv(g, ys); print(f"          simulated, size spread {t_}: R2 own {fm(R2(a0, ys - cv(g, ys, fs), cl[g]))}, sd after base {a0.std():.2f}")
        # which single term carries it
        so = sorted(((R2(e0, y - cv(rows, y, X[:, [j]]), c, 10)[0], j) for j in range(X.shape[1])), reverse=True)[:5]; NM = "u25 v25 u33 v33 sp25 sp33 change25-33 sp25^2 sp33^2 turn dT25-34 u50 v50 sp50 sp50^2 slope slope^2 open rise reversal u*slope".split(); print("          best single terms", ", ".join("%s %.3f" % (NM[j], v) for v, j in so))
