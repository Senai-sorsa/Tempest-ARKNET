"""Items 1 and 5 on b5 (2019-21) only; nothing fitted on or read from later years. Templates and lapse tables always leave the
scored year out ('year'), or the scored year and station ('year+station'). Prints only."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd
import earthgram_global as EG, rebuild_exp as RE, v3_simschaake as SS, v3_lapse_map as LM
KIT = SS.KIT; H = EG.heights()
c = pd.read_csv(f"{KIT}/b5_cases.csv"); assert c.year.max() <= 2021
st, yr, lat = c.station.to_numpy(), c.year.to_numpy(), c.lat.to_numpy()
L = lambda f: (lambda z: {v: z[v].astype(np.float32) for v in "uvT"})(np.load(f"{KIT}/{f}.npz"))
y, x = L("b5_truth"), L("b5_lr4nf4k_msw3a")
trop = np.abs(lat) < 23.5; band = {"tropics": trop, "mid": ~trop & (np.abs(lat) < 55), "polar": np.abs(lat) >= 55}
rng = np.random.default_rng(3)


def rep(n, a, b, s=slice(None)):
    a, b = a[s], b[s]; q = EG.boot(a - b, st[s], np.random.default_rng(3)); m = np.nanmean(b)
    print(f"  {n:46s} " + "{:+.2%} [{:+.2%}, {:+.2%}]".format(*(z / m for z in q)), flush=True)


print("== item 1: b5 spread/error (sqrt((M+1)/M) x rms member sd / rmse of the member mean; bias removed per station x half-year in the 2nd)")
for nm, s in band.items():
    print(nm, "cases", s.sum(), "stations", len(np.unique(st[s])))
    for h in (10, 100, 200, 500, 1000, 1500, 3000, 10000, 13000, 14500, 17500, 18000):
        l = int(np.argmin(abs(H - h))); row = []
        for v in "Tuv":
            e, t = x[v][s][..., l], y[v][s][:, l]; ok = np.isfinite(t) & np.isfinite(e).all(1); e, t, ss = e[ok], t[ok], st[s][ok]
            d = e.mean(1) - t; sp = np.sqrt(101 / 100 * e.var(1, ddof=1).mean()); g = pd.Series(d).groupby(ss)
            stn = [np.sqrt(1.01 * e[ss == q].var(1, ddof=1).mean()) / np.sqrt((d[ss == q] ** 2).mean()) for q in np.unique(ss) if (ss == q).sum() >= 10]
            row.append(f"{v} {sp / np.sqrt((d ** 2).mean()):.2f} (sd {sp:.2f}, bias {d.mean():+.2f}, per-stn {np.min(stn):.2f}-{np.max(stn):.2f})")
        print(f"  {H[l]:6.0f} m  " + " | ".join(row))

print("== item 5: lapse map")
k = LM.classes(c); i10, i200 = int(np.flatnonzero(H == 10)[0]), int(np.flatnonzero(H == 200)[0])
T0 = x["T"].astype(float); dm, dy = T0[..., i200] - T0[..., i10], y["T"][:, i200] - y["T"][:, i10]
one, two = np.full_like(T0, np.nan), np.full_like(T0, np.nan)
for a in np.unique(yr):
    q, b = yr == a, yr != a
    one[q] = LM.apply(T0[q], H, k[q], LM.fit(dm[b], dy[b], k[b]), 0.7, split=0.5)
    for s in np.unique(st[q]):
        r, b2 = q & (st == s), b & (st != s); two[r] = LM.apply(T0[r], H, k[r], LM.fit(dm[b2], dy[b2], k[b2]), 0.7, split=0.5)
dt = lambda T: EG.crps((T[..., i200] - T[..., i10])[..., None], dy[:, None])[:, 0]
base = dt(T0); rep("dT 10-200 m CRPS, year out", dt(one), base); rep("dT 10-200 m CRPS, year+station out", dt(two), base)
ll = np.flatnonzero(H < 1000)
for a in ll:
    f = lambda T: np.nanmean(((T[..., a] - T[..., a + 1]) / (H[a + 1] - H[a]) > 0.0105)[..., ] if T.ndim == 3 else ((T[:, a] - T[:, a + 1]) / (H[a + 1] - H[a]) > 0.0105)[np.isfinite(T[:, a] - T[:, a + 1])])
    print(f"  steeper than 10.5 K/km {H[a]:.0f}-{H[a + 1]:.0f} m: before {f(T0):.3f} after {f(one):.3f} sonde {f(y['T']):.3f}")

print("== item 5: SimSchaake, 10-18 km u/v")
fill = {v: SS.fill_h(y[v].astype(float), H) for v in "uvT"}
ok = np.all([np.isfinite(fill[v]).all(1) for v in "uvT"], 0)
fz = L("b5_gxs_lr4nf4k_s100"); mb = np.concatenate([np.nanmean(fz[v], 1) for v in "uvT"], 1); del fz
mq = np.concatenate([np.nanmean(q, 1) for q in (x["u"], x["v"], one)], 1)
lev = np.flatnonzero(H >= 10000); an = int(np.flatnonzero(H == 9500)[0])


def joint(xi, ti):
    """one template per member for u and v: greedy nearest pairs of anchor (u, v), each standardised"""
    from scipy.optimize import linear_sum_assignment
    A = np.stack([(xi[v][:, an] - xi[v][:, an].mean()) / xi[v][:, an].std() for v in "uv"], 1)
    B = np.stack([(ti[v][:, an] - ti[v][:, an].mean()) / ti[v][:, an].std() for v in "uv"], 1)
    r, q = linear_sum_assignment(((A[:, None] - B[None]) ** 2).sum(-1)); out = {}   # member r takes template q
    for v in "uv":
        rt = SS.ranks(ti[v][:, lev], 0); xs = np.sort(xi[v][:, lev], 0); o = xi[v].copy(); o[r[:, None], lev[None]] = np.take_along_axis(xs, rt[q], 0); out[v] = o
    return out


def run(mode):
    out = {v: x[v].astype(float).copy() for v in "uv"}; j = {v: x[v].astype(float).copy() for v in "uv"}; own, same = [], []
    for i in range(len(c)):
        bk = np.flatnonzero(ok & (yr != yr[i]) & ((st != st[i]) if mode == "station" else True))
        mu, sd = mb[bk].mean(0), mb[bk].std(0) + 1e-6
        nb = bk[SS.neighbours((mq[i:i + 1] - mu) / sd, (mb[bk] - mu) / sd, 100)[0]]; own.append((st[nb] == st[i]).mean())
        if not all(np.isfinite(out[v][i]).all() for v in "uv"): continue
        pr = {v: (lambda p: p)(np.argsort(np.argsort(x[v][i][:, an], kind="stable"), kind="stable")) for v in "uv"}
        tp = {v: np.argsort(fill[v][nb][:, an], kind="stable")[pr[v]] for v in "uv"}; same.append((tp["u"] == tp["v"]).mean())
        xi = {v: out[v][i].copy() for v in "uv"}; ti = {v: fill[v][nb] for v in "uv"}
        jj = joint(xi, ti)
        for v in "uv": out[v][i] = SS.shuffle(xi[v], ti[v], lev, an); j[v][i] = jj[v]
    print(f"  {mode}: own-station share {np.mean(own):.3f}; members with the same template for u and v {np.mean(same):.3f}", flush=True)
    return out, j


def energy(e):
    """energy score of the stacked (u, v) vector at 10-18 km, levels with truth, per case"""
    r = np.full(len(c), np.nan)
    for i in range(len(c)):
        g = lev[np.isfinite(y["u"][i, lev]) & np.isfinite(y["v"][i, lev])]
        if len(g) < 4 or not np.isfinite(e["u"][i][:, g]).all(): continue
        E = np.concatenate([e["u"][i][:, g], e["v"][i][:, g]], 1); t = np.r_[y["u"][i, g], y["v"][i, g]]
        G = (E ** 2).sum(1); D = np.sqrt(np.maximum(G[:, None] + G[None] - 2 * E @ E.T, 0)); M = len(E)
        r[i] = np.sqrt(((E - t) ** 2).sum(1)).mean() - D.sum() / (2 * M * (M - 1))
    return r


res = {m: run(m) for m in ("year", "station")}
b0 = {v: RE.vario(x[v], y[v]) for v in "uv"}; e0 = energy(x)
sh = [a for a in range(len(H) - 1) if H[a] >= 10000 and H[a + 1] <= 14000]
shear = lambda e, v: np.nanmean(EG.crps(np.stack([(e[v][..., a + 1] - e[v][..., a]) for a in sh], -1), np.stack([y[v][:, a + 1] - y[v][:, a] for a in sh], -1)), 1)
s0 = {v: shear(x, v) for v in "uv"}
for m in res:
    for t, e in zip(("separate (shipped)", "joint u,v"), res[m]):
        print(f" -- {m} out, {t}, vs no shuffle")
        for v in "uv": rep(f"vario {v}", RE.vario(e[v], y[v]), b0[v])
        for v in "uv": rep(f"shear CRPS 10-14 km {v}", shear(e, v), s0[v])
        rep("energy (u,v) 10-18 km", energy(e), e0)
    a, b = energy(res[m][1]), energy(res[m][0]); rep(f"{m}: joint vs separate, energy", a, b)
    for v in "uv": rep(f"{m}: joint vs separate, vario {v}", RE.vario(res[m][1][v], y[v]), RE.vario(res[m][0][v], y[v]))

print("== item 5: seed mixture, networks covered (member j uses network j % 4)")
net = np.arange(100) % 4
print("  shipped: from A", sorted(set(net[0::2])), "from B", sorted(set(net[1::2])))
ta = (np.arange(100) // 4) % 2 == 0; print("  block mix: from A", sorted(set(net[ta])), "from B", sorted(set(net[~ta])), "shares", ta.mean())
del x
A, B = L("b5_gxs_lr4nf4k_s100"), L("b5_gxs_lr4nf4k_s200")
C = lambda E, v: EG.crps(E, y[v])
for v in "uvT":
    a, b = A[v], B[v]; m1 = a.copy(); m1[:, 1::2] = b[:, 1::2]; m2 = np.where(ta[None, :, None], a, b)
    ca, c1, c2 = (np.nanmean(C(E, v), 1) for E in (a, m1, m2)); cb = np.nanmean(C(b, v), 1)
    rep(f"{v} shipped mix vs mean of both seeds", c1, (ca + cb) / 2); rep(f"{v} block mix vs mean of both seeds", c2, (ca + cb) / 2); rep(f"{v} block vs shipped mix", c2, c1)
