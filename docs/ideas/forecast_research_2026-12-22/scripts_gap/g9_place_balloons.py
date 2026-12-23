"""B4b: do place offsets learned from ERA5 (g3, idea B) help against balloons? Derived from g6s_balloons.py; written after seeing g6s for u, v, T.
Arms against 2022 balloons: E = served + 2021 ERA5 zone shift; Q = E + 2021 ERA5 place offsets (z units, shrunk by split halves of the valid times).
H = Q with half of the offset. Only the lowest km is judged.
Kill rule (before the run): idea B holds for balloons if Q or H is <= -1 % at 0-1 km on day 1 or days 2-3 with a 95 % interval below 0, all zones together."""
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
        cr = {k: [] for k in "0EQH"}; zz = []; res = []; W = np.sqrt(A["sd"][:, ls] ** 2 + rs ** 2)
        ba = A["r"][:, ls] + A["obs"][:, None] + bi - oa[:, None]; Gs = np.zeros((len(ls), 400, 44), np.float32)
        for m in Z.values(): Gs[:, m] = np.nanmean(ba[:, :, m], (0, 2))[:, None]
        ea = A["r"][:, ls].copy(); 
        for m in Z.values(): ea[:, :, m] -= np.nanmean(ea[:, :, m], (0, 2))[None, :, None]
        za = np.nanmean(ea / A["sd"][:, ls], 1); off = np.zeros((400, 44)); h = [np.nanmean(za[np.arange(n) // 2 % 2 == s], 0) for s in (0, 1)]; txt = {}
        mz = np.nanmean(za, 0)
        for k in range(44):
            tau = max(np.nanmean(h[0][:, k] * h[1][:, k]), 0); off[:, k] = np.nan_to_num(mz[:, k] * tau / max(np.nanmean(mz[:, k] ** 2), 1e-9)) 
        for c, j in CV[var].items(): txt[c] = off[:, j].std()
        for a, l in enumerate(ls):
            sd = B["sd"][:, l]; sw = np.sqrt(sd ** 2 + rs ** 2); d = B["r"][:, l] + B["obs"] - ob; r = d + bi; S = np.zeros((400, 44), np.float32); R = np.zeros((len(d), 400, 44), np.float32)
            for m in Z.values():
                S[m] = np.nanmean(A["r"][:, l][:, m], (0, 1)); zm = np.nanmean(np.concatenate([A["r"][:, l][:, m], B["r"][:, l][:, m]]), 1)
                for i in range(len(d)):
                    w = (tt[n + i] - tt) / np.timedelta64(1, "D"); w = (w >= 11) & (w <= 191); R[i, m] = np.nanmean(zm[w], 0) if w.sum() >= 15 else S[m]
            for k, x, s in (("0", r, sw), ("E", r - S, sw), ("Q", r - S - off * sd, sw), ("H", r - S - .5 * off * sd, sw)): cr[k].append(crps(x, s).astype(np.float32))
            res.append(r); zz.append((r / sw).astype(np.float32))
        cr = {k: np.stack(v, 1) for k, v in cr.items()}; res, zz = np.stack(res, 1), np.stack(zz, 1)
        for zn, m in {"all": la < 91, **Z}.items():
            for c, j in list(CV[var].items())[:1]:
                q = lambda k: cr[k][:, :, m][..., j]
                print(f"{ln:5s} {zn:5s} {c:8s} CRPS {np.nanmean(q('0')):6.3f} mean res 21 {np.nanmean(ba[:, :, m][..., j]):+.2f} 22 {np.nanmean(res[:, :, m][..., j]):+.2f} rms z {np.sqrt(np.nanmean(zz[:, :, m][..., j]**2)):.2f} place sd {txt[c]:.2f} | " + " ".join(f"{k} {g(boot(q(k), q('0')))}" for k in "EQH"))
