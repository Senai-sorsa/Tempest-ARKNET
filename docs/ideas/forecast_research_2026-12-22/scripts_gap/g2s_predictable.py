"""A2: what is still predictable in the residual after the served net? Fit 2021, test 2022, ridge strength from month-block CV in 2021.
Targets: z = r / sd in every column. Feature sets:
  same   the net's own inputs again (30 PCs of the forecast column, 10 of mu, 5 of log sd, place polynomials, season, hour)
  nbr    same + (fc + mu) of the 4 nearest points minus own (10 PCs)
  lag    same + corrected older runs (24 h and 48 h older, same valid time) minus the corrected newest run (20 PCs each)
  own    only two numbers per column: the same column's 24 h and 48 h older difference, no other feature
  knn    k = 200 nearest neighbours in the 'same' space (leads 1, 5, 9)
(g2s: one lead at a time, streamed, so no memory lock; replaces g2_predictable.py, which never ran.)
Kill rule (before the run): a set counts as room only where the 2022 CRPS change has a 95 % interval below 0 and is <= -1 %."""
import os
import numpy as np
from gap import *


def rd(yr, L, what):
    """what 'core' -> r, mu, sd, fc at lead index L; 'c' -> corrected forecast fc + mu at L; 'st' -> places and times"""
    o = {}
    for m in range(1, 13):
        with np.load(f"{os.environ['FC']}/cube_{yr}{m:02d}.npz") as z:
            n = len(z["valid"]); f = lambda k: z[k].reshape(n, 10, 400, 176)[:, L].astype(np.float32)
            if what == "st": q = dict(valid=z["valid"].astype("datetime64[h]")); st = {k: z[k] for k in ("lat", "lon", "oro")}
            elif what == "c": q = dict(c=z["obs"].astype(np.float32) + f("err") + f("mu"))
            else: e = f("err"); mu = f("mu"); q = dict(r=e + mu, mu=mu, sd=f("sd"), fc=z["obs"].astype(np.float32) + e)
        for k, v in q.items(): o.setdefault(k, []).append(v)
    o = {k: np.concatenate(v) for k, v in o.items()}
    return {**o, **st} if what == "st" else o


A, B = rd(2021, 0, "st"), rd(2022, 0, "st"); lat, lon = A["lat"], A["lon"]
la, lo = np.radians(lat), np.radians(lon); xyz = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
near = np.argsort(-(xyz @ xyz.T), 1)[:, 1:5]
P = np.stack([xyz[:, 0], xyz[:, 1], xyz[:, 2], xyz[:, 2] ** 2, xyz[:, 0] * xyz[:, 1], xyz[:, 0] * xyz[:, 2], xyz[:, 1] * xyz[:, 2], A["oro"] / 1000], 1)
fl = lambda x: x.reshape(-1, x.shape[-1])


def geo(S):
    v = S["valid"]; d = (v - v.astype("datetime64[Y]").astype(v.dtype)).astype(float) / 24 / 365.25 * 2 * np.pi; h = v.astype("datetime64[h]").astype(int) % 24 / 24 * 2 * np.pi
    T = np.stack([np.cos(d), np.sin(d), np.cos(h), np.sin(h)], 1)
    X = np.concatenate([np.broadcast_to(P, (len(v), *P.shape)), np.broadcast_to(T[:, None], (len(v), len(P), 4)), T[:, None, :2] * P[None, :, 2:3]], -1)
    loc = np.stack([np.cos(h[:, None] + lo), np.sin(h[:, None] + lo)], -1)
    return fl(np.concatenate([X, loc, loc * np.cos(la)[None, :, None]], -1))


GA, GB = geo(A), geo(B); mon = np.repeat(A["valid"].astype("datetime64[M]").astype(int) % 12, 400) // 2
for L in (0, 2, 4, 6, 7, 9):
    a_, b_ = rd(2021, L, "core"), rd(2022, L, "core"); same = []
    for x, y, k in ((a_["fc"], b_["fc"], 30), (a_["mu"], b_["mu"], 10), (np.log(a_["sd"]), np.log(b_["sd"]), 5)):
        same.append(pc(fl(x), fl(y), k))
    X = {"same": [np.concatenate([GA] + [s[0] for s in same], 1), np.concatenate([GB] + [s[1] for s in same], 1)]}
    ca, cb = a_["fc"] + a_["mu"], b_["fc"] + b_["mu"]; a_["fc"] = b_["fc"] = a_["mu"] = b_["mu"] = None
    nb = pc(fl(ca[:, near].mean(2) - ca), fl(cb[:, near].mean(2) - cb), 10)
    X["nbr"] = [np.concatenate([p, q], 1) for p, q in zip(X["same"], nb)]
    if L <= 7:
        lag = [[(rd(y, L + j, "c")["c"] - c).astype(np.float16) for y, c in ((2021, ca), (2022, cb))] for j in (1, 2)]; lg = [pc(fl(p.astype(np.float32)), fl(q.astype(np.float32)), 20) for p, q in lag]
        X["lag"] = [np.concatenate([p, q, r], 1) for p, q, r in zip(X["same"], *lg)]
    shp = cb.shape; ca = cb = None; ra, rb, sa, sb = (fl(x) for x in (a_["r"], b_["r"], a_["sd"], b_["sd"]))
    ya, ok = np.clip(np.nan_to_num(ra / sa), -6, 6), None
    c0 = crps(rb, sb).reshape(shp); pred = {}
    m0 = ya.mean(0); k0 = ya.std(0)
    for n, (p, q) in X.items():
        m, s = p.mean(0), p.std(0) + 1e-6; p, q = (p - m) / s, (q - m) / s; best = None
        for a in (3e2, 3e3, 3e4, 3e5):
            cv = np.zeros_like(ya)
            for b in range(6):
                t = mon != b; cv[~t] = p[~t] @ ridge(p[t], ya[t] - ya[t].mean(0), a) + ya[t].mean(0)
            e = ((ya - cv) ** 2).mean(0)
            if best is None or e.mean() < best[0]: best = (e.mean(), a, e)
        pred[n] = (q @ ridge(p, ya - m0, best[1]) + m0, np.sqrt(best[2]), best[1])
        if n == "same" and L in (0, 4, 9):
            i = np.random.default_rng(0).permutation(len(p)); out = np.zeros((len(q), 176), np.float32); u, w = p[:, 19:].astype(np.float32), q[:, 19:].astype(np.float32)
            u, w = np.concatenate([u, p[:, :19] * .7], 1).astype(np.float32), np.concatenate([w, q[:, :19] * .7], 1).astype(np.float32)
            for j in range(0, len(w), 400):
                d = (u ** 2).sum(1) - 2 * w[j:j + 400] @ u.T; nn = np.argpartition(d, 200, 1)[:, :200]; out[j:j + 400] = ya[nn].mean(1)
            pred["knn"] = (out * .5 + .5 * m0, k0, 200)
    if L <= 7:
        da = [fl(q[0]) / sa for q in lag]; db = [fl(q[1]) / sb for q in lag]
        o = np.zeros_like(ya); k = np.zeros(176); w = np.zeros((176, 2))
        for c in range(176):
            G = np.nan_to_num(np.stack([da[0][:, c], da[1][:, c]], 1)); H = np.nan_to_num(np.stack([db[0][:, c], db[1][:, c]], 1))
            w[c] = ridge(G, ya[:, c], 3e2); o = o if len(o) == len(H) else np.zeros((len(H), 176), np.float32); o[:, c] = H @ w[c]; k[c] = np.sqrt(np.mean((ya[:, c] - G @ w[c]) ** 2))
        pred["own"] = (o, k, 0); print("own weights lead", L + 1, {c: np.round(w[j].mean(0), 3).tolist() for c, j in CO.items()})
    for n, (z, k, a) in pred.items():
        r1 = (rb - z * sb); c1 = crps(r1, sb * k).reshape(shp); r1 = r1.reshape(shp); r0 = rb.reshape(shp)
        print(f"day {L+1:2d} {n:5s} a={a:g} | " + " | ".join(f"{c} {g(boot(c1[..., j], c0[..., j]))} R2 {100*(1-np.nanmean(r1[..., j]**2)/np.nanmean(r0[..., j]**2)):+5.1f}" for c, j in CO.items()))
