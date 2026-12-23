"""(1) where the under-spread sits, (2) what the ensemble-mean error is made of, (3) mean shrink + compensating spread,
fitted on out-of-year b5 (model trained <= 2018), looked at on DEV with the current recipe."""
import warnings; warnings.filterwarnings("ignore")
from slope import *
def lat3(c): a = c.lat.abs().to_numpy(); return np.digitize(a, [25, 55])
def sea(c): m = pd.to_datetime(c.time_utc).dt.month.to_numpy(); w = np.isin(m, (12, 1, 2)); s = np.isin(m, (6, 7, 8)); sh = c.lat.to_numpy() < 0; return np.where(w ^ s, np.where((w & ~sh) | (s & sh), 0, 2), 1)  # 0 winter 1 equinox 2 summer
G = {}
for tag, split, name in (("b5f", "b5", "b5_t59p_b5f"), ("cur_b5", "b5", "b5_gxs_lr4nf4k_s100"), ("cur_dev", "dev", "gxs_lr4nf4k_s100")): G[tag] = prep(split, name)

print("== 1. rmse / spread (finite M), T and u, by level and by lat x season at 12-18 km")
for tag, (c, m, t, cl) in G.items():
    for v in V:
        e2 = (t[v] - m[v].mean(1)) ** 2; s2 = m[v].var(1, ddof=1) * (1 + 1 / m[v].shape[1]); s2 = np.where(np.isfinite(e2), s2, np.nan)
        L = BD[3][1]; f = lambda k: np.sqrt(np.nanmean(e2[k][:, L]) / np.nanmean(s2[k][:, L]))
        print(tag, v, "lev", {int(h): round(float(np.sqrt(np.nanmean(e2[:, j]) / np.nanmean(s2[:, j]))), 2) for j, h in enumerate(H) if h in (10, 1000, 5000, 10000, 12000, 14000, 16000, 17000, 18000)},
              "| lat(trop,mid,high) x (win,eq,sum):", [[round(float(f((lat3(c) == a) & (sea(c) == s))), 2) if ((lat3(c) == a) & (sea(c) == s)).sum() > 15 else None for s in range(3)] for a in range(3)])

print("== 2. mean error as share of total error variance: station-persistent (b5 x dev cross product), and spread excess")
c1, m1, t1, _ = G["b5f"]; c2, m2, t2, _ = G["cur_dev"]; c3, m3, t3, _ = G["cur_b5"]
for v in V:
    for a, (cc, mm, tt) in (("b5f", (c1, m1, t1)), ("cur_b5", (c3, m3, t3))):
        r = []
        for n, L in BD:
            eA = pd.DataFrame((tt[v] - mm[v].mean(1))[:, L]).groupby([cc.station.to_numpy()]).mean(); eB = pd.DataFrame((t2[v] - m2[v].mean(1))[:, L]).groupby([c2.station.to_numpy()]).mean()
            j = eA.index.intersection(eB.index); per = np.nanmean(eA.loc[j].to_numpy() * eB.loc[j].to_numpy())
            tot = np.nanmean((t2[v] - m2[v].mean(1))[:, L] ** 2); sp = np.nanmean(m2[v].var(1, ddof=1)[:, L]) * 1.01
            r.append(f"{n}: stn {per / tot:+.3f} excess {1 - sp / tot:+.3f}")
        print(v, a, "x dev |", " | ".join(r))
def yearshare(c, e, L):                                   # share of error variance common to other stations, same lat band, year, month (cross products only)
    k = c.assign(k=lat3(c) * 10000 + c.year * 12 + pd.to_datetime(c.time_utc).dt.month - 1, i=range(len(c))); num = den = 0
    e = e - np.nanmean(e, 0)
    for _, q in k.groupby("k"):
        x = np.nan_to_num(e[q.i.to_numpy()][:, L]); S_ = x.sum(0); same = sum((x[(q.station == s).to_numpy()].sum(0) ** 2) for s in q.station.unique())
        cnt = np.isfinite(e[q.i.to_numpy()][:, L]).astype(float); C_ = cnt.sum(0); cs = sum((cnt[(q.station == s).to_numpy()].sum(0) ** 2) for s in q.station.unique())
        num += (S_ ** 2 - same).sum(); den += (C_ ** 2 - cs).sum()
    return num / den / np.nanmean(e[:, L] ** 2)
for tag, (c, m, t, _) in G.items():
    print(tag, "share of error variance common within lat band x year-month:", {v: [round(float(yearshare(c, t[v] - m[v].mean(1), L)), 3) for _, L in BD] for v in V})

print("== 3. shrink test")
def tw(x, y, q, up):
    f = np.maximum if up else np.minimum
    return EG.crps(f(x, q[:, None]), np.where(np.isfinite(y), f(y, q), np.nan))
def fitbg(D, v, L, grp, spread):
    c, m, t, cl = D; out = {}
    ma, mb = halves(m[v]); ca, cb = halves(cl[v]); cc = .5 * (ca + cb); e = t[v]
    for k in np.unique(grp):
        i = grp == k; yy, aa, bb = (e - cc)[i][:, L], (ma - ca)[i][:, L], (mb - cb)[i][:, L]
        ok = np.isfinite(yy) & np.isfinite(aa) & np.isfinite(bb); st = pd.factorize(c.station[i])[0]
        b, lo, hi = iv(np.where(ok, yy, np.nan), np.where(ok, aa, np.nan), np.where(ok, bb, np.nan), st)
        se = (hi - lo) / 3.92; tau2 = .15 ** 2; b = 1 + (b - 1) * tau2 / (tau2 + se ** 2)      # empirical-Bayes pull to 1: prior sd .15
        s2 = m[v].var(1, ddof=1)[i][:, L]; A = np.nanmean(aa * bb) / np.nanmean(s2)
        g2 = max(1 + (1 - b * b) * A, .5) if spread == "marg" else max(np.nanmean(((yy - b * .5 * (aa + bb))[ok]) ** 2) / np.nanmean(s2[ok]), .25)
        out[k] = (b, np.sqrt(g2))
    return out
fit, dev = G["b5f"], G["cur_dev"]; c, m, t, cl = dev; st = c.station.to_numpy()
for lab, gf, spread, useb in (("b only bands, marg spread", lambda c: np.zeros(len(c), int), "marg", 1), ("b lat3, marg spread", lat3, "marg", 1), ("b lat3, error-fitted spread", lat3, "err", 1), ("spread only lat3 x season", lambda c: lat3(c) * 3 + sea(c), "err", 0)):
    print("--", lab)
    for v in V:
        x0 = m[v]; x = x0.copy(); mu = x0.mean(1); cc = np.nanmean(cl[v], 1); par = []
        for n, L in BD:
            gd = gf(c); P = fitbg(fit, v, L, gf(fit[0]), spread); par.append({int(k): tuple(round(float(q), 2) for q in p) for k, p in P.items()})
            for k, (b, g) in P.items():
                if not useb: b = 1.0
                i = np.flatnonzero(gd == k); ix = np.ix_(i, np.arange(x.shape[1]), np.flatnonzero(L))
                cen = cc[i][:, L] + b * (mu[i] - cc[i])[:, L]; cen = np.where(np.isfinite(cen), cen, mu[i][:, L])
                x[ix] = cen[:, None] + g * (x0[ix] - mu[i][:, None, L])
        y = t[v]; qs = [np.stack([np.nanquantile(y[st == s], q, axis=0) for s in st]) for q in (.1, .9)]
        res = []
        for n, L in BD:
            r = []
            for fn in (lambda z: EG.crps(z, y), lambda z: tw(z, y, qs[0], 0), lambda z: tw(z, y, qs[1], 1)):
                A, B = np.nanmean(fn(x)[:, L], 1), np.nanmean(fn(x0)[:, L], 1); d, lo, hi = EG.boot(A - B, st, np.random.default_rng(0), 500); r.append(f"{100 * d / np.nanmean(B):+.2f}[{100 * lo / np.nanmean(B):+.1f},{100 * hi / np.nanmean(B):+.1f}]")
            res.append(" ".join(r))
        print(v, "crps lo10 hi90 % |", " | ".join(res)); print("     (b, g):", par)
