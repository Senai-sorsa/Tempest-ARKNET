"""Score of g1: surface pressure, pressure at 5, 10, 16, 18 km, density at 0.5, 2, 5, 10, 16 km, air mass passed 0-16 km. DEV 2022-23, look only.
Real surface pressure = balloon ln p at 16 km + hydrostatic sum of the balloon's own virtual T (RH from the bench truth, 0 above where missing).
Gravity: 9.80665 on the sphere everywhere, the convention the stored heights were made with. The first run (g2_pressure_score_latgravity.log) used gravity by latitude in the truth only through these heights: false pressure bias of +-.26 % (cos 2 lat); its pressure numbers are void.
Arms: served members; fixedps = each case's members all given the members' mean sp; swap = sp dealt to other members (breaks the T-pressure link)."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd
import rebuild_bench as RB, earthgram_global as EG
g = np.load(sys.argv[1]); x = g["x"].astype(float); lp = g["lp"] / 2000.; c, y, m, cl = RB.load(); yr = c.year.to_numpy(); dev = (yr == 2022) | (yr == 2023); d = c[dev].reset_index(drop=True); assert list(g["case"]) == d.case.astype(str).tolist() and d.year.max() == 2023
H = np.asarray(EG.heights(), float); G, R = 9.80665, 287.05; nh = 44; lat = np.radians(d.lat.to_numpy()); el = d.elev.to_numpy()
grav = np.full(len(lat), G)
rh = np.load("data/kit/rebuild/dev_truth_rh.npz"); RHt = np.nan_to_num(rh["RH"][dev]); Tt = y["T"][dev]
def es(T): return 611.2 * np.exp(17.67 * (T - 273.15) / (T - 29.65))
def col(T, RH, lnps=None, lnp16=None):
    g0 = grav.reshape(-1, *[1] * (T.ndim - 1)) * (1 - 2 * (H + el.reshape(-1, *[1] * (T.ndim - 1))) / 6.371e6)
    p = 1e5 * np.exp(-H / 7600.) * np.ones_like(T)
    for _ in range(3):
        q = .622 * np.clip(RH, 0, 100) / 100 * es(T) / p; q = np.where(T > 200, np.minimum(q, .05), 0); Tv = T * (1 + .608 * q)
        s = np.concatenate([np.zeros(T.shape[:-1] + (1,)), np.cumsum(-.5 * (g0[..., 1:] / Tv[..., 1:] + g0[..., :-1] / Tv[..., :-1]) * np.diff(H) / R, -1)], -1)   # ln p relative to 10 m
        base = (lnp16 - s[..., k16]) if lnps is None else lnps - G * H[0] / (R * Tv[..., 0]); p = np.exp(base[..., None] + s)
    return p, p / (R * Tv), np.exp(base + G * H[0] / (R * Tv[..., 0]))
k16 = int(np.argmin(abs(H - 16000))); ok = np.isfinite(lp[:, 0]) & np.isfinite(Tt).all(1)
print("cases", ok.sum(), "stations", d.station[ok].nunique())
pt, rt, pst = col(Tt, RHt, lnp16=lp[:, 0]); T, RH, sp = x[..., 88:132], x[..., 132:176], x[..., 177]; print("sp median, members and balloons:", np.median(sp), np.nanmedian(pst[ok]))
f18 = np.isfinite(lp[:, 2]) & ok; print("check: ln p 18 km summed from 16 km against reported, %:", np.round(100 * np.percentile((np.log(pt[:, -1]) - lp[:, 2])[f18], [5, 50, 95]), 2))
rng = np.random.default_rng(0); perm = np.stack([rng.permutation(sp.shape[1]) for _ in range(len(sp))]); arms = {"served": sp, "fixedps": np.repeat(sp.mean(1, keepdims=True), sp.shape[1], 1), "swap": np.take_along_axis(sp, perm, 1)}
st = d.station.to_numpy()[ok]; us = np.unique(st); bt = rng.integers(0, len(us), (1000, len(us))); base = {}
dz = np.gradient(H); at = lambda a, z: a[..., int(np.argmin(abs(H - z)))]
for a, s in arms.items():
    p, r, ps = col(T, RH, lnps=np.log(s)); print(a)
    F = {"surface p": (s, pst)}; F.update({f"p {z // 1000} km": (at(p, z), at(pt, z)) for z in (5000, 10000, 16000, 18000)}); F.update({f"rho {z / 1000:g} km": (at(r, z), at(rt, z)) for z in (500, 2000, 5000, 10000, 16000)})
    for n, (e, t) in F.items():
        e, t = e[ok], t[ok]; M = e.shape[1]; e, t = 100 * e / t[:, None], np.full(len(t), 100.); v = EG.crps(e[..., None], t[:, None])[:, 0]; err = e.mean(1) - t; sd = np.sqrt((e.var(1, ddof=1) * (1 + 1 / M)).mean())
        rk = ((e < t[:, None]).mean(1) + (e <= t[:, None]).mean(1)) / 2; b0 = np.array([err[st == q].mean() for q in us]); line = f"  {n:10s} bias {err.mean():+.2f} rmse {err.std():.2f} spread {sd:.2f} err/spread {np.sqrt((err ** 2).mean()) / sd:.2f} below5 {np.mean(rk < .05):.3f} above95 {np.mean(rk > .95):.3f} station bias sd {b0.std():.2f} CRPS {v.mean():.3f} %"
        if a == "served": base[n] = v
        else:
            A = np.array([v[st == q].sum() for q in us]); B = np.array([base[n][st == q].sum() for q in us]); h = 100 * (A[bt].sum(1) / B[bt].sum(1) - 1); line += f" | vs served {100 * (A.sum() / B.sum() - 1):+.1f} [{np.quantile(h, .025):+.1f},{np.quantile(h, .975):+.1f}]"
        print(line)
e = (sp.mean(1) - pst)[ok] / 100; print("worst stations, surface p bias hPa (n, elev):", sorted([(round(float(e[st == q].mean()), 1), q, int((st == q).sum()), float(d.elev[d.station == q].iloc[0])) for q in us], key=lambda z: -abs(z[0]))[:10])
