"""Idea 4b and the fade. Usage: l8_wind_and_fade.py <cache dir>
Input fix of l6 (last week's ERA5 state corrects the chain's T, u, v at 20-34 km, then F1a runs) for ages 5, 10, 20, 40 days; F1a's T, u AND v kept.
Part A, wind truth = balance wind made from MLS temperature and height (no ERA5 in it; zonal mean + waves 1-2 only, no tides, no |lat| < 15): fit rows 2004-14, judge 2015-21, days with a wind map.
 Arms for u and v: chain = bias, tide, season, spread; own = + the chain's own anomaly + same-day 16-18 km; out{L} = own + ERA5 wind anomaly and chain wind error L days old (level capped at 50 km);
 in{L} = F1a on corrected inputs; both{L}.
 RULE (before the run): PASS for wind if both5 is at least 5 % below own at 34-50 km for u AND v, 95 % range below 0, and the 40-day control is under 2 %. KILL under 2 %. 50-65 and 65-76 km reported.
Part B, T on MLS and SABER for in/both at 20 and 40 days (control; expect 0)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); s_ = open(HERE + "/l6_f1a_input.py", encoding="utf8").read().split("X0 = z[")[0]
for a_, b_ in (("LS = (5, 10)", "LS = (5, 10, 20, 40)"), ('np.zeros((n, 6, 3, 9), "f4")', 'np.zeros((n, 6, 3, 9), "f2")'), ('out = np.zeros((n, 21), "f4")', 'out = np.zeros((n, 3, 21), "f4")'), ("})[1][:, 0]", "})[1]")): assert s_.count(a_) == 1, a_; s_ = s_.replace(a_, b_)
exec(compile(s_, HERE + "/l6_f1a_input.py", "exec"))
X0 = z["mB"][:, :, :9].astype("f4"); FX = {}
for L in LS:
    Xc = X0.copy()
    for v in range(3):
        for k in range(1, 9):
            y = now[:, 1, v, k]; ok = np.isfinite(old[L][:, 0, v, k]); x = np.c_[np.ones((n, 1)), cs, sn, sea(np.nan_to_num(old[L][:, :, v, k].astype("f4"))), sea(top)].astype("f8"); add = np.zeros(n)
            for b in np.unique(band):
                g = np.flatnonzero((band == b) & ok); m = FIT[g]; fo = (yr[g] - 2004) // 3; xx = x[g]; mu, sc = xx[m].mean(0), xx[m].std(0) + 1e-6; mu[0], sc[0] = 0, 1; xx = (xx - mu) / sc
                S_ = lambda a: np.linalg.solve(xx[a].T @ xx[a] + .02 * a.sum() * np.eye(xx.shape[1]), xx[a].T @ y[g][a]); add[g] = xx @ S_(m)
                for f in range(4): h = m & (fo == f); add[g[h]] = xx[h] @ S_(m & (fo != f))
            Xc[:, v, k] += add
    FX[L] = np.concatenate([Xc, f1a(Xc)], 2).astype("f2"); print("age", L, "input fix done", flush=True)
np.savez(W + "/l8_fx.npz", **{str(L): FX[L] for L in LS}); old = now = X0 = None
print("PART B, T")
for L in (5, 10, 20, 40):
    bs = lambda k: (lambda f: {"own": own(k), "S": sea(f[:, [0, 1, 2, 3, 4, 5, 12]]), "D": sea(f[:, 6:12])})(np.asarray(F(L)[:, :, min(k, 16)], "f4"))
    R0, _ = run(bs, {"own": ["own"]}); R1, V1 = run(bs, {"in": ["own"], "both": ["own", "S", "D"]}, FX[L][:, 0].astype("f4"))
    for kd, kn in ((0, "MLS"), (1, "SABER")):
        for ln, ks in LAY.items(): m = JUD & (kind == kd); print(f"T {kn} {ln} age {L:2d}: in {ratio(R1['in'], R0['own'], m, ks)} | both {ratio(R1['both'], R0['own'], m, ks)} cov90 {cov(V1['both'], m, ks):.3f}", flush=True)
# ---- wind truth
BWs = [np.load(f"{ROOT}/data/kit/v3/d8/balance_wind_{k}_v2.npz") for k in ("fit", "dev")]; bl = BWs[0]["lat"]; bd = np.concatenate([b["day"] for b in BWs]); assert bd.max() < 2024000
bday = np.array([(np.datetime64(f"{a // 1000}-01-01") - np.datetime64("1970-01-01")).astype(int) + a % 1000 - 1 for a in bd]); uv = [np.concatenate([b[q] for b in BWs]) for q in ("uc", "vc")]; zk = np.concatenate([b["z_km"] for b in BWs])
jb = np.clip(np.searchsorted(bl, lat) - 1, 0, len(bl) - 2); wb = np.clip((lat - bl[jb]) / (bl[jb + 1] - bl[jb]), 0, 1); x = np.deg2rad(lon); B2 = np.stack([np.ones(n), np.cos(x), np.sin(x), np.cos(2 * x), np.sin(2 * x)], 1); zg = 6356.766 * Z / (6356.766 - Z)
W_ = np.full((n, 2, 30), np.nan, "f4"); at_ = dict(zip(bday, range(len(bday))))
for r in np.flatnonzero((kind == 0) & np.isin(day, bday) & (abs(lat) >= 15)):
    t = at_[day[r]]; zz = zk[t, :, jb[r] + int(wb[r] > .5)]
    for c in (0, 1):
        f = uv[c][t]; f = (1 - wb[r]) * f[:, jb[r]] @ B2[r] + wb[r] * f[:, jb[r] + 1] @ B2[r]; o = np.isfinite(f) & np.isfinite(zz)
        if o.sum() > 5: W_[r, c] = np.interp(zg, zz[o], f[o], left=np.nan, right=np.nan)
rr = np.flatnonzero(np.isfinite(W_[:, 0, 12])); print("PART A wind rows", len(rr), "fit", FIT[rr].sum(), "judge", JUD[rr].sum(), "days", len(np.unique(day[rr])), flush=True)
cUV = cl["C"][..., 1:3, :]; cAn = np.zeros((n, 2, 30), "f4"); hd = SH(day).astype("f4")
for q in range(5): cAn[rr] += hd[rr, q][:, None, None] * at(cUV[q][:, :, None], rr)[:, 0]
OW = {L: np.full((len(rr), 12, 2, 17), np.nan, "f2") for L in LS}; ch = {}
def yr2(y):
    if y not in ch:
        for k in [k for k in ch if k < y - 1]: ch.pop(k)
        g = np.load(f"{W}/g_{y}.npz"); h = SH(A0(g["date"])).astype("f4"); E = g["E"][..., 1:3, :17].astype("f4") - np.tensordot(h, cl["E"][..., 1:3, :17], (1, 0)); C = g["C"][..., 1:3, :17].astype("f4") - np.tensordot(h, cl["C"][..., 1:3, :17], (1, 0)); ch[y] = (E, E - C)
    return ch[y]
for d in np.unique(day[rr]):
    p = np.flatnonzero(day[rr] == d); r = rr[p]
    for L in LS:
        c = np.flatnonzero((d - dates >= L - 1) & (d - dates <= L + 3))
        if len(c): q = c[abs(d - dates[c] - L).argmin()]; E, D = yr2(yd[q]); m = q - fst[yd[q]]; OW[L][p] = at(np.concatenate([split(E[m]), split(D[m])], 2), r)
def full(a): o = np.full((n, a.shape[1]), np.nan, "f4"); o[rr] = a; return o
RW, HW = {}, {}
for v in (0, 1):
    mb = z["mB"][:, 1 + v].astype("f4")
    for k in range(30):
        o_ = sea(np.c_[mb[:, k] - cAn[:, v, k], top]); ow = np.arange(10, 10 + o_.shape[1]); t = W_[:, v, k]
        def put(P, b):
            for a, (p, s) in P.items(): e = t - b - p; RW.setdefault((v, a), np.full((n, 30), np.nan, "f2"))[:, k] = crps(e, s); HW.setdefault((v, a), np.full((n, 30), -1, "i1"))[:, k] = np.where(np.isfinite(e), abs(e) < 1.645 * s, -1)
        for L in LS:                                                    # one age at a time: small memory
            f = full(OW[L][:, :, v, min(k, 16)].astype("f4")); X = np.concatenate([C0, o_, f, f * cs, f * sn], 1).astype("f4"); al = np.arange(10, X.shape[1]); b = FX[L][:, 1 + v, k].astype("f4")
            put(fit_many(X, t - mb[:, k], {f"out{L}": al, **({"chain": [], "own": ow} if L == 5 else {})}), mb[:, k]); put(fit_many(X, t - b, {f"in{L}": ow, f"both{L}": al}), b)
for nm, per in (("2015-21", JUD), ("2022-23 look", DEV)):
    for v in (0, 1):
        for ln, ks in LAY.items():
            print(f"== {nm} {'uv'[v]} {ln} km CRPS chain {np.nanmean(RW[v,'chain'][per][:, ks].astype('f4')):.2f} own {np.nanmean(RW[v,'own'][per][:, ks].astype('f4')):.2f} m/s, own vs chain {ratio(RW[v,'own'], RW[v,'chain'], per, ks)} cov90 own {cov(HW[v,'own'], per, ks):.3f}")
            for L in LS: print(f"   age {L:2d} vs own: " + " | ".join(f"{a} {ratio(RW[v, a+str(L)], RW[v,'own'], per, ks)}" for a in ("out", "in", "both")), f"| cov90 both {cov(HW[v, f'both{L}'], per, ks):.3f}", flush=True)
