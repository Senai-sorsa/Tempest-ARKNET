"""S3: do the vertical wavelength (SABER) and the direction (rockets) of short waves at 40-60 km follow the local wind? usage: s3_wave_shape.py <pairs dir> <scratch dir>
Wavelength: log ratio of the 6 km to the 3 km second-difference energy (long minus short), same base, sets, control, split as s2_saber.py. Physics says longer waves in strong wind, so R2 > 0 and the sign of speed positive.
Direction: rocket u, v second differences (3 km, 40-60 km). a = (Epar - Eperp)/(Epar + Eperp) with 'along' = own smooth wind (balloon 30-34 km, or served 40-58 km); control = direction from another column of the same station and month; 0 = no preference.
RULE (before the run): each holds if own - other >= .05 (R2, or the ellipse number a) with range above 0; STOP if < .02."""
import sys, numpy as np
A1, A2 = sys.argv[1:3]; src = open("s2_saber.py", encoding="utf-8").read().split('"""', 2)[2]; cut = src.index("print(\"profiles fit")
src = src[:cut].replace("Y = np.stack([size(40, 60), size(30, 40), size(60, 74)], 1)", "Y = None; q6 = np.zeros((n, 54), np.float32)\nfor a in range(0, n, 20000): s = slice(a, a + 20000); q = T[s] - CubicSpline(zm, X[s, 0], axis=1)(np.clip(gp, 18, 76)); q6[s] = q[:, :-12] - 2 * q[:, 6:-6] + q[:, 12:]\nz6 = Z[6:-6]; Y = (np.log((np.clip(q6[:, (z6 >= 40) & (z6 <= 60)], -60, 60) ** 2).mean(1)) - size(40, 60))[:, None]")
sys.argv = ["x", A1]; exec(compile(src, "s3", "exec"))
o = np.argsort(pair, kind="stable"); a, b = o[::2], o[1::2]; k = te[a]; print("wavelength: sd of log ratio left after base %.2f, ceiling %.2f" % (e0[te, 0].std(), np.cov(e0[a[k], 0], e0[b[k], 0])[0, 1] / e0[te, 0].var()))
for nm, F_ in (("below", FB), ("column", FC)):
    p = pred(inter(F_), Y); es = np.sqrt(np.mean([(Y - pred(inter(shuf(F_)), Y))[:, 0] ** 2 for _ in range(2)], 0)); e1 = (Y - p)[:, 0]; print(f"  {nm} R2 own {R2(e0[:, 0], e1, te)} other {R2(e0[:, 0], es, te)} own - other {R2(e0[:, 0], e1, te, es)}")
sp = np.hypot(U, V)[:, 11:22].mean(1); d_ = p[:, 0] - p0[:, 0]
for m, t in ((abs(la) >= 40, "|lat|>=40"), (abs(la) < 40, "|lat|<40")): q = np.percentile(sp[te & m], [20, 80]); print("  %s: measured log ratio minus base, weakest / strongest fifth of the 40-60 km wind: %+.3f / %+.3f" % (t, e0[te & m & (sp < q[0]), 0].mean(), e0[te & m & (sp > q[1]), 0].mean()), "| log size of 6 km differences not shown")
r = np.load(A2 + "/gs/rock.npz"); P = np.load(A2 + "/sw/prof.npz")["P"][:, :2].astype(float); st = np.char.strip(r["st"].astype(str)); al_ = abs(r["lat"]); ix = np.arange(20, 41); d = P[..., ix - 3] - 2 * P[..., ix] + P[..., ix + 3]; d = np.where(abs(d) < 40, d, np.nan); g = (np.isfinite(d).all(1).sum(-1) >= 17); d = np.where(np.isfinite(d).all(1, keepdims=True), d, 0)
cxx, cyy, cxy = (d[:, 0] ** 2).sum(1), (d[:, 1] ** 2).sum(1), (d[:, 0] * d[:, 1]).sum(1); cm = np.char.add(np.char.add(st, "_"), r["month"].astype(str)); cl = np.unique(np.char.add(cm, r["year"].astype(str)), return_inverse=True)[1]
for t, w in (("balloon 30-34 km", r["Xm"][:, 1:3, 6:9].mean(2)), ("served 40-58 km", r["F"][:, 1:3, 2:12].mean(2))):
    f = lambda w: ((w[:, 0] ** 2 - w[:, 1] ** 2) * (cxx - cyy) + 4 * w[:, 0] * w[:, 1] * cxy) / ((w ** 2).sum(1) * (cxx + cyy))
    ot = w.copy()
    for q in np.unique(cm[g]): i = np.flatnonzero(g & (cm == q)); ot[i] = w[rng.permutation(i)]
    x, y = f(w), f(ot)
    for zn_, m in (("|lat|>=15", al_ >= 15), ("|lat|>=40", al_ >= 40), ("|lat|<15", al_ < 15)):
        m = m & g; u, k = np.unique(cl[m], return_inverse=True); W_ = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), 1000); c = np.bincount(k); s = np.bincount(k, (x - y)[m]); v = W_ @ s / (W_ @ c); print(f"direction, {t}, {zn_}, {m.sum()} columns: a own {x[m].mean():+.3f} other {y[m].mean():+.3f} own - other {(x-y)[m].mean():+.3f} [{np.percentile(v,2.5):+.3f}, {np.percentile(v,97.5):+.3f}]")
