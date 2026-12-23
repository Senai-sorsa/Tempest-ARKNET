"""Result 1, parts a, b, d. DEV strengths are frozen (own 2019-21 choice). Written before the run:
REFUTED if (i) scores change when days t-4..t are corrupted, or (ii) the own rebuild loses the gain (none of u 5-12, u 12-18, T 12-18 has CI < 0), or (iii) the true scores do not beat at least 95 % of
the null shifts (same calendar day of other years) in u 5-12, or (iv) a map with only slow drivers + season gives >= 70 % of the gain. WEAKENED if one of these is borderline.
Usage: python audit.py <scratch>"""
from flow import *
a = anom(); x3 = sel_fields(a, FN[:3]); s5 = window(x3, 5, 9); U, ev = eof(s5, 20); sc = std_(s5 @ U); print("20 patterns hold %.2f" % ev[:20].sum())
# (i) timing
t = int(np.flatnonzero(DAY == "2022-07-15")[0]); b = x3.copy(); b[t - 4:t + 4] = 1e3; b2 = x3.copy(); b2[t - 5] = 1e3
print("score input change when t-4..t+3 is corrupted: %g; when only t-5 is: %g" % (abs(window(b, 5, 9)[t] - s5[t]).max(), abs(window(b2, 5, 9)[t] - s5[t]).max()))
z = np.load(sys.argv[1] + "/env/sums.npz"); old = z["X"][:, z["ix_P5"][::3]]; m = np.arange(N) > 10; C = np.linalg.lstsq(sc[m], old[m], rcond=None)[0]; print("cached scores explained by the own scores: R2 %.4f" % (1 - ((old[m] - sc[m] @ C) ** 2).sum() / (old[m] ** 2).sum()))
c, k, ck, r, s = cases("dev"); print("newest ERA5 hour used, hours before the balloon: min %.0f median %.0f" % tuple(np.percentile([(pd.Timestamp(q).tz_localize(None) - T[i - 5]).total_seconds() / 3600 for q, i in zip(ck.time_utc, r)], [0, 50])))
y = target(); P, _, E1, L = fit_maps(y, [sc]); _, SL, E0, _ = fit_maps(y, []); print("penalty per field", L)
Ds = np.arange(NP) < NS
print("ERA5 2019-21 squared error %, stations | random points")
for vi, v in enumerate("uvT"):
    o = []
    for n, l in LYR.items(): f_ = [vi * 7 + i for i in l]; o.append("%s %+.2f | %+.2f" % (n, *(100 * (E1[f_][:, q].sum() / E0[f_][:, q].sum() - 1) for q in (Ds, ~Ds))))
    print("  ", v, " ; ".join(o))
st, g5 = pick_strength(P, sc); stS, g5S = pick_strength(SL, SLOW); print("strength P", st, "\nstrength slow-driver map", stS, flush=True)
X = {q: bench(STACK % q, c, k) for q in "abc"}; Y = truth("dev", k); bs, bm = Boot(ck.station), Boot(pd.to_datetime(ck.time_utc).dt.strftime("%Y-%m")); sh = shift(P, sc, r, s); shS = shift(SL, SLOW, r, s)
# (b) part of the scores that the net's inputs explain (linear, season-varying, fit <= 2018)
Q = np.concatenate([np.ones((N, 1)), sx(SLOW), sx(IDX)], 1); f = FIT & (np.arange(N) > 15)
def fitQ(q): return q @ np.linalg.lstsq(q[f], sc[f], rcond=None)[0]
def r2(p, m): return 1 - ((sc - p)[m] ** 2).sum() / (sc[m] ** 2).sum()
part = fitQ(Q); print("share of score variance explained by all net indices x season: <=2018 %.3f, 2022-23 %.3f; alone:" % (r2(part, f), r2(part, yr >= 2022)))
for n, g in GRP.items(): q = np.concatenate([np.ones((N, 1)), sx(std_(np.stack(g, 1)))], 1); print("   %-16s %.3f" % (n, r2(fitQ(q), f)))
shR, shI = shift(P, sc - part, r, s), shift(P, part, r, s)
arms = {"full": (sh, st), "part outside the net's indices": (shR, st), "part inside them": (shI, st), "slow drivers only map": (shS, stS), "slow map at P strength": (shS, st)}
print("\nDEV CRPS %, mean of a, b, c; station blocks (full: also month blocks)")
for vi, v in enumerate("uvT"):
    base = sum(fair(X[q][v], Y[v]) for q in "abc") / 3
    ee = {n: sum(fair(X[q][v] + (prof(t_, v) * h_[:, vi])[:, None], Y[v]) for q in "abc") / 3 for n, (h_, t_) in arms.items()}
    for bn, h in BD.items():
        B0 = np.nanmean(base[:, h], 1); print(f" {v} {bn:5s} str {st[v, bn]} month {bm(np.nanmean(ee['full'][:, h], 1), B0)} || " + " | ".join(f"{n} {bs(np.nanmean(e[:, h], 1), B0)}" for n, e in ee.items()), flush=True)
print("\nslope of (balloon - ensemble mean) on the shift [station blocks], DEV; 1 = map right as it stands, 0 = no information")
for vi, v in enumerate("uvT"):
    er = Y[v] - X["a"][v].mean(1); o = []
    for bn, h in BD.items():
        A, C = np.nansum((er * sh[:, vi])[:, h], 1), np.nansum(np.where(np.isfinite(er), sh[:, vi] ** 2, 0)[:, h], 1); A, C = np.bincount(bs.g, A), np.bincount(bs.g, C); o.append("%s %+.2f [%+.2f,%+.2f]" % (bn, A.sum() / C.sum(), *np.percentile(A[bs.R].sum(1) / C[bs.R].sum(1), [2.5, 97.5])))
    print(" ", v, " | ".join(o))
print("\nnull: scores moved by whole years, draw a. true gain | null mean, best | share of nulls at least as good"); nul = {}; B0 = {v: fair(X["a"][v], Y[v]) for v in "uvT"}
for o in [0] + [q for q in range(-30, 2) if q != 0]:
    i = r + int(round(o * 365.25)); ok = (i >= 15) & (i < N); h0 = shift(P, sc, np.clip(i, 0, N - 1), s)
    for vi, v in enumerate("uvT"):
        e = fair(X["a"][v] + (prof(st, v) * h0[:, vi])[:, None], Y[v])
        for bn, h in BD.items(): p, q = np.nanmean(e[ok][:, h], 1), np.nanmean(B0[v][ok][:, h], 1); nul.setdefault((v, bn), []).append(100 * (np.nansum(p) / np.nansum(q) - 1))
for kk, g in nul.items(): n = np.array(g[1:]); print("  %s %-5s %+.2f | %+.2f, %+.2f | %.3f (n=%d)" % (*kk, g[0], n.mean(), n.min(), (n <= g[0]).mean(), len(n)))
print("\nspeed CRPS, threshold-weighted above each station's q90, and 90 % coverage, mean of a, b, c"); spY = np.hypot(Y["u"], Y["v"]); thr = np.stack([np.nanquantile(spY[bs.g == i], .9, axis=0) for i in range(len(bs.u))])[bs.g]
R_ = {}
for q in "abc":
    for n, on in (("base", 0), ("shift", 1)):
        x = {v: X[q][v] + on * (prof(st, v) * sh[:, vi])[:, None] for vi, v in enumerate("uvT")}; sp = np.hypot(x["u"], x["v"])
        for nm, e in (("speed", fair(sp, spY)), ("tail", fair(np.maximum(sp, thr[:, None]), np.maximum(spY, thr)))): R_[nm, n] = R_.get((nm, n), 0) + e / 3
        for v, (xx, yy) in {**{v: (x[v], Y[v]) for v in "uvT"}, "spd": (sp, spY)}.items():
            lo, hi = np.percentile(xx, [5, 95], axis=1); R_["cov " + v, n] = R_.get(("cov " + v, n), 0) + np.where(np.isfinite(yy), (yy >= lo) & (yy <= hi), np.nan) / 3
for bn, h in BD.items(): print("  %-5s speed %s | tail %s | cov " % (bn, *(bs(np.nanmean(R_[m_, "shift"][:, h], 1), np.nanmean(R_[m_, "base"][:, h], 1)) for m_ in ("speed", "tail"))) + " ".join("%s %.3f->%.3f" % (v, np.nanmean(R_["cov " + v, "base"][:, h]), np.nanmean(R_["cov " + v, "shift"][:, h])) for v in ("u", "v", "T", "spd")))
