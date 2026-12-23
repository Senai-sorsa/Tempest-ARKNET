"""Q2: split of the recipe's T error at 5-12 km. All corrections are fitted on b5 (2019-21) and judged on DEV 2022-23, or cross-fitted by station inside one set
(diagnostic of what is there at all). Tropopause part: calibration by height above the station's climatological tropopause (<= 2020 soundings)."""
from common import *
z = np.load(SC + "/st_T.npz"); X, TT, S, N = z["x"], pd.DatetimeIndex(z["t"]), z["s"], z["names"].tolist()
def lrt(T):
    """lapse-rate tropopause height (.., 44) -> m: first level >= 5 km whose lapse to the next level is <= 2 K/km and whose mean lapse to every level within 2 km above is <= 2 K/km"""
    out = np.full(T.shape[:-1], np.nan)
    for i in range(len(H) - 5, 16, -1):
        g = np.all([(T[..., i + k] - T[..., i]) / (H[i + k] - H[i]) >= -.002 for k in range(1, 5)], 0); out = np.where(g, H[i], out)
    return out
q = np.isfinite(X[:, 17:]).all(1) & (TT.year.to_numpy() <= 2020); zt = lrt(X[q].astype(float)); tab = pd.DataFrame(dict(s=S[q], m=TT.month.to_numpy()[q], z=zt)).dropna().groupby(["s", "m"]).z.agg(["median", "std", "size"])
print("climatological tropopause: found in", np.isfinite(zt).mean().round(3), "of soundings; within-month sd median", tab["std"].median().round(0), "m")
R = {}
for tag, bench, tr in (("b5", "b5_lr4nf4k_msw3a", "b5_truth"), ("dev", "lr4nf4k_msw3a_lqm70s50_sshigh_uv", "dev_truth")):
    c = frame(tag); x, y = load(tag, bench).astype(float), load(tag, tr).astype(float); m, s = x.mean(1), x.std(1, ddof=1)
    zc = np.array([tab["median"].get((N.index(a), b), np.nan) for a, b in zip(c.station, c.mon)])
    R[tag] = dict(c=c, x=x, y=y, m=m, s=s, st=c.station.to_numpy(), zn=zone(c.lat.to_numpy()), se=((c.mon % 12) // 3).to_numpy(), zc=zc, F=fair(x, y))
for tag, r in R.items():
    print(f"\n== {tag}: {len(r['y'])} cases"); e = r["y"] - r["m"]; F = r["F"]
    # static bias, noise-corrected: product of split halves of the errors per station x season
    key = pd.factorize(pd.Series(r["st"]) + r["se"].astype(str))[0]
    for i, n in enumerate(ZN + ["all"]):
        k = r["zn"] == i if i < 3 else np.ones(len(e), bool); num = den = 0.; ee = np.nan_to_num(e[k]); o = np.isfinite(e[k])
        for g in np.unique(key[k]):
            a = key[k] == g; nn = o[a].sum(0); s1, s2 = ee[a].sum(0), (ee[a] ** 2).sum(0); w = nn >= 2; num += np.where(w, (s1 ** 2 - s2) / np.maximum(nn - 1, 1), 0).sum(); den += s2[w].sum()
        zb = np.nansum(e[k], 0) / o.sum(0); v = np.nanmean(r["s"][k] ** 2); print(f"  {n:11s} crps {np.nanmean(F[k]):.3f} share {np.nansum(F[k]) / np.nansum(F):.2f} | rmse {np.sqrt(np.nanmean(e[k] ** 2)):.2f} spread {np.sqrt(v):.2f} ratio {np.sqrt(1.01 * v / np.nanmean(e[k] ** 2)):.3f} | zone-mean bias (member - truth) {-np.nanmean(e[k]):+.2f} | static station x season bias {100 * num / den:.1f} % of mse")
    # leave-one-out shrunk station x season bias
    ne = np.zeros_like(e)
    for g in np.unique(key):
        a = np.flatnonzero(key == g); o = np.isfinite(e[a]); t = np.nansum(e[a], 0) - np.nan_to_num(e[a]); n = o.sum(0) - o; ne[a] = t / (n + 10.)
    print("  own station x season bias removed (leave one case out, shrunk k=10):", ch(cm(fair(r["x"] + ne[:, None], r["y"])), cm(F), r["st"]))
    fl = np.sqrt(np.stack([np.nanmean(r["s"][r["zn"] == i] ** 2, 0) for i in range(3)])[r["zn"]]); print("  same spread for every case of a zone:", ch(cm(fair(r["m"][:, None] + (r["x"] - r["m"][:, None]) * (fl / r["s"])[:, None], r["y"])), cm(F), r["st"]))
Q = (np.arange(100) + .5) / 100
def corr(tr, te, gtr, gte, mode, lv=True):
    """group-wise correction of the standardised members (mean / mean+scale / all quantiles) fitted on tr, applied to te; smooth-shrunk by n/(n+100)."""
    zt = (tr["y"] - tr["m"]) / tr["s"]; es = (np.sort(te["x"], 1) - te["m"][:, None]) / te["s"][:, None]; et = (np.sort(tr["x"], 1) - tr["m"][:, None]) / tr["s"][:, None]; add = np.zeros_like(es)
    for g in np.unique(gte[gte >= 0]):
        a, b = gtr == g, gte == g; v = zt[a]; v = v[np.isfinite(v)]
        if len(v) < 50: continue
        qe = et.transpose(0, 2, 1)[a].mean(0); w = len(v) / (len(v) + 100.); dq = np.quantile(v, Q) - qe
        if mode == "mean": dq = np.full(100, v.mean())
        if mode == "scale": dq = v.mean() + (v.std() - 1) * qe
        at = add.transpose(0, 2, 1); at[b] += w * dq
    return te["m"][:, None] + te["s"][:, None] * (es + add)
L = len(J); lev = np.arange(L)[None]
def G(r, kind):
    zn = r["zn"][:, None]
    if kind == "zone": return np.broadcast_to(zn, (len(zn), L)).copy()
    if kind == "zone x level": return zn * L + lev
    t = np.digitize(H[J][None] - r["zc"][:, None], [-7000, -5000, -3500, -2500, -1500, -500, 500, 1500, 2500]); t = np.where(np.isfinite(r["zc"][:, None]), t, 0)
    return zn * 10 + t
b, d = R["b5"], R["dev"]; print("\n== corrections fitted on b5, judged on DEV (and cross-fitted by station inside DEV, a diagnostic only)")
fold = pd.factorize(d["st"])[0] % 5; HI = H[J] >= 8000; sub = lambda r, k: {n: (v[k] if n != "c" else v) for n, v in r.items()}
for kind in ("zone", "zone x level", "trop-relative"):
    gb, gd = G(b, kind), G(d, kind)
    for mode in ("mean", "scale", "quantile"):
        a = fair(corr(b, d, gb, gd, mode), d["y"]); xf = np.full_like(a, np.nan)
        for f in range(5): k = fold != f; h = ~k; xf[h] = fair(corr(sub(d, k), sub(d, h), gd[k], gd[h], mode), d["y"][h])
        print(f"  {kind:14s}{mode:9s} b5->DEV 5-12", ch(cm(a), cm(d["F"]), d["st"]), "8-12 km", ch(cm(a, HI), cm(d["F"], HI), d["st"]), "| in DEV", ch(cm(xf), cm(d["F"]), d["st"]))
print("\n== by height above the climatological tropopause: crps, spread/error, skewness of truth / member standardised residual, share of members and truth beyond 2 sd")
for tag, r in R.items():
    t = H[J][None] - r["zc"][:, None]; zz = (r["y"] - r["m"]) / r["s"]; zx = (r["x"] - r["m"][:, None]) / r["s"][:, None]
    for lo, hi in ((-12000, -7000), (-7000, -5000), (-5000, -3000), (-3000, -1500), (-1500, -500), (-500, 500), (500, 1500), (1500, 3000), (3000, 6000)):
        k = (t >= lo) & (t < hi) & np.isfinite(r["y"]); v = zz[k]; w = zx.transpose(0, 2, 1)[k]
        if k.sum() < 60: continue
        sk = lambda a: ((a - a.mean()) ** 3).mean() / a.std() ** 3
        print(f"  {tag:4s}{lo:7d}..{hi:6d} n {k.sum():5d} share of crps {r['F'][k].sum() / np.nansum(r['F']):.2f} crps {r['F'][k].mean():.2f} ratio {np.sqrt(1.01 * (r['s'][k] ** 2).mean() / ((r['y'] - r['m'])[k] ** 2).mean()):.2f} bias {-(r['y'] - r['m'])[k].mean():+.2f} skew {sk(v):+.2f}/{((w ** 3).mean()):+.2f} >2sd {(v > 2).mean():.3f}/{(w > 2).mean():.3f} <-2sd {(v < -2).mean():.3f}/{(w < -2).mean():.3f}")
