"""Follow-ups to stability.py / order_ops.py. DEV 2022-23, %, vs the stack unless said. Usage: extra.py a|b|c
1) re-order: is the p18/p1 gain a spread correction; T-wind member correlation; 0-1 km lapse and a taper; |lat| kernel with a fade at 45-55 deg;
   partial profiles allowed in the fit; most poleward stations. 2) blend: fair CRPS, mean part vs spread part, by year and zone, weight scan (diagnostic only)."""
from common import *
r_ = sys.argv[1]
cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021); cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023)
kd = (pd.read_csv(B + "dev_cases.csv").year <= 2023).to_numpy(); base = {v: np.sort(np.load(B + "i5e_base.npz")[v][kd].astype(float), 1) for v in RE.V}
T, yT = X["T"], Y["T"]; ef = std(xf["T"]); rf = (yf["T"] - xf["T"].mean(1)) / xf["T"].std(1, ddof=1); E = std(T); sd = cd.station.to_numpy(); sf = cf.station.to_numpy(); ch = boots(sd)
la, ld = cf.lat.abs().to_numpy(), cd.lat.abs().to_numpy(); zd = np.digitize(ld, [30, 50]); us = np.unique(sd)
lapse = lambda t, a, b: 100 * ((-1000 * np.diff(t, axis=-1) / np.diff(H))[..., (H[:-1] >= a) & (H[1:] <= b)] > 9.81).mean()
rs = lambda p, o, m: np.sqrt(((p.mean(1) - o)[m] ** 2).mean() / p.var(1, ddof=1)[m].mean())
o18 = lay(yT, 1000, 18000); p0 = lay(T, 1000, 18000); fin = np.isfinite(o18); c0 = cr(p0, o18)
def D(r=rf, f=fit, far=0):
    d = np.zeros_like(T)
    for s in us:
        m = sd == s; w = np.exp(-.5 * ((la - ld[m][0]) / 10) ** 2) * (sf != s); w[w < 1e-3] = 0
        if far: w = w * (la < ld[m][0] - far)
        if (w > 0).sum() > 50: d[m] = E[m] @ f(ef, r, w)
    return d
def show(nm, t):
    p = lay(t, 1000, 18000); c = cr(p, o18); z = [ch(np.where(zd == i, c, np.nan), c0) for i in range(3)]
    print(f"{r_} {nm:40s} p18/p1 {ch(c, c0)} | {z[0]} {z[1]} {z[2]} | rmse/spread {rs(p, o18, fin):.2f} | vario T {ch(RE.vario(t.astype(np.float32), yT.astype(np.float32)), v0)} | >9.81 0-1 km {lapse(t, 0, 1000):.2f} 1-5 {lapse(t, 1000, 5000):.2f}", flush=True); return p
v0 = RE.vario(T.astype(np.float32), yT.astype(np.float32)); ok = np.isfinite(yT).all(1); print("station |lat| max: fit", la.max(), "DEV", ld.max(), "| truth >9.81 0-1 km %.2f, 1-5 %.2f" % (lapse(yT[ok], 0, 1000), lapse(yT[ok], 1000, 5000)))
d = D(); t1 = apply(T, d); p1 = show("kernel 10 deg", t1)
f_ = p1.std(1) / p0.std(1); q = p0.mean(1, keepdims=True) + (p0 - p0.mean(1, keepdims=True)) * f_[:, None]; print("  control, stack p18/p1 only rescaled to the re-ordered spread:", ch(cr(q, o18), c0), "; mean shift of p18/p1 by re-ordering, in spreads:", round(float(((p1.mean(1) - p0.mean(1)) / p0.std(1)).mean()), 3))
fade = np.clip((55 - ld) / 10, 0, 1)[:, None, None]; show("kernel, faded out over 45-55 deg", apply(T, d * fade))
lowt = np.clip((H - 1000) / 1000, 0, 1); show("kernel, no change below 1 km (ramp 1-2 km)", apply(T, d * lowt)); show("kernel, fade + no change below 1 km", apply(T, d * fade * lowt))
nan4 = np.stack([np.where(np.isfinite(rf[:, G[:, i] > 0]).mean(1) >= .8, np.nanmean(rf[:, G[:, i] > 0], 1), np.nan) for i in range(4)], 1); r2 = (nan4 @ np.eye(4)) @ np.linalg.pinv(G); print("  fit cases with partial profiles allowed: %.2f" % np.isfinite(r2).all(1).mean()); show("kernel, partial profiles in the fit", apply(T, D(r2)))
far = ld >= np.quantile(ld, .85); dn = D(far=5); a = cr(lay(apply(T, dn), 1000, 18000), o18); print(f"  most poleward stations (|lat| >= {ld[far].min():.0f}, n {len(set(sd[far]))}), map from stations > 5 deg equatorward:", ch(np.where(far, a, np.nan), c0), "; own-latitude kernel:", ch(np.where(far, cr(p1, o18), np.nan), c0))
j = (H >= 5000) & (H <= 10000); j2 = (H >= 12000) & (H <= 17000); bm = lambda x, m: x[..., m].mean(-1)
for v in "uv":
    for nm, m in (("5-10 km", j), ("12-17 km", j2)):
        r = lambda t: np.corrcoef((std(t)[..., m].mean(-1)).ravel(), (std(X[v])[..., m].mean(-1)).ravel())[0, 1]
        e1, e2 = ((bm(Y[q_], m) - bm(X[q_], m).mean(1)) / bm(X[q_], m).std(1) for q_ in ("T", v)); w = np.isfinite(e1 + e2); print(f"  corr T-{v} {nm}: stack {r(T):+.3f} re-ordered {r(t1):+.3f}, observed error {np.corrcoef(e1[w], e2[w])[0, 1]:+.3f}")
fair = lambda t, o: np.where(np.isfinite(o), np.abs(t - o[:, None]).mean(1) - (np.sort(t, 1) * (2 * np.arange(1, t.shape[1] + 1) - t.shape[1] - 1)[:, None]).sum(1) / t.shape[1] / (t.shape[1] - 1), np.nan)
hb = RE.BAND["12-18 km"]; yr = cd.year.to_numpy(); print("base members", base["T"].shape[1], "stack", T.shape[1])
for v in RE.V:
    x, y = X[v][..., hb], Y[v][:, hb]; b_ = base[v][..., hb]; w = W[hb]; s = lambda t, f=fair: np.nanmean(f(t, y), 1)
    if v == "T": pass
    ar = lambda k: x + k * w * (np.take_along_axis(b_, rk(x), 1) - x); h = ar(.5); mu = x.mean(1, keepdims=True); mean_only = x + .5 * w * (b_.mean(1, keepdims=True) - mu); sp_only = h - h.mean(1, keepdims=True) + mu
    rw = lambda t, o: np.stack([cr(t[..., i], o[:, i]) for i in range(o.shape[1])], 1); f0, r0 = s(x), s(x, rw); fh = s(h)
    print(f"{r_} blend {v} 12-18 km: raw {ch(s(h, rw), r0)} fair {ch(fh, f0)} | mean part {ch(s(mean_only), f0)} spread part {ch(s(sp_only), f0)} | 2022 {ch(np.where(yr == 2022, fh, np.nan), f0)} 2023 {ch(np.where(yr == 2023, fh, np.nan), f0)} | lat", *(ch(np.where(zd == i, fh, np.nan), f0) for i in range(3)))
    print("   weight scan (diagnostic):", *(f"{k:.2f} {ch(s(ar(k)), f0)}" for k in (.25, .5, .75, 1.)), "| spread blend/stack %.3f, mean-noise^2 of base/stack mean if iid: 1/100 vs 1/300" % (h.std(1).mean() / x.std(1).mean()), flush=True)
