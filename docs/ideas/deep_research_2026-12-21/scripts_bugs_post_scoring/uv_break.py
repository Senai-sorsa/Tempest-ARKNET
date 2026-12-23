"""CPU diagnostic (nothing fitted, nothing written): what does per-variable SimSchaake pairing do to u-v(-T) dependence at 10-18 km?
DEV 2022-23. Arms: pre (before the step), sep (file as shipped), joint (one template per member for u and v: optimal match on both anchors), jointT (T too)."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment as LSA
import earthgram_global as EG, rebuild_bench as RB, v3_simschaake as SS

KIT = SS.KIT; H = EG.heights(); PRE = "lr4nf4k_msw3a_lqm70s50"; SEP = PRE + "_sshigh_uv"; FB = "b5_gxs_lr4nf4k_s100"
c = pd.read_csv(RB.CASES); dev = np.flatnonzero(c.year.isin([2022, 2023]).to_numpy()); st = c.station.to_numpy()[dev]
zt = np.load(KIT + "/dev_truth.npz"); assert list(zt["case"]) == c.case.tolist()


def get(n, vs="uvT"):
    z = np.load(f"{KIT}/{n}.npz"); assert list(z["case"]) == c.case.tolist()
    return {v: z[v][dev].astype(np.float32) for v in vs}


pre = get(PRE); mq = np.concatenate([np.nanmean(pre[v], 1) for v in "uvT"], 1)
sep = {**get(SEP, "uv"), "T": pre["T"]}
y = {v: zt[v][dev].astype(np.float32) for v in "uvT"}
M = pre["u"].shape[1]; print("n dev", len(dev), "members", M)
g = np.isfinite(y["u"]) & np.isfinite(y["v"])
band = lambda a, b: (H >= a) & (H <= b)
print("truth cases with a missing level: 5-18 km", (~g[:, band(5000, 18000)]).any(1).mean().round(3), "| 5-16 km", (~g[:, band(5000, 16000)]).any(1).mean().round(3), "| at 18 km", (~g[:, -1]).mean().round(3))
yb = np.load(KIT + "/b5_truth.npz"); zb = np.load(f"{KIT}/{FB}.npz")
T = {v: SS.fill_h(yb[v].astype(float), H) for v in "uvT"}
ok = np.flatnonzero(np.all([np.isfinite(T[v]).all(1) for v in "uvT"], 0))
mb = np.concatenate([np.nanmean(zb[v], 1) for v in "uvT"], 1); mu, sd = mb.mean(0), mb.std(0) + 1e-6
nb = ok[SS.neighbours((mq - mu) / sd, (mb[ok] - mu) / sd, M)]
lev = np.flatnonzero(H >= 10000); an = int(np.flatnonzero(H == 9500)[0]); r = lambda a: SS.ranks(a, 0)


def put(x, t, pair):
    o = x.copy(); o[pair[:, None], lev[None]] = np.take_along_axis(np.sort(x[:, lev], 0), r(t[:, lev]), 0); return o


rep = {v: pre[v].copy() for v in "uv"}; joint = {v: pre[v].copy() for v in "uvT"}; agree = []
for i in range(len(dev)):
    for v in "uv":
        if np.isfinite(pre[v][i][:, lev]).all():
            rep[v][i] = SS.shuffle(pre[v][i], T[v][nb[i]], lev, an)
    if not all(np.isfinite(pre[v][i]).all() for v in "uvT"):
        continue
    P = {}
    for v in "uv":
        P[v] = np.empty(M, int); P[v][np.argsort(T[v][nb[i]][:, an], kind="stable")] = np.argsort(pre[v][i][:, an], kind="stable")
    agree.append((P["u"] == P["v"]).mean())
    R1 = np.stack([r(T[v][nb[i]][:, an]) for v in "uv"], 1); R2 = np.stack([r(pre[v][i][:, an]) for v in "uv"], 1)
    pair = LSA(((R1[:, None] - R2[None]) ** 2).sum(-1))[1]
    for v in "uvT":
        joint[v][i] = put(pre[v][i], T[v][nb[i]], pair)
print("parity: rebuild vs shipped file, max |diff|", max(np.nanmax(np.abs(rep[v] - sep[v])) for v in "uv"))
print("share of members whose u and v come from the same template (sep):", round(float(np.mean(agree)), 3), "(chance", 1 / M, ")")
arms = {"pre": pre, "sep": sep, "joint": {"u": joint["u"], "v": joint["v"], "T": pre["T"]}, "jointT": joint}


def cor(a, b):
    a = a - a.mean(1, keepdims=True); b = b - b.mean(1, keepdims=True)
    return (a * b).sum(1) / np.sqrt((a * a).sum(1) * (b * b).sum(1))


i10, i14, i16 = [int(np.argmin(abs(H - h))) for h in (10000, 14000, 16000)]
rms = lambda a: float(np.sqrt(np.nanmean(a ** 2)))
print("\nRMS over cases of within-ensemble corr: same-level u-v | layer shear du-dv 10->14 km | same-level u-T")
for k, e in {**arms, "templates": {v: T[v][nb] for v in "uvT"}}.items():
    d = {v: e[v][..., i14] - e[v][..., i10] for v in "uv"}
    print(f"{k:10s} {rms(cor(e['u'][..., lev], e['v'][..., lev])):.3f} {rms(cor(d['u'], d['v'])):.3f} {rms(cor(e['u'][..., lev], e['T'][..., lev])):.3f}")

A, B = np.array([(a, b) for a in lev[::2] for b in lev[::2]]).T


def es(e):
    X = np.concatenate([e[v][..., lev] for v in "uv"], -1); Y = np.concatenate([y[v][:, lev] for v in "uv"], -1); o = np.full(len(X), np.nan)
    for i in range(len(X)):
        m = np.isfinite(Y[i])
        if not m.any():
            continue
        x = X[i][:, m]; n2 = (x * x).sum(1); d = np.sqrt(np.maximum(n2[:, None] + n2[None] - 2 * x @ x.T, 0))
        o[i] = (np.sqrt(((x - Y[i][m]) ** 2).sum(1)).mean() - d.sum() / (2 * M * (M - 1))) / np.sqrt(m.sum())
    return o


def scores(e):
    s = {}; vg = lambda a, b: np.sqrt(np.abs(a - b))
    s["crps speed 10-18"] = np.nanmean(EG.crps(np.hypot(e["u"], e["v"])[..., lev], np.hypot(y["u"], y["v"])[:, lev]), 1)
    for nm, b in {"10-14": i14, "10-16": i16}.items():
        q = np.hypot(*(e[v][..., b] - e[v][..., i10] for v in "uv")); s["crps |shear| " + nm] = EG.crps(q[..., None], np.hypot(*(y[v][:, b] - y[v][:, i10] for v in "uv"))[:, None])[:, 0]
    s["energy (u,v) 10-18"] = es(e)
    s["u-v cross-vario 10-18"] = np.nanmean((vg(e["u"][..., A], e["v"][..., B]).mean(1) - vg(y["u"][:, A], y["v"][:, B])) ** 2, 1)
    for v in "uv":
        s["vario " + v + " 10-18"] = np.nanmean((vg(e[v][..., A], e[v][..., B]).mean(1) - vg(y[v][:, A], y[v][:, B])) ** 2, 1)
    return s


S = {k: scores(e) for k, e in arms.items()}
for a, b in (("sep", "pre"), ("joint", "pre"), ("joint", "sep")):
    print(f"\n{a} vs {b}: relative change [95 % station CI], negative = {a} better")
    for m in S[a]:
        q = EG.boot(S[a][m] - S[b][m], st, np.random.default_rng(3)); n = np.nanmean(S[b][m])
        print(f"  {m:24s} " + "{:+.2%} [{:+.2%}, {:+.2%}]".format(*(x / n for x in q)))

lo = np.flatnonzero(band(5000, 16000)); ys = np.hypot(y["u"], y["v"])[:, lo]; es5 = np.hypot(pre["u"], pre["v"])[..., lo]; ym = np.nanmax(ys, 1)
bad = ~np.isfinite(ys).all(1)
if bad.any():
    full = es5[bad].max(-1).mean(1); mk = np.where(np.isfinite(ys[bad])[:, None], es5[bad], -1).max(-1).mean(1)
    print(f"\njetmax 5-16: {bad.sum()} of {len(bad)} cases truncated; member mean minus truth there: all levels {np.nanmean(full - ym[bad]):+.2f} m/s, truth-masked {np.nanmean(mk - ym[bad]):+.2f}; complete cases {np.nanmean(es5[~bad].max(-1).mean(1) - ym[~bad]):+.2f}")
