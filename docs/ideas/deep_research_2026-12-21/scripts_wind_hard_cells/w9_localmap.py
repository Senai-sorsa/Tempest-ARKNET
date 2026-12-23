"""Is the wind response to the daily indices local (longitude dependent)? Uses the model's own index columns (tempest.ingest.vortex.lookup: 5-day means ending 2 days back), not w3's.
Response = regression of balloon anomalies on (ad, nao, pna, rmm1, rmm2) x (1, cos, sin year), ridge by year blocks inside the fit years, from
  own    : the station's own soundings          near500 / near1000 : training points of balloon_pairs within 3 widths, Gaussian weight, own place (< 60 km) left out          zone : all points of the zone, own place out
Scored (1) on the station pool: 2019-21 with fits <= 2018, 2022-23 with fits <= 2020; (2) on the stack: members + map - the net's own daily response (w7).
Fixed before the run: primary = near500 swapped for the net's response at full size; the other rows are for diagnosis."""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells")
import wc
from tempest.ingest.vortex import TABLES, lookup
t0 = time.time(); C = wc.Clim(); NM = ("ad", "ixnao", "ixpna", "ixrmm1", "ixrmm2"); T = {n: TABLES[n]() for n in NM}; cells = [f"{v} {b}" for v in "uv" for b in wc.BD]; cv = [(v, bd) for v in (0, 1) for bd in wc.BD.values()]; LAM = [30., 100., 300., 1000., 3000., 1e4, 1e5, 1e6]
def feat(lat, t):
    t = pd.DatetimeIndex(t); f = np.stack([np.nan_to_num(np.asarray(lookup(n, lat, t, T[n]), float).reshape(-1)) for n in NM], 1); w = 2 * np.pi * t.dayofyear.to_numpy() / 365.25; return np.concatenate([f, f * np.cos(w)[:, None], f * np.sin(w)[:, None]], 1).astype(np.float32)
def anom(x, d, hr, y, ix, last):
    o = np.full((len(x), 46), np.nan, np.float32)
    for i in ix:
        f = i[y[i] <= last]
        if len(f) > 300: o[i] = x[i].reshape(len(i), -1) - wc.harm(d[i], hr[i]) @ wc.hmean(np.asarray(x[f]).reshape(len(f), -1), wc.harm(d[f], hr[f]))
    return o
def dist(a, b, c, d): a, b, c, d = map(np.radians, (a, b, c, d)); return 6371 * np.arccos(np.clip(np.sin(a) * np.sin(c) + np.cos(a) * np.cos(c) * np.cos(b - d), -1, 1))
c0, _ = wc.cases("b5"); g = c0.groupby("station"); la = np.array([g.lat.first()[n] for n in C.names]); lo = np.array([g.lon.first()[n] for n in C.names]); zn = lambda a: np.where(np.abs(a) < 23.5, 0, np.where(np.abs(a) < 60, np.where(a > 0, 1, 2), np.where(a > 0, 3, 4)))
m = np.load(wc.S + "pairs_meta.npz"); P = np.load(wc.S + "pairs_obs.npy", mmap_mode="r"); pt = pd.DatetimeIndex(m["t"]); py, pd_, ph = pt.year.to_numpy(), pt.dayofyear.to_numpy(), pt.hour.to_numpy(); assert py.max() <= 2021 and C.y.max() <= 2021
up, inv = np.unique(m["point"], return_inverse=True); od = np.argsort(inv, kind="stable"); pix = np.split(od, np.flatnonzero(np.diff(inv[od])) + 1); pla, plo = (np.array([m[k][i[0]] for i in pix]) for k in ("lat", "lon"))
AP = feat(m["lat"], pt); AS = feat(la[C.s], C.t); print("features", round(time.time() - t0), "s", flush=True)


def grams(Y, A, y, ix, last):
    """per group: 4 year blocks of A'A, A'Y (rows with > 70 % of levels)"""
    G, B = np.zeros((len(ix), 4, 15, 15)), np.zeros((len(ix), 4, 15, 46))
    for s, i in enumerate(ix):
        f = i[y[i] <= last]; f = f[np.isfinite(Y[f]).mean(1) > .7]; b = y[f] % 4
        for q in range(4): r = f[b == q]; a = A[r].astype(float); G[s, q] = a.T @ a; B[s, q] = a.T @ np.nan_to_num(Y[r])
    return G, B


def solve(G, B):
    """G (44, 4, 15, 15): coefficient per station, one lambda per variable and band over all stations"""
    sse = np.zeros((len(LAM), 4)); E = np.eye(15); GS, BS = G.sum(1), B.sum(1); o = np.zeros((44, 15, 2, 23))
    for l, lam in enumerate(LAM):
        for q in range(4):
            k = np.linalg.solve(GS - G[:, q] + lam * E, BS - B[:, q]); e = ((k * (G[:, q] @ k)).sum(1) - 2 * (k * B[:, q]).sum(1)).sum(0).reshape(2, 23); sse[l] += [e[v, b].sum() for v, b in cv]
    bl = sse.argmin(0)
    for j, (v, b) in enumerate(cv):
        if sse[bl[j], j] < 0: o[:, :, v, b] = np.linalg.solve(GS + LAM[bl[j]] * E, BS)[:, :, v * 23 + np.flatnonzero(b)]
    return o, [LAM[l] if sse[l, j] < 0 else 0 for j, l in enumerate(bl)]


def run(tag, last):
    c, k = wc.cases(tag); q = c[k].reset_index(drop=True); t = pd.DatetimeIndex(q.time_utc); y = wc.bench(tag, tag + "_truth", k); st = q.station.map({n: i for i, n in enumerate(C.names)}).to_numpy(); An = feat(q.lat.to_numpy(), t)
    GS, BS = grams(anom(C.x, C.d, C.hr, C.y, C.ix, last), AS, C.y, C.ix, last); GP, BP = grams(anom(P, pd_, ph, py, pix, last), AP, py, pix, last); D = np.stack([dist(la[s], lo[s], pla, plo) for s in range(44)]); K = {"own": solve(GS, BS)}
    for nm, w in (("near500", np.where(D < 1500, np.exp(-(D / 500) ** 2 / 2), 0)), ("near1000", np.where(D < 3000, np.exp(-(D / 1000) ** 2 / 2), 0)), ("zone", (zn(la)[:, None] == zn(pla)[None]) * 1.0)):
        w = np.where(D < 60, 0, w); K[nm] = solve(np.einsum("sp,pqij->sqij", w, GP, optimize=True), np.einsum("sp,pqij->sqij", w, BP, optimize=True)); print(tag, nm, "points per station, median", int(np.median((w > .1).sum(1))), "min", (w > .1).sum(1).min())
    print(tag, "ridge", {n: v[1] for n, v in K.items()}, round(time.time() - t0), "s", flush=True); bo = wc.Boot(q.station.to_numpy())
    pool = [C.pool(st[n], t.dayofyear[n], t.hour[n], last, 30) for n in range(len(q))]; pool = [np.random.default_rng(n).choice(i, min(150, len(i)), replace=False) if len(i) >= 40 else None for n, i in enumerate(pool)]
    def clim(co):
        o = np.full(y.shape, np.nan)
        for n, i in enumerate(pool):
            if i is not None: o[n] = wc.fair((C.x[i] + (np.tensordot(An[n] - AS[i], co[st[n]], (1, 0)) if co is not None else 0))[None], y[n][None])[0]
        return wc.band(o)
    b0 = clim(None); print(f"\n{tag} (1) on the station pool, CRPS change %")
    for nm, (co, _) in K.items(): r = clim(co); print(f"  {nm:9s}", "  ".join(f"{z} {bo.txt(r[z], b0[z])}" for z in cells), flush=True)
    z7 = np.load(wc.S + f"neutral_{tag}_s100.npz"); assert list(z7["case"]) == q.case.astype(str).tolist(); O = z7["O"][..., wc.J]; R = O[0] - O[2]
    X = wc.bench(tag, wc.STACK[0] if tag == "dev" else "b5_lr4nf4k_msw3a", k); B = wc.band(wc.fair(X, y)); sc = lambda d: wc.band(wc.fair(X + d[:, None], y)); print(f"{tag} (2) on the stack, CRPS change %"); rows = {"net's daily response out": -R}
    for nm, (co, _) in K.items():
        M = np.einsum("nq,nqvl->nvl", An, co[st]); rows[f"{nm} swapped in"] = M - R; rows[f"{nm} swapped, half"] = (M - R) / 2
        cc = [np.corrcoef(M[:, v][:, b].ravel(), R[:, v][:, b].ravel())[0, 1] for v, b in cv]; print(f"  {nm:9s} correlation with the net's response", np.round(cc, 2), "rms map", [round(float(np.sqrt((M[:, v][:, b] ** 2).mean())), 2) for v, b in cv], "rms net", [round(float(np.sqrt(np.nanmean(R[:, v][:, b] ** 2))), 2) for v, b in cv])
    for nm, d in rows.items(): r = sc(d); print(f"  {nm:26s}", "  ".join(f"{z} {bo.txt(r[z], B[z])}" for z in cells), flush=True)


run("b5", 2018); run("dev", 2020); print(round(time.time() - t0), "s")
