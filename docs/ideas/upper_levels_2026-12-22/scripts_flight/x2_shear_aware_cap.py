"""s1.206's own lapse limit per member made aware of the member's wind shear. x1: balloons have strong shear where air is stable, members do not, so members have 4-10 times too many layers with bulk Richardson number Ri < .25.
Each member also gets its own lower limit on Ri, one random number for all heights, P(limit < x) = Pb(Ri < x) / Pm(Ri < x), x from .05 to 2, tables per belt and height band, balloons 2010 to the limit year. A lower Ri limit is an upper lapse limit 9.8 - Ri_lim T S^2 / g for that layer; the smaller of the two limits is used in the same fit and hand-back (T only moves, wind untouched).
Usage: <b5|dev> <bank> <work.npz or -> <kNf>. b5 first; dev once, only if b5 passes.
Rule set before the first run: (1) shares Ri < .25 and < 1 in the five bands above 1 km: summed |log ratio| to balloons at least halved, no cell worse; (1b) the steep-layer sum of s1.206 at least halved; (2) the s1.206 score rule: no line worse by > .1 % with range above 0.
First b5 run (limits to 2, no floor): (1) all but one cell, (2) fails badly (T +2.2 %, 99 % change 33 K): a high Ri limit times a very strong shear demands absurd warm layers. One repair, further arguments <top> <q>: Ri limits only up to top (.5), and no layer is asked to be more stable than the balloons' q quantile of that belt and band (.9; variants .75, .5 chosen on b5 only)."""
import sys, os
F_ = os.path.dirname(os.path.abspath(__file__)); sub, bank, work, form = sys.argv[1:5]; TOP, FLOOR = float((sys.argv[5:] or [2])[0]), float((sys.argv[6:] or [1])[0])
s = open(os.path.join(F_, "w4_soft_cap.py"), encoding="utf8").read()
if sub == "b5":
    o = 'exec(a + b.split("for a in arms.split")[0])'; assert o in s
    s = s.replace(o, "exec((a + b.split('for a in arms.split')[0]).replace('np.load(R + \"b5_lr4nf4k_msw3a.npz\")', 'np.load(work)'))")
mark = "j = H >= 300;"; assert s.count(mark) == 1
s = s.replace(mark, '''
def rich(Q):
    Q = Q.astype(float); dz = np.diff(H); S2 = (np.diff(Q[..., 0, :], axis=-1) ** 2 + np.diff(Q[..., 1, :], axis=-1) ** 2) / dz ** 2; T_ = .5 * (Q[..., 2, 1:] + Q[..., 2, :-1])
    return 9.80665 / T_ * (np.diff(Q[..., 2, :], axis=-1) / dz + .0098) / np.maximum(S2, 1e-10), T_ * np.maximum(S2, 1e-10) / 9.80665
RX, TS = rich(X); xr = np.arange(.05, TOP + .01, .05); U2 = rng.random(X.shape[:2]); Lr = np.full(L.shape, 99.)
for l, h in BL:
    m = np.flatnonzero((al >= l) & (al < h)); q = bk & (abs(B["lat"]) >= l) & (abs(B["lat"]) < h); RB_ = rich(B["obs"][q][:, :3])[0]
    for p, r in bnd:
        k = np.flatnonzero((lo >= p) & (lo < r)); Pm = np.array([(RX[m][..., k] < v).mean() for v in xr]); Pb = np.array([np.nanmean(np.where(np.isfinite(RB_[:, k]), RB_[:, k] < v, np.nan)) for v in xr])
        C_ = np.maximum.accumulate(np.minimum(1, Pb / np.maximum(Pm, 1e-6))); lim_ = np.interp(U2[m], np.r_[0, C_] + np.arange(len(xr) + 1) * 1e-9, np.r_[0, xr]); Lr[np.ix_(m, np.arange(X.shape[1]), k)] = np.maximum(9.8 - 1e3 * lim_[..., None] * TS[m][..., k], np.nanquantile(-g(B["obs"][q][:, 2].astype(float))[:, k], 1 - FLOOR))
        print(f"belt {l}-{h} {p}-{r} m: P(Ri limit < .25 / 1)", np.round(np.interp([.25, 1], xr, C_), 2).tolist())
L = np.minimum(L, Lr)
''' + mark)
sys.argv = [sys.argv[0], sub, bank, form]; exec(s)
print("Ri shares per 1000: before, after, balloons"); t0 = t1 = 0; bad = []; RZ, RY = rich(Z)[0], rich(Y[:, :3])[0]
for p, r in bnd:
    k = (lo >= p) & (lo < r)
    for t in (.25, 1.):
        o, w, y_ = (1e3 * np.nanmean(np.where(np.isfinite(Q[..., k]), Q[..., k] < t, np.nan)) for Q in (RX, RZ, RY)); A, D = abs(np.log(o / y_)), abs(np.log(w / y_)); t0 += A; t1 += D; bad += [(p, t)] * int(D > A); print(f"  {p}-{r} m Ri < {t}: {o:.1f} {w:.1f} {y_:.1f}")
print(f"rule 1 (Ri): summed |log ratio| {t0:.2f} -> {t1:.2f}, worse cells {bad}")
