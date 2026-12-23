"""dr.12. 1) pseudo-truth: one stack member per case is the truth, the other 99 are the ensemble, scaled by s about their mean: best s must be 1.
Thresholds: gate (scored truth), 2019-21 observations, leave-one-case-out (q from the station's OTHER scored cases; independent of the case, no new data).
2) the 23 tail-only FAILs again, ALL 12 tail cells, all 44 stations where possible: verdict counts and CI width by threshold. Prints only."""
from common import *
import re, ast, os, pathlib
cf, yf, _ = load("b5_cases.csv", "b5_truth.npz", "b5_lr4nf4k_msw3a.npz", 2021); cd, Y, X = load("dev_cases.csv", "dev_truth.npz", "lr4nf4k_msw3a_lqm70s50_sshigh_uv.npz", 2023); _ = None
sd, sf = cd.station.to_numpy(), cf.station.to_numpy(); com = np.array([(sf == s).sum() >= 20 for s in sd]); us = np.unique(sd); ch = boots(sd)
print("stations with >= 20 cases in 2019-21:", len(set(sd[com])), "of", len(us))
g_ = lambda d, s: np.hypot(d["u"], d["v"]) if s else d["T"]; CE = (("spd>q90", 1, .9), ("T>q90", 0, .9), ("T<q10", 0, .1))
def thr(y, ref, q, how):
    o = np.full(y.shape, np.nan)
    for s in us:
        i = np.flatnonzero(sd == s)
        if how == "gate": o[i] = np.nanquantile(y[i], q, 0)
        elif how == "2019-21": o[i] = np.nanquantile(ref[sf == s], q, 0) if com[i[0]] else np.nan
        else:
            for k in i: o[k] = np.nanquantile(y[i[i != k]], q, 0)
    return o
def tw(x, y, t, q): f = np.maximum if q > .5 else np.minimum; return EG.crps(f(x, t[:, None]), f(y, t))
hw = ("gate", "2019-21", "loo"); SS = (.8, .9, 1., 1.1, 1.2); rg = np.random.default_rng(5); acc = {}
for rep in range(4):
    k = rg.integers(0, 100, len(sd)); ot = np.array([np.r_[0:i, i + 1:100] for i in k])
    for nm, sp, q in CE:
        z = g_(X, sp); y = z[np.arange(len(k)), k]; z = z[np.arange(len(k))[:, None], ot]; mu = z.mean(1, keepdims=True); ref = g_(yf, sp)
        for h in hw:
            t = thr(y, ref, q, h)
            for s in SS:
                c = tw(mu + s * (z - mu), y, t, q)
                for b, j in RE.BAND.items(): acc.setdefault((nm, b, h, s), []).append(np.nanmean(c[:, j], 1))
print("1) pseudo-truth, tail score relative to s = 1, %; s =", *(s for s in SS))
for nm, _s, _q in CE:
    for b in RE.BAND:
        m = {(h, s): np.nanmean(acc[nm, b, h, s]) for h in hw for s in SS}; print(f"{nm:8s}{b:9s}", " | ".join(h + " " + " ".join(f"{100 * (m[h, s] / m[h, 1.] - 1):+.1f}" for s in SS) for h in hw))
src = open(__file__.replace("scripts_verify_post_stack", "scripts_main").replace("tails_check", "tail_recheck"), encoding="utf-8").read(); src = src[:src.index("c = pd.read_csv")]; exec(src[src.index("B ="):])
c = pd.read_csv(B + "dev_cases.csv"); K = c.year.isin([2022, 2023]).to_numpy(); mem = {}
TH = {(nm, h): thr(g_(Y, sp), g_(yf, sp), q, h) for nm, sp, q in CE for h in hw}
def arm(f):
    if f not in mem:
        z = np.load(B + f + ".npz"); assert list(z["case"]) == c.case.astype(str).tolist(), f; d = {v: z[v][K].astype(float) for v in RE.V}; mem[f] = {}
        for nm, sp, q in CE:
            for h in hw:
                r = tw(g_(d, sp), g_(Y, sp), TH[nm, h], q)
                for b, j in RE.BAND.items(): mem[f][f"tw {nm} {b}", h] = np.nanmean(r[:, j], 1)
    return mem[f]
print("2) logged tail-only FAILs, all 12 tail cells"); cnt = {h: 0 for h in hw}; new = {h: 0 for h in hw}; wid = {h: [] for h in hw}; drop = {h: [] for h in hw}; n = 0
for (a, b), (w, bt) in jobs.items():
    if a.startswith("gxs_stkCnf") or not all(os.path.exists(B + f + ".npz") for f in (a, b)): continue
    A, C = arm(a), arm(b); n += 1; F = {h: {} for h in hw}
    for (cell, h) in A:
        mu, lo, hi = EG.boot(A[cell, h] - C[cell, h], sd, np.random.default_rng(3)); m = np.nanmean(C[cell, h]); wid[h].append(100 * (hi - lo) / m)
        if lo > 0 and mu / m > .005: F[h][cell] = 100 * mu / m
    was = {re.sub(r" [+-][\d.]+%$", "", x) for x in w}
    for h in hw: cnt[h] += bool(F[h]); new[h] += len(set(F[h]) - was); drop[h] += [100 * np.nanmean(A[x, h] - C[x, h]) / np.nanmean(C[x, h]) for x in was]
    print(f"{a} vs {b}", "|", " || ".join(h + ": " + (", ".join(f"{k[3:]} {v:+.1f}" for k, v in F[h].items()) or "none") for h in hw), flush=True)
print("arms", n, "| with a failing tail cell", cnt, "| failing cells not in the log", new, "| mean CI width", {h: round(np.mean(v), 2) for h, v in wid.items()}, "| mean change in the logged cells", {h: round(np.mean(v), 2) for h, v in drop.items()})
