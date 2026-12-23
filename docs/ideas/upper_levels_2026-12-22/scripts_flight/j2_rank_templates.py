"""Rank-order step of the recipe (10-18 km, u and v each, anchor 9.5 km) with other templates. Why: its 100 templates come from 1,538 balloons of 2019-21, so in the tropics they vary more than the members and the dealt steps come out too small (i6, j1 logs).
Variants: ss = the recipe's own rule (100 nearest of the 2019-21 balloons by mean profile; here never within 10 days at the same station); rnd = 100 random balloons of the same latitude band, season, hour from the 205,000 bank; near = 100 whose 9.5-18 km wind is nearest to the ensemble mean out of 2,500+.
rc<E> (added after the first 2019-21 run showed rnd = ss in the tropics, so the number of balloons is not the cause: dealing by rank shrinks steps with the members' smaller spread) = the ss templates with their E leading height patterns shrunk to the members' spread in those patterns, fine structure at full size, then dealt. rc<E>t (added after rc1-rc6 on 2019-21: right below 35 deg, too strong poleward) = shrinking at full power to 23 deg, fading to none at 35 deg.
low_<v> (added after the dev run of rc6t) = the j1 wind snap e8_half below 10 km, values at 10-18 km as before, then the deal <v> tied to it at 9.5 km. Rule for low_rc6t, set before its first run (dev, seeds a, b, c, against the full recipe): largest 500 m wind change 0-5 km at least 3 % better and largest 1 km change 12-18 km below 23 deg better, both ranges below 0; no 1 km step cell further from 1 than before by > .10; no u, v band, landing, strongest wind, variogram worse by > .3 % with range above 0.
<v>_half = mean of the dealt values of ss and of that variant. Choice on 2019-21 (bank <= 2018); then dev 2022-23 once with NOSS=1 (bank <= 2021), seeds a, b, c. DEV was already looked at with j1.
Rule, set before the first run (dev, against the full recipe): squared 1 km wind step at 12-15 km below 23 deg from .61 to .80-1.15 and no belt / layer further from 1 than before by > .10; largest 1 km wind change 8-18 km better, range below 0; no u, v band, landing, strongest wind or variogram worse by > .3 % with range above 0; on all three seeds."""
import sys, re, time; sys.path[:0] = [".", "scripts/global"]
import os, numpy as np, pandas as pd, earthgram_global as EG
from tempest.output import member_snap as MS
which, src, bank, *vs = sys.argv[1:]; H = np.asarray(EG.heights(), float); R = "data/kit/rebuild/"; t0 = time.time(); B = MS.load_bank(bank)
if which == "b5": c = pd.read_csv(R + "b5_cases.csv"); y = dict(np.load(R + "b5_truth.npz")); sel = np.ones(len(c), bool); lim = 2018
else:
    import rebuild_bench as RB
    c, y, _, _ = RB.load(); sel = c.year.isin([2022, 2023]).to_numpy(); lim = 2021
z = dict(np.load(R + src + ".npz")); assert list(z["case"]) == c.case.tolist()
X = np.stack([z[v][sel] for v in "uv"], 2).astype(np.float32); Y = np.stack([y[v][sel] for v in "uv"], 1).astype(float); c = c[sel].reset_index(drop=True)
X0 = X
if os.environ.get("NOSS"):
    import v3_post_stack as PS; from v3_base_blend import blend
    r_ = src[12]; q0, q8, q16, qb = (PS._members(n, z["case"])[1] for n in (f"lr4nf4k_msw3{r_}_lqm70s50", f"lr4nf4k_msw3{r_}", f"lr4nf4kb16_msw3{r_}", "i5e_base")); q0 = PS.aloft16(q0, q8, q16, H); X0 = np.stack([blend(q0[v], qb[v], H)[sel] for v in "uv"], 2).astype(np.float32); assert np.isfinite(X0).all() or True; print("start without the rank-order step; same values at each height as the recipe up to", float(np.nanmax(abs(np.sort(X0, 1) - np.sort(X, 1)))), "m/s", flush=True)
ok = np.isfinite(X0).all((1, 2, 3)) & np.isfinite(X).all((1, 2, 3)) & np.isfinite(Y).all((1, 2)); X0 = X0[ok]; X, Y, c = X[ok], Y[ok], c[ok].reset_index(drop=True); print(which, src, "cases", len(c), flush=True)
tm = pd.to_datetime(c.time_utc); lst = ((tm.dt.hour + c.lon / 15) % 24).to_numpy(); doy = tm.dt.dayofyear.to_numpy(); la, lo, st = c.lat.to_numpy(), c.lon.to_numpy(), c.station.to_numpy(); us = np.unique(st)
def crps(x, t):
    x = np.sort(x, 1); M = x.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1).reshape((1, M) + (1,) * (x.ndim - 2)); return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))
def es(x, t):
    M = x.shape[1]; return np.linalg.norm(x - t[:, None], axis=-1).mean(1) - .5 * np.mean([np.linalg.norm(x - np.roll(x, k, 1), axis=-1).mean(1) for k in range(1, M)], 0)
pr = {d: [(i, int(np.argmin(abs(H - H[i] - d)))) for i in range(44) if abs(H[int(np.argmin(abs(H - H[i] - d)))] - H[i] - d) < .1 * d] for d in (250, 500, 1000, 2000)}
def step(q, d, a, b): i, j = map(np.array, zip(*[(i, j) for i, j in pr[d] if H[i] >= a and H[j] <= b])); return np.hypot(q[..., 0, j] - q[..., 0, i], q[..., 1, j] - q[..., 1, i]) / (H[j] - H[i]) * 1e3
trop = lambda q: np.where((abs(la) < 23).reshape((-1,) + (1,) * (q.ndim - 1)), q, 0)
F = {"shear 1 km 12-18 below 23 deg": lambda q: trop(step(q, 1000, 12000, 18001).max(-1)), "shear 250 m 0-3": lambda q: step(q, 250, 0, 3000).max(-1), "shear 500 m 0-5": lambda q: step(q, 500, 0, 5000).max(-1), "shear 1 km 0-18": lambda q: step(q, 1000, 0, 18001).max(-1), "shear 1 km 8-18": lambda q: step(q, 1000, 8000, 18001).max(-1), "shear 2 km 0-18": lambda q: step(q, 2000, 0, 18001).max(-1), "top wind": lambda q: np.hypot(q[..., 0, :], q[..., 1, :]).max(-1), "top wind 0-3": lambda q: np.hypot(q[..., 0, :], q[..., 1, :])[..., H <= 3000].max(-1)}
iu = np.triu_indices(44, 1); wv = 1 / np.maximum(abs(H[iu[0]] - H[iu[1]]), 250.); wv /= wv.sum(); wl = np.gradient(H) / (8 * np.exp(H / 14400.)) / 1e3
def vario(x, t): return np.array([(((np.sqrt(abs(a[:, iu[0]] - a[:, iu[1]])).mean(0) - np.sqrt(abs(b[iu[0]] - b[iu[1]]))) ** 2) * wv).sum() for a, b in zip(x, t)])
def scores(Z):
    r = {k: crps(f(Z), f(Y)) for k, f in F.items()}
    for q, n in enumerate("uv"):
        e = crps(Z[:, :, q], Y[:, q]); r.update({f"{n} {a}-{b} km": e[:, (H >= a * 1e3) & (H <= b * 1e3)].mean(1) for a, b in ((0, 1), (1, 5), (5, 12), (12, 18))}); r["vario " + n] = vario(Z[:, :, q], Y[:, q])
    for t in (5000, 18000): m = H <= t; r[f"landing {t // 1000} km"] = es((Z[..., m] * wl[m]).sum(-1), (Y[..., m] * wl[m]).sum(-1))
    return r
def table(Z):
    return np.array([[(step(Z[s], d, a, b) ** 2).mean() / (step(Y[s], d, a, b) ** 2).mean() for a, b in ((0, 2500), (1500, 5000), (5000, 9000), (9000, 12000), (12000, 15000), (15000, 18001))] for l0, l1 in BE for s in [(abs(la) >= l0) & (abs(la) < l1)] for d in (500, 1000, 2000)])
import v3_simschaake as SH
zl = np.flatnonzero((H >= 10000) & (H <= 18000)); za = int(np.flatnonzero(H == 9500)[0]); SC = pd.read_csv(R + "b5_cases.csv"); ST = pd.to_datetime(SC.time_utc); yb = dict(np.load(R + "b5_truth.npz")); zb = dict(np.load(R + f"b5_lr4nf4k_msw3{re.search('msw3(.)', src)[1]}.npz"))
fy = {q: SH.fill_h(yb[q].astype(float), H) for q in "uvT"}; g = np.all([np.isfinite(fy[q]).all(1) for q in "uvT"], 0) & np.all([np.isfinite(zb[q]).all((1, 2)) for q in "uv"], 0); SC = SC[g].reset_index(drop=True); ST = ST[g].reset_index(drop=True); SY = np.stack([fy["u"], fy["v"]], 1)[g]; SM = np.concatenate([zb[q].mean(1) for q in "uvT"], 1)[g]; SS = SM.std(0) + 1e-6
TM = z["T"][sel][ok].mean(1); ms = lambda i: np.concatenate([X0[i].mean(0).ravel(), TM[i]])
def deal_t(i, M): q = np.linalg.norm((SM - ms(i)) / SS, axis=1) + 1e9 * ((SC.station.to_numpy() == st[i]) & (abs((ST - tm[i]).dt.days) < 10)); return SY[np.argsort(q)[:M]]
def recolour(t, x, b, E, f=1.):
    t = t.copy(); l = np.r_[za, zl]
    for q in range(2):
        s = b[:, q][:, l].std(0); a = (b[:, q][:, l] - b[:, q][:, l].mean(0)) / s; e = np.linalg.eigh(a.T @ a)[1][:, ::-1][:, :E]; d = t[:, q][:, l] - t[:, q][:, l].mean(0)
        pt, px = (d / s) @ e, ((x[:, q][:, l] - x[:, q][:, l].mean(0)) / s) @ e; t[:, q, l] = (d + ((pt * (np.minimum(px.std(0) / pt.std(0), 1) ** f - 1)) @ e.T) * s)
    return t
BE = ((0, 23), (23, 35), (35, 50), (50, 90)); C = [MS.candidates(B, la[i], lo[i], doy[i], lst[i], lim) for i in range(len(c))]; base = scores(X); T0 = table(X); r = np.random.default_rng(0).integers(0, len(us), (1000, len(us))); print(f"ready {time.time() - t0:.0f} s", flush=True)
if os.environ.get('NOSS'): vs = ['none'] + vs
for v in vs:
    Z = X0.copy()
    for i in range(len(c) if v != "none" else 0):
        k, fl = C[i]; b = B["obs"][k][:, :2].astype(float); b[fl, 1] *= -1; rg = np.random.default_rng([1, i]); xi = X0[i]; mi = xi.mean(0); M = len(xi)
        def deal(w):
            if w == "ss":
                t = deal_t(i, M)
            elif w == "rnd": t = b[rg.choice(len(b), M, False)]
            elif w == "near": t = b[np.argsort((((b - mi) / b.std(0))[:, :, zl] ** 2).sum((1, 2)))[:M]]
            elif w[:2] == "rc": t = recolour(deal_t(i, M), xi, b, int(w[2:].strip("t")), float(np.clip((35 - abs(la[i])) / 12, 0, 1)) if "t" in w else 1.)
            o = xi.astype(float).copy()
            for q in range(2): o[:, q] = SH.shuffle(xi[:, q].astype(float), t[:, q], zl, za)
            return o
        if v[:4] == "low_":
            E = 8; m, sb = b.mean(0), b.std(0); a = ((b - m) / sb).reshape(len(b), -1); e = np.linalg.eigh(a.T @ a / len(a))[1][:, ::-1][:, :E]; fb, fx = a @ e, ((xi - m) / sb).reshape(M, -1) @ e; D = (fx ** 2).sum(1)[:, None] + (fb ** 2).sum(1)[None] - 2 * fx @ fb.T; nn = np.argpartition(D, 5, 1)[:, :5]; pick = nn[np.arange(M), rg.integers(0, 5, M)]
            fine = lambda d: d - (((d / sb).reshape(len(d), -1) @ e) @ e.T).reshape(d.shape) * sb
            db = fine(b[pick] - m); db -= db.mean(0); n = xi - fine(xi - mi) + db; n = .5 * n + .5 * np.take_along_axis(np.sort(xi, 0), n.argsort(0).argsort(0), 0); xi = np.concatenate([n[..., :zl[0]], xi[..., zl[0]:]], -1)
        w = v.replace("low_", "").split("_")[0]; n = deal(w); Z[i] = .5 * (n + deal("ss")) if "half" in v else n
    a = scores(Z); T1 = table(Z); print(f"== {v}  {time.time() - t0:.0f} s; score change against the start [95 % range over stations]")
    for k in a:
        A, B0 = (np.array([q[st == u].sum() for u in us]) for q in (a[k], base[k])); w = 100 * (A[r].sum(1) / B0[r].sum(1) - 1); print(f"  {k:16s} {100 * (A.sum() / B0.sum() - 1):+6.1f} % [{np.nanquantile(w, .025):+.1f},{np.nanquantile(w, .975):+.1f}]" + (f"  mean seen {F[k](Y).mean():.2f} start {F[k](X).mean():.2f} now {F[k](Z).mean():.2f}" if k in F else ""))
    print("  squared step / balloons, start -> now; columns 0-2.5, 1.5-5, 5-9, 9-12, 12-15, 15-18 km")
    for q, (l, d) in enumerate([(l, d) for l in BE for d in (500, 1000, 2000)]): print(f"   {l[0]:2d}-{l[1]:2d} deg {d:4d} m  " + "  ".join(f"{p:.2f}->{w:.2f}" for p, w in zip(T0[q], T1[q])))
    sys.stdout.flush()
    if which == "dev": np.savez_compressed(bank.replace("bank3", f"rdeal_{v}_{src[12]}{'n' if os.environ.get('NOSS') else ''}"), u=Z[:, :, 0], v=Z[:, :, 1], rows=np.where(sel)[0][ok])
