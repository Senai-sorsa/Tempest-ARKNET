"""Part A, second half: random streams, QBO input, F1a inputs on high ground, forecast information above 18 km.
Usage: a2_drivers.py <members.pkl> <s34_rows.npz>. Balloons: comparison stations <= 2021 only (never trained on by strat_v2_fit2021).
Pass rules, set before the run (FAIL = issue proven):
 B1 same seed gives the generator and the extension the same normals: with n=1 per seed (300 seeds) the share of |corr| > 0.2 between the
    extension's own noise and the 1-18 km profile must be <= 2x that of a control with unrelated extension seeds (and <= 1 %)
 B2 per member QBO below and above 18 km must agree: corr >= 0.99 (index table cut at 2021-12, target 2022-12: no later value used)
 B3 QBO from the ridge at 1..12 months: tropical (|lat| <= 15) u CRPS at 19-34 km against observed QBO <= +2 %
 B4 a date with no index value gives a clear ValueError or a flagged answer, not a KeyError; the 0-18 km part alone decides nothing
 B5 F1a inputs clamped below the model top on high ground move the served T, u means at 36-76 km by <= 0.5 K, 0.5 m/s
 B6 (size only) CRPS gain at 19-34 km if the extension also saw a 20 km value with a forecast-like error, by conditioning its own copula"""
import pickle, sys, time
import numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
from scipy.stats import norm
from tempest_arknet import api
from tempest_weather import _core
from tempest.ingest import indices, index_forecast as IF
from tempest.output import upper_f1a as uf
from tempest.output.strat_ext import EXT_M, VARS, StratExt, features
P = pickle.load(open(sys.argv[1], "rb")); T0 = time.time(); E = len(EXT_M)
S = lambda x: print(x, flush=True)

S("B1 shared random stream")
site, t, atm, _ = P["mid", "jan"]; ext1 = api._strat_ext(api.STRAT_BUNDLE); q = api._qbo_table().loc["2021-01-01", ["qbo30", "qbo50"]].to_numpy(float)
i3 = [int(np.flatnonzero(_core.HEIGHTS == h)[0]) for h in (16000, 17000, 18000)]; lev = [int(np.argmin(abs(_core.HEIGHTS - h))) for h in range(1000, 18001, 1000)]
ga = api._global_runtime(api.GLOBAL_BUNDLE); low, zs, zc = [], [], []
for s in range(300):
    a, _i = api._global_climate_set(site, t, 1, s); low.append(np.concatenate([a[c][0, lev] for c in ("u", "v", "T")]))
    top = {c: a[c][:, i3] for c in ("u", "v", "T")}; mu, sd = ext1.predict(features(site.lat, site.lon, t.tz_convert(None).to_datetime64(), site.elev_m, top, q[None]))
    for sd_, o in ((s, zs), (s + 10**6, zc)):
        y = ext1.sample(site.lat, site.lon, t.tz_convert(None).to_datetime64(), site.elev_m, top, q[None], seed=sd_); o.append((np.concatenate([y[v][0] - top[v][0, -1] for v in VARS]) - mu[0]) / sd[0])
low, zs, zc = map(np.array, (low, zs, zc)); st = lambda x: (x - x.mean(0)) / x.std(0)
R, C = st(low).T @ st(zs) / 300, st(low).T @ st(zc) / 300
sh, co = (np.abs(R) > .2).mean() * 100, (np.abs(C) > .2).mean() * 100
S(f"  noise_dim {ga.noise_dim}; |corr|>0.2: same seed {sh:.2f} %, control {co:.2f} %; max {np.abs(R).max():.2f} / {np.abs(C).max():.2f} -> {'PASS' if sh <= max(2 * co, 0) and sh <= 1 else 'FAIL'}  ({time.time() - T0:.0f}s)")
eps = np.random.default_rng(5).standard_normal((1, ga.noise_dim)); ez = np.random.default_rng(5).standard_normal((1, 42)); m = min(42, ga.noise_dim); S(f"  first {m} normals identical: {np.array_equal(eps[0, :m], ez[0, :m])}")

S("B2 QBO draws below / above 18 km, same member")
tab = api._qbo_table(); tab = tab[tab.index < "2022-01-01"]; last = tab.index[-1]
for h in (3, 12):
    a, b = IF.draw(tab, last, h, 200, np.random.default_rng(7))[:, 1:3], IF.draw(tab, last, h, 200, np.random.default_rng([7, 1]))[:, 1:3]; r = np.corrcoef(a[:, 0], b[:, 0])[0, 1]
    S(f"  {h} months: corr qbo30 {r:+.2f}, rms difference {np.sqrt(((a - b) ** 2).mean(0)).round(1)} m/s (qbo30, qbo50) -> {'PASS' if r >= .99 else 'FAIL'}")

S("B4 date without an index value")
old = api._qbo_table
for w, cut in (("1975-01-15 12:00", None), ("2022-12-15 12:00", "2022-01-01"), ("2031-01-15 12:00", "2022-01-01")):
    api._qbo_table = (lambda: tab) if cut else (lambda: old()[lambda d: d.index < "2022-01-01"])
    try:
        x, f = api._balloon_extension(site, pd.Timestamp(w, tz="UTC"), atm, 7); S(f"  {w}: ok, {f[-1]}")
    except Exception as e: S(f"  {w}: {type(e).__name__}: {str(e)[:90]}")
api._qbo_table = old; S(f"  index table: {old().index[0]:%Y-%m} .. {old().index[-1]:%Y-%m}, months missing inside: {len(pd.date_range(old().index[0], old().index[-1], freq='MS')) - len(old())}")

S("B5 F1a with the run's full column as input, minus as served (means over 100 runs; T K, u m/s at 36 / 46 / 56 / 66 / 76 km)")
for k in [("mid", "jan"), ("high", "jan"), ("high", "jul"), ("plat", "jan"), ("plat", "jul"), ("spole", "jan"), ("spole", "jul")]:
    site, t, atm, _ = P[k]; el = site.elev_m; strat, _f = api._balloon_extension(site, t, atm, 7); H = _core.HEIGHTS.astype(float); B = uf.load(); tt = t.tz_convert(None)
    zin = uf.geometric(uf.Z[uf.IN_K]); r = []; n = len(atm["T"])
    for full in (False, True):
        X = np.zeros((n, 5, uf.Z.size)); zz = el + (np.concatenate([H, strat["ext_m"]]) if full else np.concatenate([[18000.], strat["ext_m"]]))
        for i, c in enumerate(("T", "u", "v")): X[:, i, uf.IN_K] = np.stack([np.interp(zin, zz, y) for y in np.column_stack([atm[c] if full else atm[c][:, -1:], strat[c]])])
        X[:, 3, uf.IN_K] = uf.o3_column(B, site.lat, site.lon, tt.month - 1, tt.hour)[None]
        zp = np.linspace(el + 18000, zin[-1], 65); Tz = np.stack([np.interp(zp, el + np.concatenate([[18000.], strat["ext_m"]]), y) for y in np.column_stack([atm["T"][:, -1:], strat["T"]])])
        X[:, 4, uf.K34] = np.log(atm["p"][:, -1]) - (9.80665 * (6371000 / (6371000 + (zp[1:] + zp[:-1]) / 2)) ** 2 * np.diff(zp) / (287.05 * (Tz[:, 1:] + Tz[:, :-1]) / 2)).sum(1)
        r.append(uf.draws_TUV(B, X, site.lat, site.lon, tt.month - 1, float(tt.dayofyear - 1), float(tt.hour), 7)[1:3])
    j = [0, 5, 10, 15, 20]; dT, dU = (r[1][0] - r[0][0]).mean(0), (r[1][1] - r[0][1]).mean(0); w = max(np.abs(dT).max() / .5, np.abs(dU).max() / .5)
    S(f"  {k[0]:5s} {k[1]} {el:5.0f} m  T {dT[j].round(2)} max {np.abs(dT).max():.2f}  u {dU[j].round(2)} max {np.abs(dU).max():.2f} -> {'PASS' if w <= 1 else 'FAIL'}")

S("balloons, comparison stations <= 2021")
Z = np.load(sys.argv[2]); g = Z["grp"]; yr = Z["time"].astype("datetime64[Y]").astype(int) + 1970; HH = Z["heights"]; rng = np.random.default_rng(3)
IC = [int(np.flatnonzero(HH == h)[0]) for h in (16000, 17000, 18000)]; IE = [int(np.flatnonzero(HH == h)[0]) for h in EXT_M]; lat = Z["lat"].astype(float)
trop = rng.permutation(np.flatnonzero((g == 2) & (yr >= 2000) & (yr <= 2021) & (abs(lat) <= 15)))[:4000]; oth = rng.permutation(np.flatnonzero((g == 2) & (yr <= 2021) & (abs(lat) > 15)))[:8000]
raw = {v: Z[v] for v in VARS}; ext = StratExt("models/global/strat_v2_fit2021"); lon, tim, elv, qb, sta = Z["lon"].astype(float), Z["time"], Z["elev"], Z["qbo"], Z["st"]
def get(i):
    f = lambda v, c: np.where(raw[v][i][:, c] == -32768, np.nan, raw[v][i][:, c] / 10.0)
    top = {v: f(v, IC) for v in VARS}; return top, np.concatenate([f(v, IE) - top[v][:, -1:] for v in VARS], 1)
def crps(x, y):
    x = np.sort(x, 0); n = len(x); w = (2 * np.arange(1, n + 1) - n - 1)[:, None, None]; return np.abs(x - y).mean(0) - (w * x).sum(0) / (n * (n - 1))
def ci(a, b, s, nb=500):
    u, k = np.unique(s, return_inverse=True); ok = np.isfinite(a) & np.isfinite(b); A, Bb = np.bincount(k[ok], a[ok], len(u)), np.bincount(k[ok], b[ok], len(u)); w = np.random.default_rng(0).multinomial(len(u), np.full(len(u), 1 / len(u)), nb)
    q = np.percentile(100 * ((w @ A) / (w @ Bb) - 1), [2.5, 97.5]); return f"{100 * (A.sum() / Bb.sum() - 1):+.1f} % [{q[0]:+.1f}, {q[1]:+.1f}]"
BD = {"19-22": range(0, 4), "23-26": range(4, 8), "27-30": range(8, 12), "32-34": range(12, 14)}

S("B3 QBO by ridge forecast instead of observed (targets 2000-2021, 40 draws, tropics)")
top, Y = get(trop); full = indices.load("data/raw/indices"); full = full[full.index < "2022-01-01"]; mon = pd.DatetimeIndex(tim[trop]).to_period("M").to_timestamp(); um = np.unique(mon)
e = np.random.default_rng(1).standard_normal((40, len(trop), 42)) @ ext.L.T
def score(Q):
    out = []
    for m in range(40):
        mu, sd = ext.predict(features(lat[trop], lon[trop], tim[trop], elv[trop], top, Q[m])); out.append(mu + sd * e[m])
    return crps(np.array(out), Y)
c0 = score([qb[trop]] * 40); comp = full.dropna(subset=["oni", "qbo30", "qbo50", "wwv"])
for h in (1, 3, 6, 12):
    Q = np.zeros((40, len(trop), 2)); err = []
    for m in um:
        o = pd.Timestamp(m) - pd.DateOffset(months=h); d = IF.draw(comp, o, h, 40, np.random.default_rng([h, int(pd.Timestamp(m).value % 2**31)]))[:, 1:3]; Q[:, np.flatnonzero(mon == m)] = d[:, None]; err.append(d.mean(0) - comp.loc[m, ["qbo30", "qbo50"]].to_numpy(float))
    c = score(Q); r = [ci(np.nanmean(c[:, list(b)], 1), np.nanmean(c0[:, list(b)], 1), sta[trop]) for b in BD.values()]
    S(f"  {h:2d} months: qbo30/50 rmse {np.sqrt((np.array(err) ** 2).mean(0)).round(1)} | u CRPS " + " | ".join(f"{k} {x}" for k, x in zip(BD, r)) + f"   ({time.time() - T0:.0f}s)")

S("B6 extension told a 20 km value (error sd u,v / T), by conditioning its own noise matrix; CRPS change, Gaussian; needs no new training")
from math import pi
cg = lambda y, m, s: s * ((y - m) / s * (2 * norm.cdf((y - m) / s) - 1) + 2 * norm.pdf((y - m) / s) - 1 / np.sqrt(pi))
CC = ext.L @ ext.L.T; oi = np.array([v * E + 1 for v in range(3)])
for nm, idx in (("tropics", trop), ("other", oth)):
    top, Y = get(idx); mu, sd = ext.predict(features(lat[idx], lon[idx], tim[idx], elv[idx], top, qb[idx])); base = cg(Y, mu, sd); ok = np.isfinite(Y[:, oi]).all(1)
    var = [1 - np.nanmean((Y - mu)[:, v * E:(v + 1) * E] ** 2, 0) / np.nanvar(Y[:, v * E:(v + 1) * E], 0) for v in range(3)]
    for eu, eT in ((0.5, 0.3), (2.0, 1.0), (4.0, 1.5), (6.0, 2.5)):
        er = np.array([eu, eu, eT]); yo = Y[:, oi] + np.random.default_rng(2).standard_normal((len(idx), 3)) * er; so = sd[:, oi]
        A = CC[np.ix_(oi, oi)][None] + np.einsum("ni,ij->nij", (er / so) ** 2, np.eye(3)); K = np.einsum("hj,njk->nhk", CC[:, oi], np.linalg.inv(A))
        m2 = mu + sd * np.einsum("nhk,nk->nh", K, (yo - mu[:, oi]) / so); s2 = sd * np.sqrt(np.maximum(1 - np.einsum("nhk,hk->nh", K, CC[:, oi]), 1e-3)); c = cg(Y, m2, s2)
        S(f"  {nm} err {eu}/{eT}: " + " || ".join(v + " " + " | ".join(f"{k} {ci(np.nanmean(c[:, [i * E + x for x in b]], 1)[ok], np.nanmean(base[:, [i * E + x for x in b]], 1)[ok], sta[idx][ok])}" for k, b in BD.items()) for i, v in enumerate(VARS)))
S(f"done {time.time() - T0:.0f}s")
