"""1 slope, 2 error/spread ledger, 3 spread-error slope + conditional PIT, 4 by year and height. b5 and DEV side by side."""
from common import *
from scipy.stats import norm
nm = np.nanmean
D = {t: load(t) for t in ("b5", "dev")}
for t, (c, y, cl, X) in D.items():
    print(t, "n", len(c), c.year.value_counts().to_dict(), "clim ok", float(np.isfinite(cl["T"]).any((1, 2)).mean()))
    d = [x["u"][:200] - x["u"][:200].mean(1, keepdims=True) for x in X]
    print("  member-noise corr between seeds, u, levels 8/27/39:", [round(float(np.corrcoef(d[0][:, :, j].ravel(), d[1][:, :, j].ravel())[0, 1]), 3) for j in (8, 27, 39)])

def slopes(Y, x, C, W):
    """plain and noise-free slope of truth on ensemble-mean anomaly; A,B,climate thirds use disjoint members"""
    c1, c2, c3 = (nm(C[:, i::3], 1) for i in range(3)); A, B = x[:, ::2].mean(1) - c1, x[:, 1::2].mean(1) - c2
    y3, yf, M = Y - c3, Y - nm(C, 1), x.mean(1) - nm(C, 1); ok = np.isfinite(y3 + A + B)
    f = lambda p, q: W @ np.where(ok, p * q, 0).sum(1)
    yab = (f(y3, A) + f(y3, B)) / 2; ab = f(A, B); return f(yf, M) / f(M, M), yab / ab, ab / f(yf, yf), yab ** 2 / ab / f(yf, yf)

# self-check: true slope .8 with member noise must come back as .8 from the noise-free estimator, lower from the plain one
r = np.random.default_rng(0); s = r.normal(size=(4000, 4)); cc = r.normal(size=(4000, 90, 4))
t0 = slopes(.8 * s + r.normal(size=s.shape), s[:, None] + 3 * r.normal(size=(4000, 100, 4)), cc, np.ones((1, 4000)))
assert abs(t0[1][0] - .8) < .04 and t0[0][0] < t0[1][0] - .03, t0

print("\n== 1 truth on ensemble-mean anomaly (own-station climatology). plain | noise-free [95% CI] | signal var / truth var | R2")
for v in V:
    for b, j in BAND.items():
        row = f"{v} {b:9s}"
        for t, (c, y, cl, X) in D.items():
            W = np.vstack([np.ones(len(c)), boot_idx(c.station.to_numpy())])
            q = np.mean([slopes(y[v][:, j], x[v][:, :, j], cl[v][:, :, j], W) for x in X], 0); lo, hi = np.percentile(q[1, 1:], [2.5, 97.5])
            row += f" | {t}: {q[0,0]:.2f} | {q[1,0]:.2f} [{lo:.2f},{hi:.2f}] | {q[2,0]:.0%} | {q[3,0]:.0%}"
        print(row)

def gauss(s2, t2):
    """expected Gaussian CRPS, forecast variance s2, error variance t2, no bias"""
    return np.sqrt(2 / np.pi) * np.sqrt(s2 + t2) - np.sqrt(s2 / np.pi)

print("\n== 2 per cell: CRPSS vs station climatology, 100-member sampling cost, error/spread r [CI], Gaussian CRPS cost of r != 1, cost of level-mean bias (Gaussian, small-bias)")
for t, (c, y, cl, X) in D.items():
    W = np.vstack([np.ones(len(c)), boot_idx(c.station.to_numpy())])
    for v in V:
        cc = crps(cl[v], y[v]); Y = y[v]; m = X[0][v].shape[1]; k = (2 * np.arange(1, m + 1) - m - 1)[None, :, None]
        cr = nm([crps(x[v], Y) for x in X], 0)
        fp = nm([(k * np.sort(x[v], 1)).sum(1) / (m * m * (m - 1)) for x in X], 0)   # E|X-X'|/(2m)
        mu = [x[v].mean(1) for x in X]; e2 = nm([(Y - a) ** 2 for a in mu], 0); s2 = nm([x[v].var(1, ddof=1) for x in X], 0)
        for b, j in BAND.items():
            ok = np.isfinite(e2[:, j]) & np.isfinite(cc[:, j]); num = lambda a: (W @ np.where(ok, a[:, j], 0).sum(1)) / (W @ ok.sum(1))
            R = np.sqrt(num(e2) / (num(s2) * 1.01)); lo, hi = np.percentile(R[1:], [2.5, 97.5]); g = gauss(1, R[0] ** 2); fl = R[0] / np.sqrt(np.pi)
            z2 = nm(nm(Y[:, j] - nm(mu, 0)[:, j], 0) ** 2) / nm(s2[:, j]); cb = (z2 / 2 / np.sqrt(np.pi)) / (1 / np.sqrt(np.pi))
            print(f"{t:3s} {v} {b:9s} crps {num(cr)[0]:.3f} CRPSS {1-num(cr)[0]/num(cc)[0]:+.1%} m-cost {num(fp)[0]/num(cr)[0]:.2%} r {R[0]:.3f} [{lo:.3f},{hi:.3f}] cost(r) {(g-fl)/g:.2%} cost(bias) {cb:.2%}")

print("\n== 3 spread-error slope (within level, 10 bins of predicted log spread); r by spread tercile; share outside 90% range low/high spread; mean z by anomaly tercile; excess kurtosis-free tail |z|>3 share x1000")
for v in V:
    for b, j in BAND.items():
        row = f"{v} {b:9s}"
        for t, (c, y, cl, X) in D.items():
            z, ls, an, pit = [], [], [], []
            for x in X:
                x = x[v][:, :, j]; mu, sd = x.mean(1), x.std(1, ddof=1); Y = y[v][:, j]; e = Y - mu; a = mu - nm(cl[v][:, :, j], 1)
                z.append(e / sd); ls.append(np.log(sd) - np.log(sd).mean(0)); an.append(a / np.nanstd(a, 0)); pit.append((x < Y[:, None]).mean(1))
            z, ls, an, pit = map(np.array, (z, ls, an, pit)); ok = np.isfinite(z + an)
            q = np.quantile(ls[ok], np.linspace(0, 1, 11)); xb, yb = [], []
            for i in range(10):
                s = ok & (ls >= q[i]) & (ls <= q[i + 1]); xb.append(ls[s].mean()); yb.append(.5 * np.log((z[s] ** 2).mean()) + xb[-1])
            T = lambda a: np.digitize(a, np.quantile(a[ok], [1 / 3, 2 / 3])); tl, ta = T(ls), T(an)
            rs = [np.sqrt((z[ok & (tl == i)] ** 2).mean()) for i in range(3)]; ms = [z[ok & (ta == i)].mean() for i in range(3)]
            o = [((pit[ok & (tl == i)] < .05) | (pit[ok & (tl == i)] > .95)).mean() for i in (0, 2)]
            row += f" | {t}: {np.polyfit(xb, yb, 1)[0]:.2f}; {rs[0]:.2f} {rs[1]:.2f} {rs[2]:.2f}; {o[0]:.3f} {o[1]:.3f}; {ms[0]:+.2f} {ms[1]:+.2f} {ms[2]:+.2f}; {1e3*(np.abs(z[ok])>3).mean():.1f}"
        print(row)

print("\n== 4 error/spread r and bias (truth - mean) by height and year")
for v in V:
    for j in (0, 4, 8, 12, 16, 20, 24, 27, 30, 33, 35, 37, 39, 41, 43):
        row = f"{v} {H[j]/1e3:5.2f}km"
        for t, (c, y, cl, X) in D.items():
            for yr in sorted(c.year.unique()):
                k = (c.year == yr).to_numpy(); e = np.array([y[v][k, j] - x[v][k][:, :, j].mean(1) for x in X]); s = np.mean([x[v][k][:, :, j].var(1, ddof=1).mean() for x in X])
                row += f" | {yr} {np.sqrt(np.nanmean(e**2)/s/1.01):.2f} {np.nanmean(e):+.2f}"
        print(row)
