"""Do the 19-34 km repairs work together as one 0-30 km column? DEV balloons 2022-23, 0-18 km members of the recipe of record (100 each), then the tool's 19-34 km sampler from each
member's own 16-18 km. Arms: served; links (s1.183); links + calm/stormy factor (s1.185); all + QBO line (s1.188 b).
Measures: landing point of a parachute released at 24 / 30 km (as f1), largest 1-2 km wind change 19-30 km, mean T 19-30 km.
RULE (before the run): "all" is fine as a column if no measure is worse than served by > .5 % with a station range above 0, landing ellipses hold .87-.93, and the largest-shear score is better."""
import sys, os; sys.path[:0] = [".", "scripts/global", "docs/ideas/upper_levels_2026-12-22/scripts_short_waves", "docs/ideas/upper_levels_2026-12-22/scripts_extremes"]
import numpy as np, pandas as pd
import strat_links as SL, heavy_tails as HT
from scipy.stats import f as Fd
from tempest.output import strat_ext as se
from tempest.ingest import indices
import rebuild_bench as RB, earthgram_global as EG
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split("import rebuild_bench as RB, earthgram_global as EG")[1])
cd = c[dev].reset_index(drop=True); n = len(cd); ct = pd.to_datetime(cd.time_utc).values.astype("datetime64[h]")
d = dict(np.load("data/train/strat_rows.npz")); yy = d["time"].astype("datetime64[Y]").astype(int) + 1970; k = np.flatnonzero((yy == 2022) | (yy == 2023)); key = {}
hj = [int(np.flatnonzero(d["heights"] == h)[0]) for h in se.EXT_M]; nm = d["station"][d["st"][k]]
for s, t, r in zip(nm, d["time"][k], k): key.setdefault(s, []).append((t, r))
row = np.full(n, -1)
for i, (s, t) in enumerate(zip(cd.station, ct)):
    q = [(abs((a - t) / np.timedelta64(1, "h")), r) for a, r in key.get(s, [])]
    if q and min(q)[0] <= 2: row[i] = min(q)[1]
U = np.stack([d[v][row][:, hj].astype(float) for v in "uvT"], 1); U[U < -9000] = np.nan; U /= 10; U[row < 0] = np.nan
tab = indices.load("data/raw/indices").dropna(subset=["qbo30", "qbo50"]); tab.index = pd.DatetimeIndex(tab.index); tab = tab[(tab.index >= "2020") & (tab.index < "2024-02")][["qbo30", "qbo50"]]
s0 = tab.index.values.astype("datetime64[h]").astype(float); mid = s0 + tab.index.days_in_month.values * 12.; hh = ct.astype(float)
Q = {"hard": tab.values[np.searchsorted(s0, hh, "right") - 1], "line": np.stack([np.interp(hh, mid, tab.values[:, j]) for j in (0, 1)], 1)}
z = np.load(f"data/kit/rebuild/{sys.argv[1]}.npz"); assert list(z["case"]) == c.case.tolist(); X0 = np.stack([z[v][dev].astype(float) for v in "uvT"], 2); j18 = [int(np.flatnonzero(H == h)[0]) for h in se.TOP_M]
ext = se.StratExt("models/global/strat_v2_fit2021"); lk = SL.load(); M, ne = X0.shape[1], len(se.EXT_M); G = np.r_[H, se.EXT_M]; dz = np.gradient(G); w = 8 * np.exp(G / 14400.)
have = np.isfinite(Y).all(-1); e30 = se.EXT_M <= 30000; TOPS = (24000, 30000); W = np.stack([np.where(G <= t, dz / w, 0) for t in TOPS]) / 1e3
ARMS = ("served", "links", "links+storm", "all"); up = {a: np.zeros((n, M, 3, ne), np.float32) for a in ARMS}; fin = np.isfinite(X0).all((1, 2, 3))
for i in range(n):
    top = {v: X0[i][:, a][:, j18] for a, v in enumerate("uvT")}; e = np.random.default_rng(i).standard_normal((M, 3 * ne)); sc = HT.scale(cd.lat[i], M, i)
    for q in ("hard", "line"):
        F = se.features(cd.lat[i], cd.lon[i], ct[i], cd.elev[i], top, np.tile(Q[q][i], (M, 1))); mu, sd = ext.predict(F); ln = np.einsum("nij,nj->ni", np.linalg.cholesky(SL.links(lk, F, sd)), e)
        for a, zz in ((("served", e @ ext.L.T), ("links", ln), ("links+storm", ln * sc)) if q == "hard" else (("all", ln * sc),)):
            up[a][i] = (mu + sd * zz).reshape(M, 3, ne) + np.stack([top[v][:, -1:] for v in "uvT"], 1)
R = {}; us = np.unique(st); rng = np.random.default_rng(0); print("cases", n, "with a balloon to 24 / 30 km", [int((have.all(1) & np.isfinite(U[:, :2][:, :, se.EXT_M <= t]).all((1, 2)) & fin).sum()) for t in TOPS])
def one(x, t): return EG.crps(x[..., None], t[:, None])[:, 0]
for a in ARMS:
    x = np.concatenate([X0[:, :, :2], up[a][:, :, :2]], 3); tr = np.concatenate([Y.transpose(0, 2, 1), U[:, :2]], 2); o = {}
    for i, t in enumerate(TOPS):
        g = fin & np.isfinite(tr[:, :, G <= t]).all((1, 2)); xl = np.einsum("nmch,h->nmc", x[g], W[i]); yl = np.einsum("nch,h->nc", np.nan_to_num(tr[g]), W[i]); v = np.full(n, np.nan); v[g] = es(xl, yl); o[f"land {t // 1000}"] = v
        ins, er, sp, ev = inside(xl, yl); print(f"{a:12s} landing from {t // 1000} km n {g.sum()} inside90 {ins.mean():.3f} err/spread {np.sqrt(er.sum() / sp.sum()):.2f} bias E {ev[:, 0].mean():+.2f} N {ev[:, 1].mean():+.2f} km")
    g = fin & np.isfinite(U[:, :, e30]).all((1, 2)); stp = np.diff(se.EXT_M[e30]) / 1e3
    sh = lambda q: (np.hypot(*np.moveaxis(np.diff(q[..., :2, :][..., e30], axis=-1), -2, 0)) / stp).max(-1)
    for nm_, f in (("max shear", sh), ("mean T", lambda q: q[..., 2, :][..., e30].mean(-1)), ("mean u", lambda q: q[..., 0, :][..., e30].mean(-1)), ("mean v", lambda q: q[..., 1, :][..., e30].mean(-1))):
        p, t = f(up[a][g].astype(float)), f(U[g]); v = np.full(n, np.nan); v[g] = one(p, t); o[nm_] = v; r = (p < t[:, None]).mean(1); print(f"{a:12s} {nm_:10s} n {g.sum()} balloon {t.mean():.2f} members {p.mean():.2f} | below 5 % {np.mean(r < .05):.3f} above 95 % {np.mean(r > .95):.3f}")
    R[a] = o
for a in ARMS[1:]:
    for m in R[a]:
        p, b = R[a][m], R["served"][m]; q = np.isfinite(p) & np.isfinite(b); A = np.array([p[q & (st == s)].sum() for s in us]); B = np.array([b[q & (st == s)].sum() for s in us]); r = rng.integers(0, len(us), (2000, len(us))); g = 100 * (A[r].sum(1) / B[r].sum(1) - 1)
        print(f"{a:12s} {m:10s} vs served {100 * (A.sum() / B.sum() - 1):+.2f} % [{np.quantile(g, .025):+.2f},{np.quantile(g, .975):+.2f}]")
