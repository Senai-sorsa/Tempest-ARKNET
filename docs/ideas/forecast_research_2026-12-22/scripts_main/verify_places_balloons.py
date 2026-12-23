"""Tie between two places (verify_two_places.py, site lists of math_control_finance.md) with BALLOONS as truth at both places and the served balloon layers on.
Truth: 00/12 UTC balloons at the shared 400 places, launch within 1 h, |station - grid ground| <= 150 m, no held-out station (asserted). Difference of the 0-12 km mean of
u, v, T between the two places, over the heights both balloons have (at least 80 % of them). Exact Gaussian CRPS; layer sd from the served copula. Fits 2021, scored 2022.
Ties per lead group x distance: E = from ERA5 residuals 2021 (what we would serve) | O = from balloon residuals 2021 (report only) | same seed (1) | separate seeds (0).
RULE (before the run): confirmed with balloons when E beats BOTH seeds on days 7-10 at 0-600 km with the interval below 0 for at least 2 of u, v, T, by >= 3 % each.
Fewer than 300 pair-times in 2022 = weak evidence either way. Interval: whole valid times AND places resampled. s150 (lowest 150 m only) is left out."""
import os
import numpy as np
import fclib as F
from tempest.geo import global_store as gs
from tempest.ingest.igra_to_heights import load as igra

H = np.asarray(F.HEIGHTS, float); low = np.flatnonzero(H <= 12000); V = ("u", "v", "T"); MAXD = dict(u=40, v=40, T=20)
t = np.load("models/global/modeF_v2_full/tables.npz"); C = t["C"].astype(float); EDGE = [0, 300, 600, 1000]; gw = np.gradient(H)[low]
d = np.load(gs.HRES + "/points.npz")
with np.load(os.environ["FC"] + "/cube_202201.npz") as z:
    ST = d["igra"][z["point"]]
assert not set(d["held_igra"].tolist()) & set(ST.tolist())
GR = (range(3), range(3, 6), range(6, 10)); GN = ("d1-3", "d4-6", "d7-10")


def balloons(valid, oro):
    o = np.full((len(valid), 400, 132), np.nan, np.float32)
    for p, s in enumerate(ST):
        f = f"data/igra_heights/{s}.npz"
        if not os.path.exists(f): continue
        q = igra(f); tm = np.asarray(q["time"]).astype("datetime64[h]")
        if not len(tm): continue
        for i, w in enumerate(valid):
            dt = np.abs((tm - w).astype(int)); k = int(np.argmin(dt)); dz = float(q["elev"][k]) - float(oro[p])
            if dt[k] > 1 or not abs(dz) <= 150: continue
            for n, c in enumerate(V):
                x = np.asarray(q[c][k, :44], float); ok = np.isfinite(x)
                if ok.sum() < 5: continue
                y = np.interp(H - dz, H[ok], x[ok], left=np.nan, right=np.nan)
                y[[np.abs(H[ok] - h).min() > max(300, .1 * h) for h in H - dz]] = np.nan
                if dz > 0: y[H < dz + 10] = np.nan
                o[i, p, n * 44:n * 44 + 44] = y
    return o


D = {}
for y in (2021, 2022):
    c = F.load(y); ob = balloons(c["valid"].astype("datetime64[h]"), c["oro"]); era = c["obs"][..., :132]
    ob[np.abs(ob - era) > np.repeat([MAXD[k] for k in V], 44)] = np.nan
    lat, lon = np.radians(c["lat"]), np.radians(c["lon"]); x = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)
    g = 6371 * np.arccos(np.clip(x @ x.T, -1, 1)); m = c["err"][..., :132] + c["mu"][..., :132]; sd = c["sd"][..., :132]
    D[y] = m, sd, m + era[:, None] + t["rep_bias"][:132] - ob[:, None], np.sqrt(sd ** 2 + t["rep_sd"][:132] ** 2), np.isfinite(ob)
hasb = D[2021][4].any((0, 2)) | D[2022][4].any((0, 2)); I, J = np.triu_indices(400, 1); near = g[I, J] < 1000; I, J = I[near], J[near]
B = np.digitize(g[I, J], EDGE) - 1; bp = hasb[I] & hasb[J]
print("places with balloons", hasb.sum(), "| pairs per distance class", np.bincount(B[bp], minlength=3), "| class edges km", EDGE)


def layer(r, s, K, w):
    a = s * w; return (np.nan_to_num(r) * w).sum(-1), np.sqrt(np.einsum("...i,ij,...j->...", a, K, a))


def tie(a, b):
    ok = np.isfinite(a) & np.isfinite(b); a, b = a[ok], b[ok]; return (a * b).sum() / max(.5 * (a ** 2 + b ** 2).sum(), 1e-9)


def pairs(y, a, n):
    """rows: time, i, j, error i, error j, sd i, sd j, distance class"""
    _, _, rb, sw, ok = D[y]; j = n * 44 + low; K = C[a + 1][np.ix_(j, j)]; out = []
    for q in np.flatnonzero(bp):
        i1, i2 = I[q], J[q]; both = ok[:, i1][:, j] & ok[:, i2][:, j]; T = np.flatnonzero((both * gw).sum(1) >= .8 * gw.sum())
        if not len(T): continue
        w = both[T] * gw; w = w / w.sum(1, keepdims=True)
        for l in GR[a]:
            r1, r2, s1, s2 = (X[T, l, i][:, j] for X, i in ((rb, i1), (rb, i2), (sw, i1), (sw, i2)))
            f = np.isfinite(np.where(w > 0, r1 + r2, 0)).all(1) & np.isfinite(s1 + s2).all(1)
            if f.any():
                e1, a1 = layer(r1[f], s1[f], K, w[f]); e2, a2 = layer(r2[f], s2[f], K, w[f]); o = np.ones(f.sum())
                out.append(np.stack([T[f], o * i1, o * i2, e1, e2, a1, a2, o * B[q]], 1))
    return np.concatenate(out)


rng = np.random.default_rng(0)
for a, ls in enumerate(GR):
    for n, k in enumerate(V):
        j = n * 44 + low; K = C[a + 1][np.ix_(j, j)]; zz = []
        for l in ls:
            r = D[2021][0][:, l][..., j]; e, s = layer(r, D[2021][1][:, l][..., j], K, gw / gw.sum()); e[~np.isfinite(r).all(-1)] = np.nan; zz.append(e / s)
        zz = np.concatenate(zz); E = np.array([tie(zz[:, I[B == b]], zz[:, J[B == b]]) for b in range(3)])
        tb = lambda P: np.array([tie(P[P[:, 7] == b, 3] / P[P[:, 7] == b, 5], P[P[:, 7] == b, 4] / P[P[:, 7] == b, 6]) for b in range(3)])
        P = pairs(2022, a, n); O = tb(pairs(2021, a, n)); print(f"{GN[a]} {k} tie by distance: ERA5 2021 {E.round(2)} balloons 2021 {O.round(2)} balloons 2022 {tb(P).round(2)}")
        for tx, w in (("0-300", P[:, 7] == 0), ("300-600", P[:, 7] == 1), ("0-600", P[:, 7] < 2), ("600-1000", P[:, 7] == 2)):
            q = P[w]; nt = len(np.unique(q[:, :3], axis=0)) if len(q) else 0
            if nt < 30:
                print(f"    {tx:9s} pair-times {nt}: too few"); continue
            cl = q[:, 7].astype(int); s1, s2 = q[:, 5], q[:, 6]
            cr = {nm: F.crps(q[:, 4] - q[:, 3], np.sqrt(np.maximum(s1 ** 2 + s2 ** 2 - 2 * h * s1 * s2, 1e-8))) for nm, h in (("E", E[cl]), ("O", O[cl]), ("same", .9999), ("sep", 0.))}
            ti, i1, i2 = (q[:, c].astype(int) for c in range(3)); nv = len(D[2022][0])
            WT, WP = rng.multinomial(nv, np.full(nv, 1 / nv), 400), rng.multinomial(400, np.full(400, 1 / 400), 400); wt = (WT[:, ti] * WP[:, i1] * WP[:, i2]).astype(float)
            f = lambda x, y_: "{:+.1f} [{:+.1f},{:+.1f}]".format(100 * cr[x].sum() / cr[y_].sum() - 100, *(100 * np.nanquantile((wt @ cr[x]) / (wt @ cr[y_]), [.025, .975]) - 100))
            print(f"    {tx:9s} pair-times {nt:4d} | E v same {f('E', 'same')} | E v separate {f('E', 'sep')} | O v E {f('O', 'E')}", flush=True)
