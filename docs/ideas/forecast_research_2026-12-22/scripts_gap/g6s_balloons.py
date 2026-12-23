"""B4 with balloon truth, one variable at a time (replaces g6_balloons.py, which never ran). Truth = balloons at the sample's places (00/12 UTC, launch within 1 h).
No held-out station (asserted). Heights: balloon above the station, moved to the grid ground by the elevation difference; launches with |dz| > 150 m are dropped.
Arms, all scored against balloons in 2022, all fitted without 2022 balloons except P (2021 balloons):
  N  served net without the balloon layer;  0  served = N + rep_bias, rep_sd;  G  0 + zone x height x lead shift from 2021 balloons;
  P  G + place offsets from 2021 balloons, shrunk by split-half covariance;
  E  0 + zone shift from 2021 ERA5 residuals (arm S of g7);  R  0 + rolling 180-day zone shift from ERA5 residuals (arm R of g7);
  D  0 + (rolling - 2021) ERA5 shift: only the drift since the balloon layer's year.
Kill rule (before the run): an arm is worth having in a cell at <= -1 % CRPS with a 95 % interval below 0. The tropical drift of 3.2 counts as a real fault only if R or D passes for tropical T at 1-5 or 5-12 km on days 4-10."""
from gapv import *
from tempest.geo import global_store as gs
from tempest.ingest.igra_to_heights import load as igra
t = np.load("models/global/modeF_v2_full/tables.npz"); H = np.asarray(HEIGHTS, float); MAXD = dict(u=40, v=40, T=20, RH=200)
def stations(pt):
    d = np.load(gs.HRES + "/points.npz"); st = d["igra"][pt]; assert not set(d["held_igra"].tolist()) & set(st.tolist()); return st
def obs(S, yr, c, st):
    o = np.full((len(S["valid"]), 400, 44), np.nan, np.float32)
    for p, s in enumerate(st):
        f = f"data/igra_heights/{s}.npz"
        if not os.path.exists(f): continue
        q = igra(f); tm = np.asarray(q["time"]).astype("datetime64[h]"); y = np.flatnonzero(tm.astype("datetime64[Y]").astype(int) + 1970 == yr)
        if not len(y): continue
        for i, w in enumerate(S["valid"]):
            dt = np.abs((tm[y] - w).astype(int)); k = y[np.argmin(dt)]
            if dt.min() > 1: continue
            dz = float(q["elev"][k]) - float(S["oro"][p])
            if not abs(dz) <= 150: continue
            x = np.asarray(q[c][k, :44], float); ok = np.isfinite(x)
            if ok.sum() < 5: continue
            z = np.interp(H - dz, H[ok], x[ok], left=np.nan, right=np.nan)
            z[[np.abs(H[ok] - h).min() > max(300, .1 * h) for h in H - dz]] = np.nan
            if dz > 0: z[H < dz + 10] = np.nan
            o[i, p] = z
    o[np.abs(o - S["obs"]) > MAXD[c]] = np.nan
    return o
for var in VAR:
    A, B = loadv(2021, var), loadv(2022, var); st = stations(A["point"]); la = np.abs(A["lat"]); n = len(A["valid"])
    Z = {"trop": la < 23.5, "mid": (la >= 23.5) & (la <= 60), "polar": la > 60}
    oa, ob = obs(A, 2021, var, st), obs(B, 2022, var, st); bi, rs = t["rep_bias"][VAR[var]].astype(np.float32), t["rep_sd"][VAR[var]].astype(np.float32)
    print(f"== {var} soundings 2021 {np.isfinite(oa).any(-1).sum()} 2022 {np.isfinite(ob).any(-1).sum()} stations {np.isfinite(ob).any((0, 2)).sum()}"); tt = np.concatenate([A["valid"], B["valid"]])
    acc = {}
    for ln, ls in {"d1": [0], "d2-3": [1, 2], "d4-6": [3, 4, 5], "d7-10": [6, 7, 8, 9]}.items():
        cr = {k: [] for k in "N0GPERD"}; zz = []; res = []; W = np.sqrt(A["sd"][:, ls] ** 2 + rs ** 2)
        ba = A["r"][:, ls] + A["obs"][:, None] + bi - oa[:, None]; Gs = np.zeros((len(ls), 400, 44), np.float32)
        for m in Z.values(): Gs[:, m] = np.nanmean(ba[:, :, m], (0, 2))[:, None]
        za = np.nanmean((ba - Gs) / W, 1); cnt = np.isfinite(za).sum(0); off = np.zeros((400, 44))
        h = [np.nanmean(za[np.arange(n) // 2 % 2 == s], 0) for s in (0, 1)]; txt = {}
        for c, j in CV[var].items():
            tau = max(np.nanmean((h[0] * h[1])[:, j]), 0); vn = np.nanmean(np.nanvar(za[:, :, j], 0)); off[:, j] = np.nan_to_num(np.nanmean(za[:, :, j], 0)) * tau / (tau + vn / np.maximum(cnt[:, j], 1)); txt[c] = np.sqrt(tau)
        for a, l in enumerate(ls):
            sd = B["sd"][:, l]; sw = np.sqrt(sd ** 2 + rs ** 2); d = B["r"][:, l] + B["obs"] - ob; r = d + bi; S = np.zeros((400, 44), np.float32); R = np.zeros((len(d), 400, 44), np.float32)
            for m in Z.values():
                S[m] = np.nanmean(A["r"][:, l][:, m], (0, 1)); zm = np.nanmean(np.concatenate([A["r"][:, l][:, m], B["r"][:, l][:, m]]), 1)
                for i in range(len(d)):
                    w = (tt[n + i] - tt) / np.timedelta64(1, "D"); w = (w >= 11) & (w <= 191); R[i, m] = np.nanmean(zm[w], 0) if w.sum() >= 15 else S[m]
            for k, x, s in (("N", d, sd), ("0", r, sw), ("G", r - Gs[a], sw), ("P", r - Gs[a] - off * sw, sw), ("E", r - S, sw), ("R", r - R, sw), ("D", r - (R - S), sw)): cr[k].append(crps(x, s).astype(np.float32))
            res.append(r); zz.append((r / sw).astype(np.float32))
        cr = {k: np.stack(v, 1) for k, v in cr.items()}; res, zz = np.stack(res, 1), np.stack(zz, 1)
        for zn, m in {"all": la < 91, **Z}.items():
            for c, j in CV[var].items():
                q = lambda k: cr[k][:, :, m][..., j]
                print(f"{ln:5s} {zn:5s} {c:8s} CRPS {np.nanmean(q('0')):6.3f} mean res 21 {np.nanmean(ba[:, :, m][..., j]):+.2f} 22 {np.nanmean(res[:, :, m][..., j]):+.2f} rms z {np.sqrt(np.nanmean(zz[:, :, m][..., j]**2)):.2f} place sd {txt[c]:.2f} | " + " ".join(f"{k} {g(boot(q(k), q('0')))}" for k in "NGPERD"))
