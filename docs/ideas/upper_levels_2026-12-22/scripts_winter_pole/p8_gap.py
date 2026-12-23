"""T1b: the gap between 'same day' (large gain) and '5 days' (nothing), and part (d): how long do the net's own misses live?
Written before the run. Three looks, winters left out:
 A. ERA5 arm split by hour of the row: ERA5 is 00 UTC, rows are near 00 or 12 UTC, so the analysis is 0 or 12 h old. Truth MLS + SABER T (each), balance wind u, v; winter pole.
 B. Truth LIDAR T minus net (44-48 N, October-March 2019-23, nobody fitted on it). Predictor: MERRA-2 minus net at the site k days EARLIER at the same hour (k = 0,1,2,3,4,5,7,10,14), one fade factor and one offset per level, fitted with the judged winter left out.
 C. The same with MERRA-2 as truth (T, u, v; also 3, 6, 12 h): analysis against itself, so an upper limit; smooth curve because there are more days.
Base of B and C: net + mean offset per level fitted the same way. CRPS % at 36-70 km against this base; interval over blocks of 10 days (only 5 winters: no winter interval, winters shown one by one).
Winters 2021/22 on are DEV: they never enter a fit for the fit winters; DEV is predicted from fit winters only.
READ-OUT, not a gate: the oldest age with >= 5 % gain and interval below 0 in B is the 'useful age'; if age 3 days fails, a late analysis (about 5 days behind) is dead and only an operational analysis or a forecast field can help.
First run of B and C (p8_gap_void.log) was void: columns that end below 76 km were dropped, 89 of the site-days were left. Rule unchanged.
Usage: p8_gap.py WP WPL"""
from p3_ceiling import *
WL = os.path.abspath(sys.argv[2]); X0 = np.c_[M["own"], M["sea"]]; hr = M["sea"][:, -2]; site = load(["site_0"])["site_0"]
print("\nA. ERA5 at the site, by age")
for tn, Y, kd in (("T MLS", M["eT"], 0), ("T SABER", M["eT"], 1), ("u bal", M["eu"], 0), ("v bal", M["ev"], 0)):
    col = np.isfinite(Y[M["kind"] == kd]).mean(0) > .5; Yn = np.where(col, Y, np.nan); Y = np.where(col, Y, 0)
    for h in (0, 1):
        ok = (M["kind"] == kd) & np.isfinite(Y).all(1) & (hr == h) & np.isfinite(site).all(1); pb, _ = fitpred(X0, Y, ok); p, l = fitpred(np.c_[X0, site], Y, ok); line(f"{tn}, {12 * h} h old, n {(ok & pole & ~dev).sum()}", Yn, p, pb, ok & pole, l)
with np.load(f"{WP}/days_44_48N.npz") as z: D = {k: z[k] for k in z.files}
key = {(round(float(a), 1), int(d) * 24 + int(h)): i for i, (a, d, h) in enumerate(zip(D["lat"], D["day"], D["hour"]))}
def wy(day): m = day.astype("datetime64[D]").astype("datetime64[M]").astype(int); return 1970 + (m + 6) // 12   # winter named by its January
def past(lat, day, hour, lag_h): return np.array([key.get((round(float(a), 1), int(d) * 24 + int(h) - lag_h), -1) for a, d, h in zip(lat, day, hour)])
def judge(Y, lat, day, hour, src, lags, nm):
    w = wy(day); print(f"  {nm}: rows {len(Y)} days {len(np.unique(day))}; rms " + " ".join("%.1f" % np.sqrt(np.nanmean(Y[:, K] ** 2)) for K in B))
    for L in lags:
        i = past(lat, day, hour, L); g = i >= 0
        if len(np.unique(day[g & (w <= 2021)])) < 30: print(f"    {L / 24:5.2f} d: too few days", len(np.unique(day[g & (w <= 2021)]))); continue
        X = np.where(g[:, None], src[i], np.nan); c, b = np.full(Y.shape, np.nan), np.full(Y.shape, np.nan)
        for v in np.unique(w):
            tr = g & (w <= 2021) & (w != v); te = g & (w == v)
            if not te.any() or tr.sum() < 30: continue
            for k in range(21):
                q = tr & np.isfinite(Y[:, k]) & np.isfinite(X[:, k]); y, x = Y[q, k], X[q, k]
                if q.sum() < 30: continue
                f = ((x - x.mean()) * (y - y.mean())).mean() / x.var(); s1, s0 = np.std(y - f * x), y.std(); c[te, k] = crps_g(Y[te, k], y.mean() + f * (X[te, k] - x.mean()), s1); b[te, k] = crps_g(Y[te, k], y.mean(), s0)
        r = [np.nanmean([np.corrcoef(X[q, k], Y[q, k])[0, 1] for k in np.flatnonzero(K) for q in [g & np.isfinite(Y[:, k]) & np.isfinite(X[:, k]) & (w <= 2021)] if q.sum() > 30]) for K in B]
        a, e = np.nanmean(c[:, Q], 1), np.nanmean(b[:, Q], 1); F, V = w <= 2021, w > 2021; m = boot(a[F], e[F], day[F] // 10)
        print(f"    {L / 24:5.2f} d: days {len(np.unique(day[g & F])):4d} | r " + " ".join(f"{x:+.2f}" for x in r) + " | CRPS " + " ".join(f"{100 * (np.nanmean(c[F][:, K]) / np.nanmean(b[F][:, K]) - 1):+6.1f}" for K in B) + " | 36-70 %+.1f [%.1f, %.1f]" % m + " | winters " + " ".join(f"{v}:{100 * (np.nansum(a[w == v]) / np.nansum(e[w == v]) - 1):+.0f}" for v in np.unique(w[F]) if np.isfinite(a[w == v]).any()) + f" | DEV {100 * (np.nanmean(a[V]) / np.nanmean(e[V]) - 1):+.1f}", flush=True)
o = []
for y in range(2019, 2024):
    with np.load(f"{WL}/wp_{y}.npz") as z: h = z["hour"]
    with np.load(f"{WL}/f_{y}.npz") as z: o.append((z["eT"], z["lat"], z["day"], h))
eT, la, dy, h = (np.concatenate(v) for v in zip(*o)); LG = [24 * k for k in (0, 1, 2, 3, 4, 5, 7, 10, 14)]
print("\nB. truth lidar"); judge(eT, la, dy, h, D["e"][:, 0], LG, "T")
print("\nC. truth MERRA-2 (analysis against itself)"); s = np.isin(D["hour"], (0, 12))
for i, n_ in enumerate("Tuv"): judge(D["e"][s, i], D["lat"][s], D["day"][s], D["hour"][s], D["e"][:, i], [3, 6, 12] + LG[1:], n_)
