"""Member snap: every member looks up its own nearest real balloon (large-scale T shape, optionally wind) among past balloons of the same latitude band, season and hour,
never within 200 km of the site; the members' T values are then dealt out in those balloons' order (values at every single height unchanged). Usage: <set b5|dev> <bank.npz> <variants...>
b5 = 2019-21 for choosing (bank <= 2018); dev = 2022-23 judged once with the chosen variant (bank <= 2021).
Rule set before the first run (DEV): (1) steepest lapse 5-18 km, T roughness, T60-T10 and strongest inversion 0-3 km each at least 5 % better or in the case of the last two not worse, ranges below 0 for the first two;
(2) T variogram score, T energy score, ln p drop 0-18 km and joint u-v-T energy score not worse by > 0.5 %; (3) single heights unchanged by construction.
Added about 04:58 CST 23 Dec, after the choice on 2019-21 (q8_k5_swap_cap_lim5) and before the only DEV run: the swap changes single-height values, so (3) becomes: no T height band worse by > 0.3 %.
variant = qE[_wF][_kK][_low|_mix]: E leading T patterns in the match, F weight of wind patterns, K nearest to choose from; ss = old re-ordering by the 100 balloons nearest to the mean (full height)."""
import sys, re, time; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, earthgram_global as EG, v3_simschaake as SS
which, bank, *vs = sys.argv[1:]; H = EG.heights(); R = "data/kit/rebuild/"; t0 = time.time()
B = dict(np.load(bank))
if which == "b5":
    c = pd.read_csv(R + "b5_cases.csv"); y = dict(np.load(R + "b5_truth.npz")); z = dict(np.load(R + "b5_lr4nf4k_msw3a.npz")); sel = np.ones(len(c), bool); lim = 2018
else:
    import rebuild_bench as RB
    c, y, _, _ = RB.load(); z = dict(np.load(R + "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap.npz")); sel = c.year.isin([2022, 2023]).to_numpy(); lim = 2021
assert list(z["case"]) == c.case.tolist()
V = ("u", "v", "T"); X = np.stack([z[v][sel] for v in V], 2).astype(np.float32); Y = np.stack([y[v][sel] for v in V], 1).astype(float); c = c[sel].reset_index(drop=True)
ok = np.isfinite(X).all((1, 2, 3)) & np.isfinite(Y).all((1, 2)); X, Y, c = X[ok], Y[ok], c[ok].reset_index(drop=True); print(which, "cases", len(c), "members", X.shape[1], "bank", (B["year"] <= lim).sum(), flush=True)
tm = pd.to_datetime(c.time_utc); lst = ((tm.dt.hour + c.lon / 15) % 24).to_numpy(); doy = tm.dt.dayofyear.to_numpy(); la, lo = c.lat.to_numpy(), c.lon.to_numpy(); st = c.station.to_numpy()
cyc = lambda a, b, p: abs((a - b + p / 2) % p - p / 2)
def cand(i, need=2500):
    far = np.hypot(B["lat"] - la[i], cyc(B["lon"], lo[i], 360) * np.cos(np.radians(la[i]))) > 1.8; d = cyc(B["doy"], doy[i], 365.25); opp = cyc(B["doy"], doy[i] + 182.6, 365.25)
    s = np.where(B["lat"] * la[i] >= 0, d, opp); q = (B["year"] <= lim) & far; dl = abs(abs(B["lat"]) - abs(la[i]))
    for f in (1, 1.6, 2.5, 5):
        k = np.where(q & (dl < 8 * f) & (s < 30 * f) & (cyc(B["lst"], lst[i], 24) < 2.5 * f))[0]
        if len(k) >= need: break
    return k, B["lat"][k] * la[i] < 0
def deal(x, t, lev=None):                                                             # x, t (M,L): member j gets the value of the rank its own balloon holds
    o = x.copy(); lev = np.arange(x.shape[1]) if lev is None else lev; o[:, lev] = np.take_along_axis(np.sort(x[:, lev], 0), SS.ranks(t[:, lev], 0), 0); return o
def crps(x, t):
    x = np.sort(x, 1); M = x.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1).reshape((1, M) + (1,) * (x.ndim - 2)); return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))
g = lambda x: 1e3 * np.diff(x, axis=-1) / np.diff(H); at = lambda x, h: x[..., int(np.argmin(abs(H - h)))]; low = H[1:] <= 3000; up = H[:-1] >= 5000
F = {"T60-T10": lambda x: at(x, 60) - at(x, 10), "T300-T60": lambda x: at(x, 300) - at(x, 60), "T1000-T300": lambda x: at(x, 1000) - at(x, 300), "T3-T1km": lambda x: at(x, 3000) - at(x, 1000), "T6-T3km": lambda x: at(x, 6000) - at(x, 3000), "T10-T6km": lambda x: at(x, 10000) - at(x, 6000), "T14-T10km": lambda x: at(x, 14000) - at(x, 10000), "T18-T14km": lambda x: at(x, 18000) - at(x, 14000),
     "inversion 0-3": lambda x: g(x)[..., low].max(-1), "lapse 0-3": lambda x: g(x)[..., low].min(-1), "inversion 5-18": lambda x: g(x)[..., up].max(-1), "lapse 5-18": lambda x: g(x)[..., up].min(-1), "rough T": lambda x: abs(np.diff(x, 2, axis=-1)).mean(-1), "coldest T": lambda x: x[..., H >= 8000].min(-1), "ln p 0-5": lambda x: np.trapezoid(3416 / x[..., H <= 5000], H[H <= 5000] / 1e3), "ln p 0-18": lambda x: np.trapezoid(3416 / x, H / 1e3)}
sdv = np.nanstd(Y, 0)
def esc(x, t):                                                                        # fair energy score over (n,M,D)
    M = x.shape[1]; a = np.sqrt(((x - t[:, None]) ** 2).sum(-1)).mean(1); s = np.zeros(len(x)); r = range(1, M, max(1, M // 24)); 
    for k in r: s += np.sqrt(((x - np.roll(x, k, 1)) ** 2).sum(-1)).mean(1)
    return a - .5 * s / len(r)
iu = np.triu_indices(44, 1); wv = 1 / np.maximum(abs(H[iu[0]] - H[iu[1]]), 250.); wv /= wv.sum()
def vario(x, t): return np.array([(((np.sqrt(abs(a[:, iu[0]] - a[:, iu[1]])).mean(0) - np.sqrt(abs(b[iu[0]] - b[iu[1]]))) ** 2) * wv).sum() for a, b in zip(x, t)])
def scores(Xv):
    r = {k: crps(f(Xv[:, :, 2]), f(Y[:, 2])) for k, f in F.items()}; e_ = crps(Xv[:, :, 2].reshape(len(Xv), Xv.shape[1], -1), Y[:, 2]); r.update({f"T {lo_}-{hi_} m": e_[:, (H >= lo_) & (H <= hi_)].mean(1) for lo_, hi_ in ((10, 10), (50, 1000), (1001, 5000), (5001, 12000), (12001, 18000))}); r["vario T"] = vario(Xv[:, :, 2], Y[:, 2]); r["energy T"] = esc(Xv[:, :, 2] / sdv[2], Y[:, 2] / sdv[2]); r["energy uvT"] = esc((Xv / sdv).reshape(*Xv.shape[:2], -1), (Y / sdv).reshape(len(Y), -1)); return r
cov = lambda x, t: np.mean((t >= np.quantile(x, .05, 1)) & (t <= np.quantile(x, .95, 1)))
CAP = any("cap" in v for v in vs)                                                    # variants with _cap: the recipe's lapse cap is applied to both sides (dev base already has it)
if CAP:
    from v3_post_stack import cap_T
    if which == "b5": X[:, :, 2] = cap_T(X[:, :, 2].astype(float), H)
    print(f"cap on {time.time() - t0:.0f} s", flush=True)
base = scores(X); us = np.unique(st); r = np.random.default_rng(0).integers(0, len(us), (1000, len(us))); C = [cand(i) for i in range(len(c))]; print("candidates per case, 5/50/95 %", np.quantile([len(k[0]) for k in C], [.05, .5, .95]), f"{time.time() - t0:.0f} s", flush=True)
for v in vs:
    q = re.match(r"(?:q(\d+))?(?:_?w([\d.]+))?(?:_k(\d+))?", v); E, wf, K = int(q[1] or 0), float(q[2] or 0), int(q[3] or 1); Z = X.copy(); rg = np.random.default_rng(1)
    for i in range(len(c)):
        k, flip = C[i]; b = B["obs"][k].copy(); b[flip, 1] *= -1; m = b.mean(0); s = b.std(0); xm = X[i].mean(0)
        if v.startswith("ss"):
            d = ((((b - xm) / s) ** 2).sum((1, 2))); nb = np.argsort(d)[:X.shape[1]]; Z[i, :, 2] = deal(X[i, :, 2], b[nb, 2]); continue
        def pat(j, n):
            a = (b[:, j] - m[j]) / s[j]; w, e = np.linalg.eigh(a.T @ a / len(a)); e = e[:, ::-1][:, :n]; return a @ e, ((X[i, :, j] - m[j]) / s[j]) @ e
        fb, fx = pat(2, E)
        if wf: p = [pat(j, E) for j in (0, 1)]; fb = np.hstack([fb] + [wf * a[0] for a in p]); fx = np.hstack([fx] + [wf * a[1] for a in p])
        D = (fx ** 2).sum(1)[:, None] + (fb ** 2).sum(1)[None] - 2 * fx @ fb.T; nn = np.argpartition(D, K, 1)[:, :K]; pick = nn[np.arange(len(nn)), rg.integers(0, K, len(nn))]
        if "swap" in v:                                                               # keep the member mean and each member's large-scale part; take the fine departure from its own balloon
            w, e = np.linalg.eigh(((b[:, 2] - m[2]) / s[2]).T @ ((b[:, 2] - m[2]) / s[2])); e = e[:, ::-1][:, :E]; fine = lambda d: d - ((d / s[2]) @ e) @ e.T * s[2]
            dx = X[i, :, 2] - xm[2]; db = fine(b[pick, 2] - m[2]); db -= db.mean(0); Z[i, :, 2] = xm[2] + (dx - fine(dx)) + db
            if "deal" in v: Z[i, :, 2] = .5 * Z[i, :, 2] + .5 * deal(X[i, :, 2], Z[i, :, 2])
            continue
        Z[i, :, 2] = deal(X[i, :, 2], b[pick, 2] + 1e-4 * rg.normal(size=(len(pick), 44)))
    if "lim" in v:                                                                    # below 300 m: no member step steeper than the QQ % quantile of the site's candidate balloons (isotonic, layer mean kept)
        from scipy.optimize import isotonic_regression
        QQ = float(re.search(r"lim(\d+)", v)[1]) / 100; j = H <= 500; ww = np.gradient(H[j])
        for i in range(len(c)):
            lim_ = np.quantile(np.diff(B["obs"][C[i][0]][:, 2][:, j], axis=-1), QQ, 0); G_ = np.r_[0, np.cumsum(-lim_)]; s_ = Z[i, :, 2][:, j].astype(float) + G_
            for m_ in np.where((np.diff(s_, axis=-1) < -1e-6).any(-1))[0]: s_[m_] = isotonic_regression(s_[m_], weights=ww).x
            Z[i, :, 2][:, j] = s_ - G_
    if "cap" in v: Z[:, :, 2] = cap_T(Z[:, :, 2].astype(float), H)
    a = scores(Z); print(f"== {v}  {time.time() - t0:.0f} s")
    for k in a:
        A, B0 = (np.array([s_[st == u].sum() for u in us]) for s_ in (a[k], base[k])); w = 100 * (A[r].sum(1) / B0[r].sum(1) - 1)
        print(f"  {k:15s} {100 * (A.sum() / B0.sum() - 1):+6.1f} % [{np.quantile(w, .025):+.1f},{np.quantile(w, .975):+.1f}]" + (f"  in 5-95 {cov(F[k](X[:, :, 2]), F[k](Y[:, 2])):.3f} -> {cov(F[k](Z[:, :, 2]), F[k](Y[:, 2])):.3f}  mean seen {F[k](Y[:, 2]).mean():.2f} drawn {F[k](X[:, :, 2]).mean():.2f} -> {F[k](Z[:, :, 2]).mean():.2f}" if k in F else ""), flush=True)
    if which == "dev": np.savez_compressed(bank.replace("bank3", f"snap_{v}"), T=Z[:, :, 2], ok=np.where(sel)[0][ok])
