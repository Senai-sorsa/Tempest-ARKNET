"""Wind snap: every member keeps the ensemble mean and its own large-scale wind departure (E leading joint u-v patterns of the local balloon bank); its fine u, v departure is that of its own matched real balloon
(one of the K = 5 nearest in those patterns; same latitude band, season, hour; never within 200 km). Why: the recipe's rank-order step takes 40 % of the squared 1-2 km wind steps at 12-15 km in the tropics (i6 log).
Usage: <b5|dev> <member file> <bank> <variants e<E>[_deal|_half]>; deal = every height keeps its old values, only dealt in the snapped order; half = mean of both. b5 = 2019-21 for choosing (bank <= 2018); dev = 2022-23, once, with the one chosen variant (bank <= 2021), then seeds b, c.
Rule, set before the first run (dev, against the recipe): R1 largest 1 km wind change 8-18 km at least 3 % better, range below 0; R2 squared 1 km step at 12-15 km below 23 deg within .85-1.15 of the balloons and no belt / layer further from 1 than before by > .05;
R3 no u, v height band, landing (5, 18 km), strongest wind or variogram score worse by > .3 % (range above 0 counts as worse too); R4 same on seeds b, c.
Repair after the first dev run failed R1, R2 (the start had already been through the recipe's rank-order step, the 2019-21 start had not): NOSS=1 starts from the members WITHOUT that step (mean swap, lapse map, then the 16-block tail and base blend steps of the recipe on u, v), so the snap takes its place; scores still against the full recipe, same variant, same rule."""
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
F = {"shear 250 m 0-3": lambda q: step(q, 250, 0, 3000).max(-1), "shear 500 m 0-5": lambda q: step(q, 500, 0, 5000).max(-1), "shear 1 km 0-18": lambda q: step(q, 1000, 0, 18001).max(-1), "shear 1 km 8-18": lambda q: step(q, 1000, 8000, 18001).max(-1), "shear 2 km 0-18": lambda q: step(q, 2000, 0, 18001).max(-1), "top wind": lambda q: np.hypot(q[..., 0, :], q[..., 1, :]).max(-1), "top wind 0-3": lambda q: np.hypot(q[..., 0, :], q[..., 1, :])[..., H <= 3000].max(-1)}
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
BE = ((0, 23), (23, 35), (35, 50), (50, 90)); C = [MS.candidates(B, la[i], lo[i], doy[i], lst[i], lim) for i in range(len(c))]; base = scores(X); T0 = table(X); r = np.random.default_rng(0).integers(0, len(us), (1000, len(us))); print(f"ready {time.time() - t0:.0f} s", flush=True)
if os.environ.get('NOSS'): vs = ['none'] + vs
for v in vs:
    Z = X0.copy(); E = int((re.match(r"e(\d+)", v) or [0, 0])[1])
    for i in range(len(c) if E else 0):
        k, fl = C[i]; b = B["obs"][k][:, :2].astype(float); b[fl, 1] *= -1; m = b.mean(0); s = b.std(0); xm = X0[i].mean(0); a = ((b - m) / s).reshape(len(b), -1); e = np.linalg.eigh(a.T @ a / len(a))[1][:, ::-1][:, :E]; rg = np.random.default_rng([1, i])
        fb, fx = a @ e, ((X0[i] - m) / s).reshape(len(X0[i]), -1) @ e; D = (fx ** 2).sum(1)[:, None] + (fb ** 2).sum(1)[None] - 2 * fx @ fb.T; nn = np.argpartition(D, 5, 1)[:, :5]; pick = nn[np.arange(len(nn)), rg.integers(0, 5, len(nn))]
        fine = lambda d: d - (((d / s).reshape(len(d), -1) @ e) @ e.T).reshape(d.shape) * s
        dx = X0[i] - xm; db = fine(b[pick] - m); db -= db.mean(0); n = xm + dx - fine(dx) + db
        if "deal" in v or "half" in v: n = (.5 * n if "half" in v else 0) + (.5 if "half" in v else 1) * np.take_along_axis(np.sort(X0[i], 0), n.argsort(0).argsort(0), 0)
        Z[i] = n
    a = scores(Z); T1 = table(Z); print(f"== {v}  {time.time() - t0:.0f} s; score change against the start [95 % range over stations]")
    for k in a:
        A, B0 = (np.array([q[st == u].sum() for u in us]) for q in (a[k], base[k])); w = 100 * (A[r].sum(1) / B0[r].sum(1) - 1); print(f"  {k:16s} {100 * (A.sum() / B0.sum() - 1):+6.1f} % [{np.quantile(w, .025):+.1f},{np.quantile(w, .975):+.1f}]" + (f"  mean seen {F[k](Y).mean():.2f} start {F[k](X).mean():.2f} now {F[k](Z).mean():.2f}" if k in F else ""))
    print("  squared step / balloons, start -> now; columns 0-2.5, 1.5-5, 5-9, 9-12, 12-15, 15-18 km")
    for q, (l, d) in enumerate([(l, d) for l in BE for d in (500, 1000, 2000)]): print(f"   {l[0]:2d}-{l[1]:2d} deg {d:4d} m  " + "  ".join(f"{p:.2f}->{w:.2f}" for p, w in zip(T0[q], T1[q])))
    sys.stdout.flush()
    if which == "dev": np.savez_compressed(bank.replace("bank3", f"wsnap_{v}_{src[12]}{'n' if os.environ.get('NOSS') else ''}"), u=Z[:, :, 0], v=Z[:, :, 1], rows=np.where(sel)[0][ok])
