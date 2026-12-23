"""Own-past test at 19-34 km. A station's own past balloons (1995-2021, same season and hour) against the sampler fed with THE SAME past balloons' real 16-18 km values: any loss is the sampler's own fault.
Truth = balloons 2022-23, look only, nothing fitted. Arms: served noise (one matrix) and links + storm factor (s1.183, s1.185), QBO on the smooth line. 40 members, station bootstrap. << = own past better by > 3 %, range below 0."""
import sys, time; sys.path[:0] = [".", "docs/ideas/upper_levels_2026-12-22/scripts_short_waves", "docs/ideas/upper_levels_2026-12-22/scripts_extremes"]
import numpy as np, pandas as pd
import strat_links as SL, heavy_tails as HT
from tempest.output import strat_ext as se
from tempest.ingest import indices
t0 = time.time(); d = dict(np.load("data/train/strat_rows.npz")); HH = d["heights"]; Z = se.EXT_M; hj = [int(np.flatnonzero(HH == h)[0]) for h in np.r_[se.TOP_M, Z]]; j30 = hj[3:][int(np.flatnonzero(Z == 30000)[0])]
tm = d["time"]; yy = tm.astype("datetime64[Y]").astype(int) + 1970; ok = (yy >= 1995) & (yy <= 2023) & (d["T"][:, j30] > -9000) & (d["u"][:, j30] > -9000) & ~np.isin(d["st"], [713, 714, 881]); r = np.flatnonzero(ok)
r = r[np.all([(d[v][r][:, hj[:15]] > -9000).all(1) for v in "uvT"], 0)]; X = np.stack([d[v][r][:, hj].astype(np.float32) for v in "uvT"], 1); X[X < -9000] = np.nan; X /= 10
st, tt, la, lo, el = d["st"][r], tm[r], d["lat"][r], d["lon"][r], d["elev"][r]; Y = yy[r]; doy = (tt - tt.astype("datetime64[Y]")).astype(int) / 24.; hr = tt.astype("datetime64[h]").astype(int) % 24; print("rows", len(r), f"{time.time() - t0:.0f} s", flush=True)
tab = indices.load("data/raw/indices").dropna(subset=["qbo30", "qbo50"]); tab.index = pd.DatetimeIndex(tab.index); tab = tab[tab.index < "2024-02"][["qbo30", "qbo50"]]; mid = tab.index.values.astype("datetime64[h]").astype(float) + tab.index.days_in_month.values * 12.
ext = se.StratExt("models/global/strat_v2_fit2021"); lk = SL.load(); M = 40; rg = np.random.default_rng(0); cyc = lambda a, p: abs((a + p / 2) % p - p / 2); O = {"own": [], "served": [], "links": []}; T, S, LA = [], [], []
for s in np.unique(st):
    k = np.flatnonzero(st == s); past, new = k[Y[k] <= 2021], k[Y[k] >= 2022]
    if len(new) < 5 or len(past) < 300: continue
    for i in rg.choice(new, 5, False):
        q = past[(cyc(doy[past] - doy[i], 365.25) < 20) & (cyc(hr[past] - hr[i], 24) <= 3)]
        if len(q) < M: continue
        p = rg.choice(q, M, False); top = {v: X[p, a, :3].astype(float) for a, v in enumerate("uvT")}; qb = [np.interp(float(tt[i].astype(int)), mid, tab.values[:, j]) for j in (0, 1)]
        F = se.features(la[i], lo[i], tt[i], el[i], top, np.tile(qb, (M, 1))); mu, sd = ext.predict(F); e = rg.standard_normal((M, mu.shape[1])); b = np.stack([top[v][:, -1:] for v in "uvT"], 1)
        O["own"].append(X[p, :, 3:]); O["served"].append((mu + sd * (e @ ext.L.T)).reshape(M, 3, -1) + b); O["links"].append((mu + sd * np.einsum("nij,nj->ni", np.linalg.cholesky(SL.links(lk, F, sd)), e) * HT.scale(la[i], M, int(i))).reshape(M, 3, -1) + b)
        T.append(X[i, :, 3:]); S.append(s); LA.append(la[i])
O = {a: np.array(v, float) for a, v in O.items()}; T, S, LA = np.array(T, float), np.array(S), np.array(LA); us = np.unique(S); print("cases", len(T), "stations", len(us), f"{time.time() - t0:.0f} s", flush=True)
np.savez_compressed(sys.argv[1], T=T, S=S, LA=LA, **O) if len(sys.argv) > 1 else None
def crps(x, t):
    x = np.sort(x, 1); m = x.shape[1]; w = 2 * np.arange(1, m + 1) - m - 1; return abs(x - t[:, None]).mean(1) - (x * w).sum(1) / (m * (m - 1))
z30 = Z <= 30000; at = lambda x, h: x[..., int(np.flatnonzero(Z == h)[0])]; tr = np.trapezoid
def line(n, f, sel=None):
    g = np.ones(len(T), bool) if sel is None else sel; t = f(T); g = g & np.isfinite(t); C = {a: crps(f(O[a][g]), t[g]) for a in O}; ss = np.searchsorted(us, S[g]); A = {a: np.bincount(ss, C[a], len(us)) for a in O}; R = rg.integers(0, len(us), (600, len(us))); o = []
    for a in ("served", "links"): w = 100 * (A["own"][R].sum(1) / A[a][R].sum(1) - 1); m = 100 * (A["own"].sum() / A[a].sum() - 1); lo_, hi = np.quantile(w, [.025, .975]); o.append(f"own vs {a} {m:+6.1f} [{lo_:+.1f},{hi:+.1f}]" + (" <<" if m < -3 and hi < 0 else "   "))
    cv = [np.mean((t[g] >= np.quantile(f(O[a][g]), .05, 1)) & (t[g] <= np.quantile(f(O[a][g]), .95, 1))) for a in O]; print(f"  {n:26s} n {g.sum():5d} {o[0]} {o[1]} in 5-95 own/served/links {cv[0]:.2f} {cv[1]:.2f} {cv[2]:.2f} | mean seen {t[g].mean():7.2f} own {f(O['own'][g]).mean():7.2f} links {f(O['links'][g]).mean():7.2f}", flush=True)
BE = {"all": None, "0-15": abs(LA) < 15, "15-35": (abs(LA) >= 15) & (abs(LA) < 35), "35-55": (abs(LA) >= 35) & (abs(LA) < 55), "55-90": abs(LA) >= 55}
for bn, sel in BE.items():
    print("==", bn)
    for a, v in enumerate("uvT"):
        for h in ((19000, 22000, 25000, 28000, 30000, 32000, 34000) if bn == "all" else (22000, 28000)): line(f"{v} {h // 1000} km", lambda x: at(x[..., a, :], h), sel)
        for h0, h1 in ((19000, 20000), (24000, 25000), (29000, 30000), (19000, 24000), (24000, 30000)): line(f"{v} change {h0 // 1000}-{h1 // 1000}", lambda x: at(x[..., a, :], h1) - at(x[..., a, :], h0), sel)
    q = lambda x: x[..., z30]; dT = lambda x: np.diff(q(x[..., 2, :])) / np.diff(Z[z30]) * 1e3
    line("largest 1 km wind change", lambda x: np.hypot(np.diff(q(x[..., 0, :])), np.diff(q(x[..., 1, :]))).max(-1), sel); line("steepest lapse", lambda x: dT(x).min(-1), sel); line("strongest inversion", lambda x: dT(x).max(-1), sel)
    line("T roughness", lambda x: abs(np.diff(q(x[..., 2, :]), 2)).mean(-1), sel); line("u roughness", lambda x: abs(np.diff(q(x[..., 0, :]), 2)).mean(-1), sel); line("coldest T", lambda x: q(x[..., 2, :]).min(-1), sel); line("top speed", lambda x: np.hypot(q(x[..., 0, :]), q(x[..., 1, :])).max(-1), sel)
    line("ln p drop 19-30 x100", lambda x: 100 * tr(9.80665 / 287.05 / q(x[..., 2, :]), Z[z30]), sel)
