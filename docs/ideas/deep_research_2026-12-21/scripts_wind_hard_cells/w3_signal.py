"""Q1 bound and Q3 unused signal, 44 bench stations, soundings only (no 2022+ data anywhere).
Anomaly = sounding - station harmonic mean (3 annual harmonics, hour of day), coefficients from <= 2018. Regression per station on index columns times (1, cos, sin of the year),
ridge strength chosen by year-block cross-validation inside <= 2018, judged on 2019-21: CRPS of the pool (+-30 d, +-2 h, <= 2018) of residual anomalies, moved by the fitted index effect.
Gain < 0 = CRPS falls. A second fit shares one coefficient set per zone (what a model without station identity could learn at best from these stations).
Part A: autocovariance at 15-25 days / variance = share of variance of everything slower than about a month, whatever its cause: the most a perfect monthly predictor could explain."""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells"); sys.path.insert(0, "scripts/global")
import wc
from tempest.ingest import indices as IX
from i17_index_analog import load_indices
t0 = time.time(); C = wc.Clim(); assert C.y.max() <= 2021; F = C.y <= 2018; cells = [f"{v} {b}" for v in "uv" for b in wc.BD]; lat = {}
c, k = wc.cases("b5"); lat = c.groupby("station").lat.first(); lat = np.array([lat[n] for n in C.names]); zone = np.where(np.abs(lat) < 23.5, 0, np.where(np.abs(lat) < 60, np.where(lat > 0, 1, 2), np.where(lat > 0, 3, 4)))
X = np.full(C.x.shape, np.nan, np.float32)
for i in C.ix:
    f = i[F[i]]; X[i] = (C.x[i].reshape(len(i), -1) - wc.harm(C.d[i], C.hr[i]) @ wc.hmean(C.x[f].reshape(len(f), -1), wc.harm(C.d[f], C.hr[f]))).reshape(C.x[i].shape) if len(f) > 300 else np.nan
print("harmonic anomalies", round(time.time() - t0), "s; stations without fit years:", [C.names[n] for n, i in enumerate(C.ix) if F[i].sum() <= 300], flush=True)

# ---- A: how much variance is slower than a month
day = C.t.astype("datetime64[D]").astype(int); L = [1, 2, 5, 10, 15, 20, 25, 30, 45, 60, 90, 180, 365]; acc = np.zeros((len(L), 44, 4, 3))
for s, i in enumerate(C.ix):
    b = np.unique(day[i]); T = np.full((day[i].max() - day[i].min() + 1, 2, 23), np.nan, np.float32); h12 = np.abs(C.hr[i] - np.bincount(C.hr[i]).argmax()) <= 1; T[day[i][h12] - day[i].min()] = X[i][h12]
    for l, lag in enumerate(L):
        p, q = T[:-lag], T[lag:]
        for ci, (v, bd) in enumerate((v, bd) for v in (0, 1) for bd in wc.BD.values()):
            z = p[:, v][:, bd] * q[:, v][:, bd]; w = np.isfinite(z); acc[l, s, ci] += np.nansum(z), np.where(w, p[:, v][:, bd] ** 2, 0).sum(), w.sum()
G = {"all": np.ones(44, bool), "tropics": zone == 0, "mid N": zone == 1, "mid S": zone == 2, "polar N": zone == 3, "polar S": zone == 4}
print("\nA. autocorrelation of the anomaly at lag (days), pooled over stations")
for g, m in G.items(): print(g); print(pd.DataFrame(acc[..., 0][:, m].sum(1) / acc[..., 1][:, m].sum(1), L, cells).T.round(3).to_string())
rs = acc[4:7, :, :, 0].sum(0) / acc[4:7, :, :, 1].sum(0); W = np.random.default_rng(0).multinomial(44, np.ones(44) / 44, 1000); ok = np.isfinite(rs[:, 0])
for g, m in G.items():
    n, d = acc[4:7, ..., 0][:, m].sum(0), acc[4:7, ..., 1][:, m].sum(0); r = n.sum(0) / d.sum(0); w = np.random.default_rng(0).multinomial(m.sum(), np.ones(m.sum()) / m.sum(), 1000); B = (w @ n) / (w @ d)
    print(f"slow share (lag 15-25 d) {g:8s}", {a: f"{100 * r[j]:.1f} % [{100 * np.percentile(B[:, j], 2.5):.1f},{100 * np.percentile(B[:, j], 97.5):.1f}] -> CRPS {-100 * (1 - np.sqrt(1 - max(r[j], 0))):.2f} %" for j, a in enumerate(cells)})

# ---- B: index columns
t = pd.DatetimeIndex(C.t); M = IX.load().loc[:"2021-12"]; D = load_indices("2021-12-31"); z = lambda s: ((s - s.loc["1991":"2018"].mean()) / s.loc["1991":"2018"].std())
mon = lambda s, lag=0: z(s).reindex((t.to_period("M") - lag).to_timestamp()).to_numpy(); dl = lambda n, lag=0: z(D[n]).reindex((t - pd.Timedelta(days=lag)).normalize()).to_numpy()
FX = {"trend": [(C.y + C.d / 365.25 - 2005) / 10], "oni": [mon(M.oni)], "oni, lags 0 3 6": [mon(M.oni, l) for l in (0, 3, 6)], "wwv": [mon(M.wwv)], "wwv lag 6": [mon(M.wwv, 6)], "qbo": [mon(M.qbo30), mon(M.qbo50)],
      "ao+aao (5 d)": [dl("ao"), dl("aao")], "nao+pna (5 d)": [dl("nao"), dl("pna")], "rmm (5 d)": [dl("rmm1"), dl("rmm2")], "rmm lags 0 10 20": [dl(n, l) for n in ("rmm1", "rmm2") for l in (0, 10, 20)], "ao aao nao pna, 30 d before": [dl(n, 30) for n in ("ao", "aao", "nao", "pna")]}
FX["all slow (oni wwv qbo trend)"] = FX["oni"] + FX["wwv"] + FX["qbo"] + FX["trend"]; FX["all the model has"] = FX["all slow (oni wwv qbo trend)"] + FX["ao+aao (5 d)"] + FX["nao+pna (5 d)"] + FX["rmm (5 d)"]
# jet position and strength: monthly anomalies of zonal-mean 10 km ERA5 wind in 5 degree bands from the pairs file, leading 2 patterns per hemisphere (<= 2018)
m = np.load(wc.S + "pairs_meta.npz"); E = np.load(wc.S + "pairs_era.npy", mmap_mode="r"); pt = pd.DatetimeIndex(m["t"]); e = np.array(E[:, 0, int(np.argmin(np.abs(wc.h - 10000)))]); lb = np.floor(m["lat"] / 5).astype(int)
Q = pd.DataFrame(dict(p=m["point"], y=pt.year, m=pt.month, e=e, lb=lb)); own = {p for p in np.unique(Q.p)}
cl = Q[Q.y <= 2018].groupby(["p", "m"]).e.mean().rename("c"); Q = Q.join(cl, on=["p", "m"]); Q["a"] = Q.e - Q.c; J = {}
for hn, (a, b) in dict(N=(4, 13), S=(-13, -4)).items():
    T = Q[(Q.lb >= a) & (Q.lb < b)].groupby(["y", "m", "lb"]).a.mean().unstack("lb"); T = T.loc[:, T.notna().mean() > .9].fillna(0); f = T.index.get_level_values(0) <= 2018; U = np.linalg.svd(T[f].to_numpy() - T[f].to_numpy().mean(0), full_matrices=False)[2][:2]
    P = T.to_numpy() @ U.T; ix = pd.to_datetime(dict(year=T.index.get_level_values(0), month=T.index.get_level_values(1), day=1)).to_numpy()
    for q in (0, 1): s = pd.Series(P[:, q], pd.DatetimeIndex(ix)).sort_index(); J[hn, q] = z(s)
jm = lambda lag: [J[a].reindex((t.to_period("M") - lag).to_timestamp()).to_numpy() for a in J]
FX["jet, same month (not available, reference)"] = jm(0); FX["jet, month before"] = jm(1)
# own anomaly of the month before: band mean, needs the station's recent balloons (reference)
per = (C.y - 1991) * 12 + t.month.to_numpy() - 1; bm = np.stack([np.nanmean(X[:, v][:, bd], 1) for v in (0, 1) for bd in wc.BD.values()], 1); key = C.s * 400 + per; good = np.isfinite(bm).all(1); n_ = np.bincount(key[good], minlength=44 * 400)
mm = np.stack([np.bincount(key[good], bm[good, j], 44 * 400) / np.where(n_ >= 10, n_, np.nan) for j in range(4)], 1); FX["own month before (reference)"] = [np.where(per > 0, mm[np.maximum(key - 1, 0), j], np.nan) for j in range(4)]
print("\nfeatures ready", round(time.time() - t0), "s", flush=True)

rng = np.random.default_rng(1); ev = np.concatenate([(lambda i: i[rng.choice(len(i), min(60, len(i)), replace=False)])(ix[C.y[ix] == y]) for ix in C.ix if F[ix].sum() > 300 for y in (2019, 2020, 2021)])
pool = {n: (lambda i: i[np.random.default_rng(int(n)).choice(len(i), min(150, len(i)), replace=False)])(C.pool(C.s[n], C.d[n], C.hr[n], 2018, 30)) for n in ev}; ev = np.array([n for n in ev if len(pool[n]) >= 60]); bo = wc.Boot(C.s[ev]); print("judged on", len(ev), "soundings 2019-21,", len(np.unique(C.s[ev])), "stations")
co, si = np.cos(2 * np.pi * C.d / 365.25), np.sin(2 * np.pi * C.d / 365.25); yb = C.y % 4; LAM = [30., 100., 300., 1000., 3000., 10000., 1e5]


def fit(A, groups):
    """A (n, q); one ridge per group of rows; lambda per output block chosen on 4 year blocks inside <= 2018, one value per variable and band over all groups"""
    n_, q = A.shape; sse = np.zeros((len(LAM), 4)); st = []; Y = np.nan_to_num(X.reshape(n_, -1)); w = np.isfinite(X).reshape(n_, -1)
    for i in groups:
        f = i[F[i]]; f = f[np.isfinite(X[f]).mean((1, 2)) > .7]; GG = np.stack([A[f[yb[f] == b]].T @ A[f[yb[f] == b]] for b in range(4)]); BB = np.stack([A[f[yb[f] == b]].T @ Y[f[yb[f] == b]] for b in range(4)]); st.append((GG.sum(0), BB.sum(0)))
        for b in range(4):
            for l, lam in enumerate(LAM):
                k_ = np.linalg.solve(GG.sum(0) - GG[b] + lam * np.eye(q), BB.sum(0) - BB[b]); d = ((k_ * (GG[b] @ k_)).sum(0) - 2 * (k_ * BB[b]).sum(0)).reshape(2, 23)   # change of squared error against zero
                for ci, (v, bd) in enumerate((v, bd) for v in (0, 1) for bd in wc.BD.values()): sse[l, ci] += d[v, bd].sum()
    o = np.zeros((44, q, 2, 23)); bl = sse.argmin(0)
    for i, (g_, b_) in zip(groups, st):
        for ci, (v, bd) in enumerate((v, bd) for v in (0, 1) for bd in wc.BD.values()):
            if sse[bl[ci], ci] < 0: o[np.ix_(np.unique(C.s[i]), np.arange(q), [v], np.flatnonzero(bd))] = np.linalg.solve(g_ + LAM[bl[ci]] * np.eye(q), b_)[:, (v * 23 + np.flatnonzero(bd))][None, :, None, :]
    return o, [LAM[l] if sse[l, c_] < 0 else 0 for c_, l in enumerate(bl)]


def run(A=None, k_=None):
    out = np.full((len(ev), 2, 23), np.nan)
    for j, n in enumerate(ev):
        e_ = X[pool[n]] if A is None else X[pool[n]] + np.tensordot(A[n] - A[pool[n]], k_[C.s[n]], (1, 0)); out[j] = wc.fair(e_[None], X[n][None])[0]
    return wc.band(out)


base = run(); print("base CRPS", {a: round(float(np.nanmean(b)), 3) for a, b in base.items()}, flush=True); rows = {}
gs = [i for i in C.ix if F[i].sum() > 300]; gz = [np.flatnonzero(np.isin(C.s, np.flatnonzero(zone == q_))) for q_ in range(5)]
for nm, f in FX.items():
    f = np.nan_to_num(np.stack(f, 1)).astype(float); A = np.concatenate([f, f * co[:, None], f * si[:, None]], 1)
    for how, g in (("station", gs), ("zone", gz)):
        if how == "zone" and ("jet" in nm or "own" in nm): continue
        k_, l = fit(A, g); r = run(A, k_); rows[nm, how] = {**{a: bo.txt(r[a], base[a]) for a in cells}, "ridge": l}
    print(nm, round(time.time() - t0), "s", flush=True)
pd.set_option("display.width", 250); print("\nB. CRPS change on 2019-21, % [95 %, stations]; ridge 0 = cross-validation rejects the index"); print(pd.DataFrame(rows).T.to_string())
# ---- C: hour of day: pool with all hours, with and without the harmonic hour correction
o1, o2 = (np.full((len(ev), 2, 23), np.nan) for _ in range(2))
for j, n in enumerate(ev):
    i = C.pool(C.s[n], C.d[n], C.hr[n], 2018, 30, None); i = i[np.random.default_rng(int(n)).choice(len(i), min(150, len(i)), replace=False)]; f = C.ix[C.s[n]]
    o1[j] = wc.fair(X[i][None], X[n][None])[0]; o2[j] = wc.fair(C.x[i][None], C.x[n][None])[0]
o0 = np.stack([wc.fair(C.x[pool[n]][None], C.x[n][None])[0] for n in ev]); a, b, c_ = wc.band(o0), wc.band(o1), wc.band(o2)
print("\nC. against the raw pool (+-2 h): seasonal and hour means removed", {q: bo.txt(base[q], a[q]) for q in cells}, "\n   all hours, means removed", {q: bo.txt(b[q], a[q]) for q in cells}, "\n   all hours, raw (hour ignored)", {q: bo.txt(c_[q], a[q]) for q in cells})
print(round(time.time() - t0), "s")
