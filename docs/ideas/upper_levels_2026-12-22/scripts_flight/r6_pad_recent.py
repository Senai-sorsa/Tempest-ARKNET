"""r5 with one change, its one repair: only past balloons from the year given as second argument on (2015 = seven years; instruments and masts change). Same rules.
Repair of the 10 -> 100 m wind gain by pieces of the station's OWN past balloons (up to 2021): each member keeps its 100 m wind; its 10 m wind = 100 m wind times the speed ratio and turn of a past balloon
of the same station, within 3 h of local time and 45 days of season, among the 30 nearest in 100 m speed; the pick keeps the member's place (rank of its gain among the 15 members nearest in 100 m speed).
Only for sites with their own past. No tuning. Rules, set before the run (2022 and 2023 both): (1) gain 10-100 m CRPS at least 5 % lower, range below 0; (2) 10 m speed and u, v CRPS not worse (range not above 0);
(3) balloons above the 95 % limit of the gain .03-.07 and below 5 % .03-.07; (4) speeds under 1 m/s at 10 m within 25 % of the balloons'. The impossible 76 m/s report is left out for both arms (disclosed)."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
sp = lambda q: np.hypot(q[..., 0], q[..., 1]); d = c[dev].reset_index(drop=True) if len(c) != len(Y) else c; tm = pd.to_datetime(d["time_utc"]); hr, dy, yr = tm.dt.hour.values, tm.dt.dayofyear.values, tm.dt.year.values
Y0 = int(sys.argv[2]); z = np.load(f"data/kit/rebuild/{sys.argv[1]}.npz"); X = np.stack([z["u"][dev], z["v"][dev]], -1).astype(float); N = X[:, :, 0].copy(); i0, i1 = 0, int(np.argmin(abs(H - 100))); done = np.zeros(len(Y), bool)
for s in np.unique(st):
    p = f"data/igra_heights/{s}.npz"
    if not os.path.exists(p): continue
    with np.load(p, allow_pickle=True) as q:
        t = pd.DatetimeIndex(q["time"]); k = (t.year <= 2021) & (t.year >= Y0); t = t[k]; hh = q["heights"]; j0, j1 = (int(np.argmin(abs(hh - H[i]))) for i in (i0, i1)); W = np.stack([np.where(q[v][k][:, [j0, j1]] < -9000, np.nan, q[v][k][:, [j0, j1]] / 10.) for v in "uv"], -1)
    assert abs(hh[j0] - 10) < 1 and abs(hh[j1] - 100) < 1; a, b = sp(W[:, 0]), sp(W[:, 1]); g = np.isfinite(a + b) & (b > .3) & ~((a > 25) & (a > 2.5 * b)); W, a, b, t = W[g], a[g], b[g], t[g]; th, td = t.hour.values, t.dayofyear.values
    r = (W[:, 0, 0] + 1j * W[:, 0, 1]) / (W[:, 1, 0] + 1j * W[:, 1, 1])
    for i in np.where(st == s)[0]:
        dh = abs(th - hr[i]); dd = abs(td - dy[i]); m = (np.minimum(dh, 24 - dh) <= 3) & (np.minimum(dd, 365 - dd) <= 45)
        if m.sum() < 60: continue
        R, B, G = r[m], b[m], a[m] - b[m]; x1, s1 = X[i, :, i1], sp(X[i, :, i1]); gm = sp(X[i, :, 0]) - s1; near = np.argsort(abs(B[None] - s1[:, None]), 1)[:, :30]; mates = np.argsort(abs(s1[None] - s1[:, None]), 1)[:, :15]
        rk = ((gm[mates] < gm[:, None]).sum(1) + .5) / 15; o = np.take_along_axis(near, np.argsort(G[near] / np.maximum(B[near], .3), 1), 1); w = R[o[np.arange(len(s1)), np.minimum((rk * 30).astype(int), 29)]] * (x1[:, 0] + 1j * x1[:, 1])
        N[i] = np.stack([w.real, w.imag], -1); done[i] = True
t0, t1 = sp(Y[:, 0]), sp(Y[:, i1]); use = done & np.isfinite(t0 + t1) & ~((t0 > 25) & (t0 > 2.5 * t1)); print("cases", len(Y), "with own past", done.sum(), "used", use.sum()); rng = np.random.default_rng(0); us = np.unique(st)
cr = lambda p, t: EG.crps(p[..., None], t[:, None])[:, 0]; M = {"gain 10-100": (lambda q: sp(X[:, :, i1]) - sp(q), t1 - t0), "speed 10": (sp, t0), "u 10": (lambda q: q[..., 0], Y[:, 0, 0]), "v 10": (lambda q: q[..., 1], Y[:, 0, 1])}
for y in (2022, 2023):
    k = use & (yr == y); print(y, "n", k.sum(), "under 1 m/s balloon %.3f runs %.3f pieces %.3f" % (np.mean(t0[k] < 1), np.mean(sp(X[k][:, :, 0]) < 1), np.mean(sp(N[k]) < 1)))
    for m, (f, t) in M.items():
        a, b = cr(f(X[:, :, 0])[k], t[k]), cr(f(N)[k], t[k]); A, B = (np.array([v[st[k] == s].sum() for s in us]) for v in (a, b)); h = rng.integers(0, len(us), (2000, len(us))); h = 100 * (B[h].sum(1) / A[h].sum(1) - 1); o = []
        for q in (X[:, :, 0], N): p = f(q)[k]; r = ((p < t[k][:, None]).mean(1) + (p <= t[k][:, None]).mean(1)) / 2; o.append("below 5 %% %.3f above 95 %% %.3f mean %.2f" % (np.mean(r < .05), np.mean(r > .95), p.mean()))
        print(f"  {m:12s} score {100 * (b.sum() / a.sum() - 1):+.1f} % [{np.quantile(h, .025):+.1f},{np.quantile(h, .975):+.1f}] | balloon mean {t[k].mean():.2f} | runs {o[0]} | pieces {o[1]}")
