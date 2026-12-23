"""Are the gate's tail cells (RE.tails) biased by taking the station q10 / q90 from the SCORED truth? 1) synthetic: truth N(0,1), 100 members of
sd s, 24 cases per station; expected tail score by s with the threshold from the scored cases, from 36 other cases, and the true one. A proper
score is lowest at s = 1. 2) real: per-height spread factor on the DEV stack, thresholds from DEV truth (gate) or from 2019-21 truth of the
same station. CPU, prints only. Usage: python tail_threshold.py a|b|c"""
import numpy as np
rg = np.random.default_rng(1); S = np.r_[.8:1.41:.1]; N, M = 24, 100
def cr(t, o): m = t.shape[1]; return np.abs(t - o[:, None]).mean(1) - (np.sort(t, 1) * (2 * np.arange(1, m + 1) - m - 1)).sum(1) / m ** 2
acc = np.zeros((3, len(S)))
for _ in range(4000):
    y = rg.normal(size=N); z = rg.normal(size=(N, M)); th = np.quantile(y, .9), np.quantile(rg.normal(size=36), .9), 1.2816
    for i, t in enumerate(th): acc[i] += [cr(np.maximum(s * z, t), np.maximum(y, t)).mean() for s in S]
print("synthetic, tail score relative to s = 1, %; s =", np.round(S, 1))
for n, a in zip(("threshold from scored cases", "from 36 other cases", "true threshold"), acc): print(f"{n:28s}", np.round(100 * (a / a[2] - 1), 2))
src = open(__file__.replace("tail_threshold", "height_spread"), encoding="utf-8").read().replace("__file__.replace(\"height_spread\", \"basemix_stack\")", "__file__.replace('tail_threshold', 'basemix_stack')")
exec(src.split('arms = {"stack + g')[0])
sd, sf = cd.station.to_numpy(), cf.station.to_numpy(); com = np.array([(sf == s).sum() >= 20 for s in sd])
print("cases with >= 20 station cases in 2019-21:", com.sum(), "of", len(sd))
def tail(x, own):
    out = {}
    for nm, f, q in (("spd>q90", np.maximum, .9), ("T>q90", np.maximum, .9), ("T<q10", np.minimum, .1)):
        g_ = (lambda d: np.hypot(d["u"], d["v"])) if nm[0] == "s" else (lambda d: d["T"])
        xx, yy, ref = g_(x), g_(Y), g_(Y) if own else g_(yf); thr = np.full(yy.shape, np.nan)
        for s in np.unique(sd[com]): thr[sd == s] = np.nanquantile(ref[(sd if own else sf) == s], q, 0)
        c = np.stack([cr(f(xx[..., i], thr[:, i:i + 1]), f(yy[:, i], thr[:, i])) for i in range(len(H))], 1)
        for k, j in RE.BAND.items(): out[f"tw {nm} {k}"] = np.where(com, np.nanmean(c[:, j], 1), np.nan)
    return out
st, gi = np.unique(sd, return_inverse=True); R = np.random.default_rng(0).integers(0, len(st), (2000, len(st)))
bs = open(__file__.replace("tail_threshold", "basemix_stack"), encoding="utf-8").read(); exec(bs[bs.index("def ch(a, b)"):bs.index("print(r_")])
al = {"g(uvT) on stack": (wide(X, "uvT"), X), "g(uvT) on all three": (wide(full, "uvT"), full), "all three on stack": (full, X)}
for own in (True, False):
    print(r_, "thresholds from", "scored truth (gate)" if own else "2019-21 truth", *(f"{k:>24s}" for k in al)); T = {k: (tail(a, own), tail(b, own)) for k, (a, b) in al.items()}
    for k in T["all three on stack"][0]:
        if "12-18" in k: print(f"{k:34s}", *(f"{ch(*(q[k] for q in T[a])):>24s}" for a in al), flush=True)
