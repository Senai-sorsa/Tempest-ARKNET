"""Q1 + Q3b: recipe vs a tuned station climatology of T at 5-12 km. Window, first year, hour rule and trend shift are tuned on b5 (2019-21)
with soundings <= 2018 only; the chosen setting is then judged on DEV 2022-23 with soundings <= 2020. Fair CRPS on both sides."""
from common import *
z = np.load(SC + "/st_T.npz"); X, TT, S, N = z["x"][:, J].astype(np.float32), pd.DatetimeIndex(z["t"]), z["s"], z["names"].tolist()
ok = np.isfinite(X).all(1); X, TT, S = X[ok], TT[ok], S[ok]; yr, doy, hr = TT.year.to_numpy(), TT.dayofyear.to_numpy(), TT.hour.to_numpy()
own = np.full(len(yr), False); keys = {}
b, d = frame("b5"), frame("dev"); lat = {s: l for s, l in zip(pd.concat([b, d]).station, pd.concat([b, d]).lat)}
band = np.array([np.digitize(lat[s], [-50, -30, 30, 50]) for s in N])
def slopes(last, first=1991):
    """K per year, by 5 signed latitude bands x 4 seasons x level: station x month x hour-class means removed, OLS on year, <= last."""
    q = (yr <= last) & (yr >= first); g = S[q].astype(int) * 24 + (TT.month[q].to_numpy() - 1) * 2 + (hr[q] // 12); u, gi = np.unique(g, return_inverse=True); n = np.bincount(gi)
    x = X[q].astype(float); y = yr[q].astype(float); de = lambda a: a - (np.bincount(gi, a) / n)[gi]
    xd, yd = np.stack([de(x[:, l]) for l in range(x.shape[1])], 1), de(y); se = (TT.month[q].to_numpy() % 12) // 3; bz = band[S[q]]; out = np.zeros((5, 4, x.shape[1]))
    for i in range(5):
        for s in range(4): k = (bz == i) & (se == s); out[i, s] = (yd[k, None] * xd[k]).sum(0) / (yd[k] ** 2).sum()
    return out
ix = {i: np.flatnonzero(S == i) for i in range(len(N))}
def clim(c, y, last, W, first, dh, sl=None):
    r = np.full(y.shape, np.nan); mu = np.full(y.shape, np.nan); npool = np.zeros(len(c))
    for i, (s, dy, h, yy, mo) in enumerate(zip(c.station, c.doy, c.hour, c.year, c.mon)):
        si = N.index(s); j = ix[si]; j = j[(yr[j] <= last) & (yr[j] >= first)]; q = np.abs((doy[j] - dy + 182) % 365 - 182) <= W; h2 = np.abs((hr[j] - h + 12) % 24 - 12) <= dh; j = j[q & h2]
        if len(j) < 30: continue
        p = X[j].astype(float)
        if sl is not None: p = p + sl[band[si], (mo % 12) // 3] * (yy - yr[j])[:, None]
        r[i] = fair(p[None], y[i:i + 1])[0]; mu[i] = p.mean(0); npool[i] = len(j)
    return r, mu, npool
yb, yd = load("b5", "b5_truth"), load("dev", "dev_truth"); sb, sd = b.station.to_numpy(), d.station.to_numpy()
C0 = clim(b, yb, 2018, 15, 1991, 2)[0]; s18 = slopes(2018)
print("trend K/decade <= 2018, all-season mean, bands S>50 S30-50 trop N30-50 N>50 at 5, 8, 10, 11.5 km:\n", (10 * s18.mean(1))[:, [0, 6, 10, 13]].round(2))
print("b5, soundings <= 2018: change of the fair CRPS against window 15 d, from 1991, hour within 2 h")
best = {}
for nm, kw in {"W7": (7, 1991, 2), "W10": (10, 1991, 2), "W20": (20, 1991, 2), "W30": (30, 1991, 2), "any hour": (15, 1991, 12), "from 2001": (15, 2001, 2), "from 2009": (15, 2009, 2), "from 2001 W20": (20, 2001, 2)}.items():
    a = clim(b, yb, 2018, *kw)[0]; best[nm] = np.nanmean(cm(a)); print(f"  {nm:14s}", ch(cm(a), cm(C0), sb))
for nm, kw in {"W10 trend": (10, 1991, 2), "W15 trend": (15, 1991, 2), "W20 trend": (20, 1991, 2)}.items():
    a = clim(b, yb, 2018, *kw, sl=s18)[0]; print(f"  {nm:14s}", ch(cm(a), cm(C0), sb))
T15, mu15, _ = clim(b, yb, 2018, 15, 1991, 2, s18)
print("b5 against the trend-shifted W15 climatology (<= 2018):")
for f in ("b5_t59p_b5f", "b5_t59p_le2018", "b5_t46c_le2018", "b5_gxs_lr4nf4k_s100", "b5_lr4nf4k_msw3a"):
    m = load("b5", f); a = fair(m, yb); print(f"  {f:22s} vs clim+trend", ch(cm(a), cm(T15), sb), "| vs clim", ch(cm(a), cm(C0), sb), "| mean bias", np.nanmean(m.mean(1) - yb).round(3))
s20 = slopes(2020); D0, m0, n0 = clim(d, yd, 2020, 15, 1991, 2); D1, m1, _ = clim(d, yd, 2020, 15, 1991, 2, s20); print("DEV pool size median", np.median(n0), "min", n0.min(), "| clim bias", np.nanmean(m0 - yd).round(3), "with trend", np.nanmean(m1 - yd).round(3))
print("DEV: clim+trend vs clim", ch(cm(D1), cm(D0), sd)); zz = zone(d.lat.to_numpy()); se = (d.mon.to_numpy() % 12) // 3
for f in ("i5e_base", "gxs_lr4nf4k_s100", "lr4nf4k_msw3a_lqm70s50_sshigh_uv", "lr4nf4k_msw3b_lqm70s50_sshigh_uv", "lr4nf4k_msw3c_lqm70s50_sshigh_uv"):
    m = load("dev", f); a = fair(m, yd); print(f"  {f:34s} vs clim+trend", ch(cm(a), cm(D1), sd), "| vs clim", ch(cm(a), cm(D0), sd), "| bias", np.nanmean(m.mean(1) - yd).round(3), "| crps", np.nanmean(cm(a)).round(4))
    if "msw3a" in f:
        F = a; M = m
print("DEV recipe a vs clim+trend by part")
for i, n in enumerate(ZN): print(f"  {n:12s}", ch(cm(F)[zz == i], cm(D1)[zz == i], sd[zz == i]), "crps", np.nanmean(F[zz == i]).round(3))
for i, n in enumerate(("DJF", "MAM", "JJA", "SON")): print(f"  {n:12s}", ch(cm(F)[se == i], cm(D1)[se == i], sd[se == i]))
for l in range(0, len(J), 2): print(f"  {H[J[l]]:6.0f} m   ", ch(F[:, l], D1[:, l], sd), "crps", np.nanmean(F[:, l]).round(3))
u = np.unique(sd); r = np.array([np.nanmean(cm(F)[sd == s]) / np.nanmean(cm(D1)[sd == s]) - 1 for s in u]) * 100; print("stations where the recipe loses:", (r > 0).sum(), "of", len(u), "worst", sorted(zip(r.round(1), u))[-4:])
np.savez(SC + "/clim_mu.npz", b5=mu15, dev=m1)
