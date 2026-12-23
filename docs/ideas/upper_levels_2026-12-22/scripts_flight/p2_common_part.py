"""Repair of s1.184: part of what the upper sampler cannot know is common to a whole region for days (p1). The mixed noise gets a common share:
C' = f exp(-hours / tau) + (1 - f) C, f by variable and height, C the kernel of s1.184. Done level by level with lower Cholesky factors, so the first anchor stays bit for bit
and every place keeps its own spread. No new network.
fit  : cases of 2020-21; f = (real likeness - drawn on) / (drawn off - drawn on); pairs in space give f, station lags give f exp(-lag / tau).
judge: new pairs of 2022-23 (another draw of cases than p1; those years were used for the diagnosis, not for a fit).
Rules, set before the first run of judge: (1) size of the difference, all cases, .85-1.15 in every cell; (2) CRPS of the difference: mean over cells better than one seed AND than s1.184, both by more than 1 %;
no cell worse than one seed with its range above 0; (3) spread at one place within 3 % of one seed's.
Usage: p2_common_part.py cases <fit|judge> <D|L|S> <pairs> <out.npz> [p2_fit.npz]   |   fit <out> <D> <L> <S>   |   judge <D> <L> <S>"""
import sys, time, inspect; sys.path[:0] = [".", "scripts/global"]
import numpy as np
LV = np.array([19., 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 32, 34]); HV = np.arange(36., 77, 2); LAG = np.array([12., 24, 36, 48])
def like(a, b): return 2 * (a * b).mean() / ((a ** 2).mean() + (b ** 2).mean())
def cases(which, kind, npairs, out, fit=None):
    import v3_s1184_corridor_noise_judge as J; from tempest.output import corridor_noise as cn
    J.BH = (20e3, 24e3, 30e3); lo_, hi_ = cn.low, cn.high; mode = {"m": "on"}; ns = J.__dict__
    if which == "fit":
        for f in ("balloon_cases", "saber_cases"):
            s = inspect.getsource(ns[f]).replace("2022", "2020").replace("2023", "2021"); exec(s, ns)
    P = dict(np.load(fit)) if fit else None
    def lift(C, x, f, tau, hours):  # x (anchors, n, levels), C (anchors, anchors, levels)
        o = np.empty_like(x); dt = abs(hours[:, None] - hours[None])
        for j in range(x.shape[-1]):
            K = f[j] * np.exp(-dt / tau[j]) + (1 - f[j]) * C[:, :, j]; i = np.arange(len(K)); K[i, i] = 1; e = 1e-9 * np.eye(len(K))
            o[:, :, j] = np.linalg.cholesky(K + e) @ np.linalg.solve(np.linalg.cholesky(C[:, :, j] + e), x[:, :, j])
        return o
    def low(k, Lg, la, lo, hours, doy, lsd, n, seed):
        e = lo_(k, Lg, la, lo, hours, doy, lsd, n, seed)
        if mode["m"] == "on": return e
        Q = np.linalg.solve(Lg, k["V"] * np.sqrt(k["lam"])); u, _, vt = np.linalg.svd(Q); W = (Lg @ (u @ vt)) ** 2; s2 = W.sum(1); C = np.einsum("jm,mab->abj", W / s2[:, None], cn.low_cov(k, la, lo, hours, doy, lsd))
        y = np.linalg.solve(Lg, lift(C, e @ Lg.T, P["f"].ravel(), P["tau"].ravel(), hours).reshape(-1, len(Lg)).T).T.reshape(e.shape); y[0] = e[0]; return y
    def high(key, shape, la, lo, hours):
        e, C = hi_(key, shape, la, lo, hours)
        if mode["m"] == "on": return e, C
        y = lift(np.repeat(C[:, :, None], shape[-1], 2), e, P["fh"][key[1] - 34], P["tauh"][key[1] - 34], hours); y[0] = e[0]; return y, C
    cn.low, cn.high = low, high; rng = np.random.default_rng(2020 if which == "fit" else 4242); t0 = time.time(); g = J.api._global_runtime("models/global/bundle_v3")
    C = J.saber_cases(npairs, rng) if kind == "S" else [c for c in J.balloon_cases(npairs, rng) if c["kind"] == kind]; arms = ["off", "on"] + (["common"] if fit else []); X = {a: [] for a in arms}; Y, M = [], []
    for i, c in enumerate(C):
        try:
            o = {}
            for a in arms: mode["m"] = a; o[a] = J.ab(J.build(c, 48, 9000 + i, g, None if a == "off" else J.KERN), kind)
        except Exception as e: print("skip", repr(e)[:90]); continue
        assert all(np.abs(o[a][0] - o["off"][0]).max() < 1e-9 for a in arms)  # first place unchanged (rounding 3e-14 K seen)
        for a in arms: X[a].append(o[a].astype(np.float32))
        yr = (c["A"]["time"].year if kind == "S" else int(str(np.datetime64(c["A"]["hour"], "h"))[:4])); assert yr in ((2020, 2021) if which == "fit" else (2022, 2023))
        Y.append(np.stack([c["A"]["y"], c["B"]["y"]])); M.append([c["A"]["lat"], c["lag"], c["dist"], c["A"]["time"].value // 86_400_000_000_000 if kind == "S" else c["A"]["hour"] // 24])
    np.savez(out, Y=np.stack(Y), M=np.array(M, float), **{a: np.stack(v) for a, v in X.items()}); print(kind, len(Y), "cases", round(time.time() - t0), "s")
def get(d, a, iv, ih, w=slice(None)):
    x = d[a][w][:, :, iv, :, ih].astype(float); y = d["Y"][w][:, :, iv, ih].astype(float); m = x.mean(2); return x, y, m
def f_of(d, iv, ih, w=slice(None)):
    r = {}
    for a in ("off", "on"): x, y, m = get(d, a, iv, ih, w); xa = x - m[:, :, None]; r[a] = like(xa[:, 0], xa[:, 1]); re = like(y[:, 0] - m[:, 0], y[:, 1] - m[:, 1])
    return (re - r["on"]) / (r["off"] - r["on"])
def fit(out, D, L, S):
    D, L, S = (dict(np.load(p)) for p in (D, L, S)); fs = np.array([[f_of(D, v, h) for h in range(3)] for v in range(3)]); lg = L["M"][:, 1]; fl = np.array([[f_of(L, v, h) for h in range(3)] for v in range(3)]); fh = np.array([f_of(S, 0, h) for h in range(4)])
    print("common share, space, rows u v T, 20 24 30 km:", fs.round(2).tolist(), "\nstation lags 12-48 h:", fl.round(2).tolist(), "\nT 40 50 60 70 km:", fh.round(2).tolist())
    fs, fl, fh = (np.clip(x, .02, .95) for x in (fs, fl, fh)); f0 = np.maximum(fs, fl); tau = np.clip(30 / np.maximum(-np.log(np.minimum(fl / f0, .999)), 1e-3), 6, 2000); ip = lambda a: np.stack([np.interp(LV, [20, 24, 30], r) for r in a]); print("used:", f0.round(2).tolist(), "memory h:", tau.round(0).tolist())
    T = np.interp(HV, [40, 50, 60, 70], fh); one = np.ones(21); np.savez(out, f=ip(f0), tau=ip(tau), fh=np.stack([T, f0[0, 2] * one, f0[1, 2] * one]), tauh=np.stack([tau[2, 2] * one, tau[0, 2] * one, tau[1, 2] * one]))
def judge(*ps):
    rng = np.random.default_rng(3); arms = ("off", "on", "common"); G = {a: [] for a in arms}; ok1 = ok2 = ok3 = True
    for kind, p in zip("DLS", ps):
        d = dict(np.load(p)); day = np.unique(d["M"][:, 3], return_inverse=True)[1]; W = rng.multinomial(day.max() + 1, np.ones(day.max() + 1) / (day.max() + 1), 1000).astype(float); print(kind, len(d["Y"]), "cases: size of difference one seed, s1.184, common | CRPS against one seed %: s1.184, common [range] | common against s1.184 [range]")
        for iv, v in enumerate(("T",) if kind == "S" else ("u", "v", "T")):
            for ih, h in enumerate((40, 50, 60, 70) if kind == "S" else (20, 24, 30)):
                sz, c, sp = {}, {}, {}
                for a in arms:
                    x, y, m = get(d, a, iv, ih); q = x[:, 1] - x[:, 0]; t = y[:, 1] - y[:, 0]; n = q.shape[1]; sz[a] = np.sqrt(q.var(1, ddof=1).mean() / ((t - q.mean(1)) ** 2).mean()); sp[a] = np.sqrt(x[:, 1].var(1).mean())
                    s = np.sort(q, 1); c[a] = np.bincount(day, abs(q - t[:, None]).mean(1) - (s * (2 * np.arange(1, n + 1) - n - 1)).sum(1) / n / (n - 1), day.max() + 1)
                pc = lambda a, b: (100 * (c[a].sum() / c[b].sum() - 1), *np.quantile(100 * ((W @ c[a]) / (W @ c[b]) - 1), [.025, .975])); r = pc("common", "off"); q = pc("common", "on"); G["off"].append(0); G["on"].append(pc("on", "off")[0]); G["common"].append(r[0]); g3 = sp["common"] / sp["off"]
                ok1 &= .85 <= sz["common"] <= 1.15; ok2 &= r[1] <= 0; ok3 &= abs(g3 - 1) <= .03; print(f"  {v} {h} km  {sz['off']:.2f} {sz['on']:.2f} {sz['common']:.2f} | {G['on'][-1]:+.1f}, {r[0]:+.1f} [{r[1]:+.1f}, {r[2]:+.1f}] | {q[0]:+.1f} [{q[1]:+.1f}, {q[2]:+.1f}] | spread at one place x{g3:.3f}")
    a, b = np.mean(G["common"]), np.mean(G["on"]); rel = 100 * ((1 + a / 100) / (1 + b / 100) - 1); print(f"mean over cells against one seed: s1.184 {b:+.1f}, common {a:+.1f}; common against s1.184 {rel:+.1f} | rule 1 {ok1}, rule 2 {ok2 and a < -1 and rel < -1}, rule 3 {ok3}")
{"cases": lambda w, k, n, *o: cases(w, k, int(n), *o), "fit": fit, "judge": judge}[sys.argv[1]](*sys.argv[2:])
