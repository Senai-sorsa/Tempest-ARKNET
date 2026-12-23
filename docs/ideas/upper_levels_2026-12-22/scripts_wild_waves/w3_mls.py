"""T1b: does the gain of the extra facts hold on MLS temperature (satellite; not used by ERA5)? This guards against ERA5 agreeing with itself.
Regressions as in w2 (ERA5 T target, fit 1991-2014), then compared with MLS T on pressure levels at the nearest grid point, first 9 h UTC of the day.
Bias and sd per latitude band (30 deg), season and level come from MLS 2004-2014 against the same prediction. Judge 2015-21, DEV printed.
PASS RULE (before the first run): a set confirms if MLS T CRPS is at least 5 % below "own" in at least two of the four height bands, interval over
years below 0. KILL: under 2 % in all bands, which would mean that the ERA5 gain was ERA5 agreeing with itself.
Lighter version (changed before the first run): every second latitude, 9 of 15 levels. Added to break the result: late40 = state 40 days ago,
late365 = state one year ago. READING, fixed now: if late365 reaches at least half of the late10 gain, most of the gain is slow drift since 1991-2014
(trend, solar cycle, ERA5 bias changes) and not weather memory; late40 separates slow season-scale memory from days."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(f"{HERE}/w2_info.py").read()
exec(src.split("from math import pi")[0].split('"""', 2)[2])                                   # same data, lags and features as w2
exec("from math import pi" + src.split("from math import pi")[1].split("for j in range(len(lat)):")[0])
K = np.array([3, 5, 7, 9, 11, 12, 13, 15, 17]); LAG = {"late5": 5, "late10": 10, "all10": 10, "late40": 40, "late365": 365}; LI = {k: lagidx(k) for k in (5, 10, 40, 365)}; ok &= (LI[40] >= 0) & (LI[365] >= 0)
SETS = ["clim", "own", "ring+push+num1", "late5", "late10", "late40", "late365", "all10"]; LP = 7 * np.log(1013.25)
days = []
for i in range(n):
    y, m_, d_ = date[i] // 10000, date[i] // 100 % 100, date[i] % 100; f = f"data/raw/sat_d8/mls/{y}_{doy[i]+1:03d}.npz"
    if not (ok[i] and os.path.exists(f)): continue
    with np.load(f) as g:
        s = (g["gph_status"] % 2 == 0) & (g["gph_quality"] > .7) & (g["status"] % 2 == 0) & (g["convergence"] < 1.03) & (abs(g["lat"]) <= 84)
        s &= (np.datetime64("1993-01-01T00:00:00") + np.nan_to_num(g["time_tai93"]).astype("timedelta64[s]")) - t[i].astype("datetime64[s]") < np.timedelta64(9, "h")
        T = np.where((g["T_prec"][s] > 0) & (g["T"][s] > 120) & (g["T"][s] < 360), g["T"][s], np.nan).astype(float); zp = LP - 7 * np.log(g["p_hpa"].astype(float)); o = np.argsort(zp)
        o = o[(zp[o] > 12) & (zp[o] < 82)]; Y = np.array([np.interp(ZKM[K], zp[o], r[o]) for r in T]).reshape(-1, len(K)); days.append((i, g["lat"][s], g["lon"][s], Y))
print("days", len(days), "fit", sum(yr[d[0]] <= 2014 for d in days), "judge", sum(2015 <= yr[d[0]] <= 2021 for d in days), flush=True)
di = np.concatenate([np.full(len(d[1]), d[0]) for d in days]); la, lo, Y = (np.concatenate([d[k] for d in days]) for k in (1, 2, 3))
ji = abs(la[:, None] - lat).argmin(1); xi = np.rint((lo % 360) / 10).astype(int) % 36; E_ = np.full((len(SETS), len(di), len(K)), np.nan, np.float32)
for j in range(0, len(lat), 2):
    q_ = np.flatnonzero(ji == j)
    if not len(q_): continue
    a = anom(j); mean = X[:, 0, :, j].astype(np.float32) - a[:, 0] + 250
    own = np.concatenate([a[:, :, :3].transpose(0, 3, 1, 2).reshape(n, len(lon), 9), rep(qb)], -1)
    ring = np.concatenate([zm(a[:, 0, 0]), zm(a[:, 0, 2]), zm(a[:, 1, 0]), zm(a[:, 1, 2]), wav(a[:, 0, 0], 3), wav(a[:, 0, 2], 3), wav(a[:, 2, 0], 3), wav(a[:, 2, 2], 3)], -1)
    def late(l, k):
        b = a[l][:, :, k]; b2 = a[l][:, :, max(k - 2, 3)]
        return np.concatenate([zm(b[:, 0]), zm(b[:, 1]), zm(b2[:, 0]), zm(b2[:, 1]), wav(b[:, 0], 2), wav(b[:, 1], 2), b.transpose(0, 2, 1)], -1)
    full = np.concatenate([own, ring, rep(push), rep(n1)], -1); base = {"own": own, "num1": np.concatenate([own, rep(n1)], -1), "ring+push+num1": full}
    for s in range(4):
        m = np.flatnonzero(tr & ok & (sea == s)); w = q_[sea[di[q_]] == s]
        if not len(w): continue
        r = np.unique(di[w]); pos = np.searchsorted(r, di[w]); rows = np.r_[m, r]
        for i, nm in enumerate(SETS):
            for kx in ([None] if nm in base or nm == "clim" else range(len(K))):
                Ks = K if kx is None else K[kx:kx + 1]; sl = slice(None) if kx is None else slice(kx, kx + 1); p = 0.
                if nm != "clim":
                    L = None if kx is None else late(LI[LAG[nm]], Ks[0])
                    F = base[nm] if kx is None else np.concatenate([full if nm == "all10" else own, L], -1)
                    yy = a[:, 0][:, Ks].transpose(0, 2, 1); p, _ = ridge(F[rows], yy[rows], np.arange(len(m))); p = p[len(m):][pos, xi[w]]
                E_[i, w, sl] = Y[w][:, sl] - mean[di[w][:, None], Ks[None], xi[w][:, None]] - p
    print("lat", lat[j], flush=True)
k_ = np.isfinite(E_[1]).any(1); E_, Y, di, la, lo = E_[:, k_], Y[k_], di[k_], la[k_], lo[k_]; print("profiles used", k_.sum()); y_, band, se_ = yr[di], np.clip(((la + 90) // 30).astype(int), 0, 5), sea[di]; C = np.full_like(E_, np.nan); fitm = y_ <= 2014
for b in range(6):
    for s in range(4):
        c = (band == b) & (se_ == s); f = c & fitm; mu = np.nanmean(E_[:, f], 1, keepdims=True); sd = np.nanstd(E_[:, f], 1, keepdims=True); C[:, c] = crps(E_[:, c] - mu, sd)
np.savez(f"{D}/w3_scores.npz", C=C, day=date[di], lat=la, lon=lo, sets=SETS); R = np.random.default_rng(0); w8 = np.cos(np.radians(la))[:, None]
for per, mk in (("2015-21", (y_ >= 2015) & (y_ <= 2021)), ("DEV (look)", y_ >= 2022)):
    for ar, am in (("globe", abs(la) < 91), ("tropics", abs(la) < 20), ("mid", (abs(la) >= 20) & (abs(la) < 50)), ("polar", abs(la) >= 50)):
        print(f"\n== MLS T {per} {ar}, change against 'own' %, [95 % over years]")
        for i, nm in enumerate(SETS):
            o = []
            for z0, z1 in ((18.5, 34), (34, 50), (50, 65), (65, 75)):
                kz = (ZKM[K] > z0) & (ZKM[K] <= z1); q = mk & am; G_ = np.isfinite(C[i][q][:, kz]) & np.isfinite(C[1][q][:, kz]); A = np.where(G_, C[i][q][:, kz] * w8[q], 0).sum(1); B = np.where(G_, C[1][q][:, kz] * w8[q], 0).sum(1); u = np.unique(y_[q])
                Ay, By = np.array([[A[y_[q] == v].sum(), B[y_[q] == v].sum()] for v in u]).T; ii = R.integers(0, len(u), (1000, len(u))); bs = 100 * (Ay[ii].sum(1) / By[ii].sum(1) - 1)
                o.append(f"{B.sum()/(G_*w8[q]).sum():6.2f} K              " if nm == "own" else f"{100*(A.sum()/B.sum()-1):+6.1f} [{np.percentile(bs,2.5):+5.1f},{np.percentile(bs,97.5):+5.1f}]")
            print(f"  {nm:15s}" + " | ".join(o))
