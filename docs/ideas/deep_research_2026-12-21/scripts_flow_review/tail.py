"""Follow-up: the flow shift made 'tw T>q90 5-12 km' worse by 1.9 % on DEV on the full post stack. NOT BLIND: designed after that DEV result was seen. Written before the run:
(1) REAL if the 2019-21 benches also show it (> +0.5 %, CI > 0) and it stays on DEV with thresholds from the station's balloons <= 2018. BUILD EFFECT if it goes away (CI crosses 0) with those thresholds, or with month-wise ones.
    Else UNRESOLVED (a DEV-only loss).
(2) The 80-pattern version (strengths as chosen on 2019-21) on the full post stack, same rule as flow_on_stack.py.
(3) Variants fixed from 2019-21 only: 'guard' = per T layer the strength with the lowest CRPS among those with neither T tail (>q90, <q10) worse on 2019-21, mean of a, b, c; 'T12' = T shift only above 12 km (the coordinator's example, no fit).
Usage: python tail.py <scratch>"""
from flow import *
import earthgram_global as EG
SP = sys.argv[1]; D = "docs/ideas/deep_research_2026-12-21/"; a = anom(); y = target(); W1 = np.nan_to_num(window(a, 5, 9)); x3f = sel_fields(W1, FN[:3]); U, _ = eof(x3f, 80); M = {}
for k in (20, 80): z = std_(x3f @ U[:, :k]); P, *_ = fit_maps(y, [z]); M[k] = (P, z, pick_strength(P, z)[0])
y = None; a = None
def bal(ck):               # thresholds from the station's balloons <= 2018: all months (hi, lo), same month (hi)
    hi, lo, mh = (np.full((len(ck), len(H)), np.nan) for _ in range(3)); mo = pd.to_datetime(ck.time_utc).dt.month.to_numpy()
    for s in np.unique(ck.station):
        t, _, _, _, p = EG.load_station(os.path.join(EG.ROOT, "data", "igra_heights", s + ".npz")); m = np.asarray(t.year <= 2018); t, q = t[m], p["T"][m]; i = (ck.station == s).to_numpy()
        if len(q) < 200: continue
        # each month gets the same weight, as in the balanced cases
        r = np.random.default_rng(0); j = np.concatenate([r.choice(np.flatnonzero(t.month == u), 300) for u in range(1, 13) if (t.month == u).any()]); hi[i], lo[i] = np.nanquantile(q[j], [.9, .1], axis=0)
        for u in np.unique(mo[i]):
            if (t.month == u).sum() >= 20: mh[i & (mo == u)] = np.nanquantile(q[t.month == u], .9, axis=0)
    return hi, lo, mh
def own(ck, Y, qq): return np.stack([np.nanquantile(Y[(ck.station == s).to_numpy()], qq, axis=0) for s in np.unique(ck.station)])[np.unique(ck.station, return_inverse=True)[1]]
def tw(x, yy, th, side): g = np.maximum if side > 0 else np.minimum; return fair(g(x, th[:, None]), np.where(np.isfinite(th), g(yy, th), np.nan))
def bm_(e, h): return np.nanmean(e[:, h], 1)
# ---- 2019-21: size of the tail cells, and the guarded strengths
c5, k5, ck5, r5, s5 = cases("b5"); Y5 = truth("b5", k5)["T"]; X5 = {q: bench(f"b5_lr4nf4k_msw3{q}", c5, k5)["T"] for q in "abc"}; b5s = Boot(ck5.station); th5 = {"T>q90": (own(ck5, Y5, .9), 1), "T<q10": (own(ck5, Y5, .1), -1)}; h5 = bal(ck5)[0]; guard = {}
print("2019-21, raw swap benches, mean of a, b, c: T tail cells, change %")
for k in (20, 80):
    P, z, st = M[k]; sh5 = shift(P, z, r5, s5)[:, 2]; acc = {}
    for g in STR[:-1] if False else STR:
        for q in "abc":
            x = X5[q] + np.float32(g) * sh5[:, None]
            for n, e in {"crps": fair(x, Y5), **{n: tw(x, Y5, *t) for n, t in th5.items()}, "T>q90, thresholds <=2018": tw(x, Y5, h5, 1)}.items(): acc[n, g] = acc.get((n, g), 0) + e / 3
    guard[k] = dict(st)
    for bn, h in BD.items():
        t = {(n, g): np.nansum(bm_(acc[n, g], h)) for n in ("crps", "T>q90", "T<q10") for g in STR}; ok = [g for g in STR if t["T>q90", g] <= t["T>q90", 0] and t["T<q10", g] <= t["T<q10", 0]]; guard[k]["T", bn] = min(ok, key=lambda g: t["crps", g]); g = st["T", bn]
        print(f"  eof{k} T {bn:5s} strength {g} -> guard {guard[k]['T', bn]} | " + " | ".join(f"{n} {b5s(bm_(acc[n, g], h), bm_(acc[n, 0], h))}" for n in ("T>q90", "T>q90, thresholds <=2018", "T<q10")), flush=True)
X5 = acc = None
# ---- DEV on the full post stack
c, kk, ck, r, s = cases("dev"); src = open(D + "scripts_main/full_post_stack.py", encoding="utf-8").read(); hi18, lo18, mh18 = bal(ck); bs, bmo = Boot(ck.station), Boot(pd.to_datetime(ck.time_utc).dt.strftime("%Y-%m")); mon_ = pd.to_datetime(ck.time_utc).dt.month.to_numpy(); la = ck.lat.to_numpy(); smr = np.where(la >= 0, np.isin(mon_, [5, 6, 7, 8, 9]), np.isin(mon_, [11, 12, 1, 2, 3])); h = BD["5-12"]; keep = {}
SH = {k: shift(M[k][0], M[k][1], r, s) for k in (20, 80)}; A = {}
for k in (20, 80):
    st = M[k][2]; A[f"eof{k}"] = (k, st); A[f"eof{k} guard"] = (k, guard[k]); A[f"eof{k} T12"] = (k, {**st, ("T", "1-5"): 0, ("T", "5-12"): 0})
for q in "abc":
    sys.argv = ["x", q]; n = {"__file__": os.path.abspath(D + "scripts_main/full_post_stack.py"), "__name__": "part"}; exec(src.split("S = {k: sc(x)")[0], n); exec("def g(" + src.split("def g(")[1].split("print(r_, \"cases\"")[0], n) if False else None
    f3, cap, sc, Y = n["x3"], n["cap"], n["sc"], n["Y"]; assert (n["cd"].case.astype(str).to_numpy() == ck.case.astype(str).to_numpy()).all(); full = n["x4"]; S0 = sc(full); f = Boot(ck.station); T = {"full": full["T"]}; S = {}
    def steep(t, a_, b_, lim): j = np.flatnonzero((H >= a_) & (H <= b_)); g_ = -1000 * np.diff(t[..., j], axis=-1) / np.diff(H[j]); g_ = g_[np.isfinite(g_)]; return 100 * (g_ > lim + .01).mean()
    lim_ = ((500, 1000, 10.5), (1000, 5000, 9.8), (5000, 12000, 9.8)); q0 = [steep(full["T"], *l) for l in lim_]
    for nm, (k, st) in A.items():
        x = {v: f3[v] + (prof(st, v) * SH[k][:, vi])[:, None] for vi, v in enumerate("uvT")}; x["T"] = cap(x["T"]); S[nm] = sc(x); T[nm] = x["T"]; o = {m: f(S[nm][m], S0[m], False) for m in S0 if np.isfinite(S0[m]).any()}
        bad = ["%s %+.2f [%+.2f,%+.2f]" % (m, *v) for m, v in o.items() if v[0] > .5 and v[1] > 0]; good = [o["crps " + m + " km"][2] < 0 for m in ("u 5-12", "u 12-18", "T 12-18")]; st_ok = all(steep(x["T"], *l) <= b + .2 for l, b in zip(lim_, q0)); F_ = lambda m: "%+.2f [%+.2f,%+.2f]" % o[m]
        print(f"{q} {nm:12s} {'PASS' if not bad and all(good) and st_ok else 'FAIL'} | u5-12 {F_('crps u 5-12 km')} u12-18 {F_('crps u 12-18 km')} v12-18 {F_('crps v 12-18 km')} T5-12 {F_('crps T 5-12 km')} T12-18 {F_('crps T 12-18 km')} | T>q90 1-5 {F_('tw T>q90 1-5 km')} 5-12 {F_('tw T>q90 5-12 km')} | T<q10 5-12 {F_('tw T<q10 5-12 km')} | spd>q90 5-12 {F_('tw spd>q90 5-12 km')} | worse {bad}", flush=True)
    for m in ("crps u 5-12 km", "crps u 12-18 km", "crps v 12-18 km", "crps T 5-12 km", "crps T 12-18 km", "tw T>q90 5-12 km"): print(f"{q}   eof80 vs eof20 {m:18s} {f(S['eof80'][m], S['eof20'][m])}")
    if q == "a": keep = T; YT = Y["T"]
# ---- where the loss sits, draw a
print("\nT>q90 5-12 km, draw a, change % against the full stack [station blocks]")
TH = {"own q90 (the cell)": own(ck, YT, .9), "own q80": own(ck, YT, .8), "own q95": own(ck, YT, .95), "station balloons <=2018 q90": hi18, "same month, balloons <=2018 q90": mh18}
for nm in ("eof20", "eof80"):
    for t, th in TH.items():
        E1, E0 = bm_(tw(keep[nm], YT, th, 1), h), bm_(tw(keep["full"], YT, th, 1), h); print(f"  {nm} {t:32s} {bs(E1, E0)} | month blocks {bmo(E1, E0)}")
        if t.startswith("own q90"): C1, C0 = E1, E0
    hot = np.nanmean((YT > TH["own q90 (the cell)"])[:, h], 1) > .25
    def ln(t, m): print("     %-22s n %4d share of cell %.2f  %s" % (t, m.sum(), np.nansum(C0[m]) / np.nansum(C0), Boot(ck.station[m])(C1[m], C0[m])))
    for t, m in {"2022": ck.year.to_numpy() == 2022, "2023": ck.year.to_numpy() == 2023, "warm half-year": smr, "cold half-year": ~smr, "|lat| < 25": abs(la) < 25, "25-50": (abs(la) >= 25) & (abs(la) < 50), ">= 50": abs(la) >= 50, "balloon in the hot tail": hot, "balloon not in it": ~hot}.items(): ln(t, m)
    dl = C1 - C0; u, g_ = np.unique(ck.station, return_inverse=True); q_ = np.bincount(g_, np.nan_to_num(dl)); jk = [100 * np.nansum(dl[g_ != i]) / np.nansum(C0[g_ != i]) for i in range(len(u))]; print("     stations worse %d of %d; leave one station out %+.2f to %+.2f; effective cases %.0f" % ((q_ > 0).sum(), len(u), min(jk), max(jk), np.nansum(C0) ** 2 / np.nansum(C0 ** 2)))
    k = int(nm[3:]); d_ = SH[k][:, 2] * prof(A[nm][1], "T"); er = YT - keep["full"].mean(1); print("     hot-tail cases: balloon - mean %+.2f K, shift %+.2f K; warm half, not hot: %+.2f K, shift %+.2f K" % (np.nanmean(er[hot][:, h]), d_[hot][:, h].mean(), np.nanmean(er[smr & ~hot][:, h]), d_[smr & ~hot][:, h].mean()))
