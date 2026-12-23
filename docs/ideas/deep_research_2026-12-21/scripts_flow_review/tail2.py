"""Second look at the tail loss (not blind to DEV). tail.py: the loss is gone with thresholds from balloons <= 2018. That may only be because those thresholds are lower. Written before the run:
A. Level matched: use the <= 2018 quantile level (one level per bench) whose exceedance share in the judged balloons is the same as that of the cell's own q90. Loss still there (CI > 0) -> the build is NOT the cause.
B. Perfect-world test: take one shifted member as the truth (so the shift is right by construction), build own q90 thresholds from these truths as the cell does, score shifted against unshifted. If the median change is >= 0 the cell punishes a right shift (build effect).
   If it is clearly below 0 and the real value lies above the 97.5 % point, the loss says something real about the shift in the hot tail.
Usage: python tail2.py <scratch>"""
from flow import *
import earthgram_global as EG
x3f = sel_fields(np.nan_to_num(window(anom(), 5, 9)), FN[:3]); U, _ = eof(x3f, 80); y = target(); M = {}
for k in (20, 80): z = std_(x3f @ U[:, :k]); P, *_ = fit_maps(y, [z]); M[k] = (P, z, pick_strength(P, z)[0])
y = None; LV = np.r_[np.arange(.80, .99, .01)]
def old(ck):
    o = np.full((len(LV), len(ck), len(H)), np.nan)
    for s in np.unique(ck.station):
        t, _, _, _, p = EG.load_station(os.path.join(EG.ROOT, "data", "igra_heights", s + ".npz")); m = np.asarray(t.year <= 2018); t, q = t[m], p["T"][m]; i = (ck.station == s).to_numpy()
        if len(q) >= 200: r = np.random.default_rng(0); j = np.concatenate([r.choice(np.flatnonzero(t.month == u), 300) for u in range(1, 13) if (t.month == u).any()]); o[:, i] = np.nanquantile(q[j], LV, axis=0)[:, None]
    return o
def own(g, n, Y): return np.stack([np.nanquantile(Y[g == i], .9, axis=0) for i in range(n)])[g]
def tw(x, yy, th): return fair(np.maximum(x, th[:, None]), np.where(np.isfinite(th), np.maximum(yy, th), np.nan))
for tag, name in (("dev", STACK % "a"), ("b5", "b5_lr4nf4k_msw3a")):
    c, k_, ck, r, s = cases(tag); Y = truth(tag, k_)["T"]; X = bench(name, c, k_)["T"]; bs = Boot(ck.station); ns = len(bs.u); O_ = old(ck); th = own(bs.g, ns, Y); print(tag, "draw a, T>q90")
    for bn in ("5-12", "12-18"):
        h = BD[bn]; j = np.flatnonzero(h); Yj, ok = Y[:, j], np.isfinite(Y[:, j]) & np.isfinite(O_[0][:, j]); ex = lambda t: (Yj > t)[ok].mean(); sh_ = [ex(o[:, j]) for o in O_]; lv = int(np.argmin(np.abs(np.array(sh_) - ex(th[:, j])))); print(f" {bn}: exceedance own q90 {ex(th[:, j]):.3f}, q90 of <=2018 {sh_[10]:.3f}, matched level {LV[lv]:.2f} -> {sh_[lv]:.3f}")
        for k in (20, 80):
            P, z, st = M[k]; d = (np.float32(st["T", bn]) * shift(P, z, r, s)[:, 2])[:, None, j]; x0 = X[:, :, j]; x1 = x0 + d
            def ch(yy, t): return np.nanmean(tw(x1, yy, t), 1), np.nanmean(tw(x0, yy, t), 1)
            real = bs(*ch(Yj, th[:, j]), False); out = []; rg = np.random.default_rng(5)
            for b in range(60):
                m = rg.integers(0, x1.shape[1], len(x1)); i = np.arange(len(x1)); yy = np.where(np.isfinite(Yj), x1[i, m], np.nan); keep = np.ones(x1.shape[:2], bool); keep[i, m] = False; t = own(bs.g, ns, yy); a0, a1 = (q[keep].reshape(len(x1), -1, len(j)) for q in (x0, x1)); p, q = np.nanmean(tw(a1, yy, t), 1), np.nanmean(tw(a0, yy, t), 1); out.append(100 * (np.nansum(p) / np.nansum(q) - 1))
            print("   eof%d own q90 %+.2f [%+.2f,%+.2f] | matched <=2018 level %s | q90 of <=2018 %s | perfect world: median %+.2f, 95 %% range %+.2f to %+.2f" % (k, *real, bs(*ch(Yj, O_[lv][:, j])), bs(*ch(Yj, O_[10][:, j])), *np.percentile(out, [50, 2.5, 97.5])), flush=True)
