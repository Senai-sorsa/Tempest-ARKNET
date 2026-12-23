"""Part 2, I-K: repair the ensemble MEAN (errors-in-variables with ensemble mean and deviation kept apart). Deviations of the members are untouched.
TOP = shift all members' 16/17/18 km values by (a-1) x (ensemble mean - station climatology <= 2018), a per variable x |lat| band, then today's extension. OUT = the same regression per height applied to the finished chain at 19-34 km (no change at the top).
OUT0 = OUT plus an offset. a > 1 stretches, a < 1 shrinks; cases without station climatology stay as they are.
Fit: 2019-21 cases (b5), 5 station folds, each case scored with coefficients from other stations. DEV 2022-23 uses all of b5 and is a look only.
BLEND = chain mean moved a fraction w towards the mean of my net without any 16-18 km input but with day-of indices (net_NV), w per variable x band x height fitted the same way.
Note: the climatology is the scored station's own <= 2018 balloons; elsewhere a gridded climatology would be needed. (First run used the wrong station set and changed nothing: 0 % of cases had a climatology.)
PASS on b5: CRPS 19-30 km pooled or in one band (u or T) at least 5 % better than today's chain, station CI < 0, nothing else worse by > 1 % with CI > 0. Also printed: ln p step 10 -> 30 km for TOP."""
from nets import *; from stack import ship
F = big("fit", True); A5 = {}; S = {}
def prep(nm):
    c, XX, tp, ot, oe, B = cases(nm, "a"); n = len(c); cl = clim_cols(c, F, win=45)[:, :, :3]; cm = np.where(np.isfinite(cl).sum(1) >= 20, np.nanmean(cl, 1), np.nan)
    return dict(c=c, tp=np.stack([tp[v] for v in VARS], 2), O=B[:, :3], cm=cm, n=n, lb=lat_band(c.lat), st=c.station.to_numpy())
def chain(d, top, g):
    c, n = d["c"], d["n"]; r = lambda x: np.repeat(np.asarray(x), 100)
    x = features(r(c.lat).astype(float), r(c.lon).astype(float), r(c.t), r(c.elev_), {v: top[:, :, i].reshape(n * 100, 3).astype(float) for i, v in enumerate(VARS)}, SE.qbo_at(TAB, r(c.t)))
    mu, sd = ship(x); return (mu + sd * g).reshape(n, 100, 3, E) + top[:, :, :, 2:3]
def slope(m, o, k, icpt=False):
    q = k & np.isfinite(m) & np.isfinite(o)
    if q.sum() < 40: return 1., 0.
    x, y = m[q], o[q]
    if icpt: a = np.cov(x, y)[0, 1] / x.var(ddof=1); return a, y.mean() - a * x.mean()
    return (x @ y) / (x @ x), 0.
def shift(fit, d, tr, ic):
    """fit, d: dicts with m (n,3,h), o, lb; tr: rows of fit used -> shift for d"""
    s = np.zeros(d["m"].shape); co = np.ones(d["m"].shape[1:] + (3,))
    for b in range(3):
        for i in range(3):
            for h in range(s.shape[2]): a, k = slope(fit["m"][:, i, h], fit["o"][:, i, h], tr & (fit["lb"] == b), ic); co[i, h, b] = a; w = d["lb"] == b; s[w, i, h] = np.nan_to_num((a - 1) * d["m"][w, i, h] + k)
    return s, co
out = {}
for nm in ("b5", "dev"):
    d = prep(nm); g = np.random.default_rng(11).standard_normal((d["n"] * 100, 42)) @ EXT.L.T; base = chain(d, d["tp"], g); us = np.unique(d["st"]); f = np.random.default_rng(3).permutation(len(us))[np.searchsorted(us, d["st"])] % 5
    T = dict(m=d["tp"].mean(1) - d["cm"][:, :, 6:9], o=d["O"][:, :, 6:9] - d["cm"][:, :, 6:9], lb=d["lb"]); U = dict(m=base.mean(1) - d["cm"][:, :, 9:], o=d["O"][:, :, 9:] - d["cm"][:, :, 9:], lb=d["lb"])
    if nm == "b5": A5 = dict(T=T, U=U)
    def go(X, key, ic):
        if nm == "dev": return shift(A5[key], X, np.ones(len(A5[key]["m"]), bool), ic)
        s = np.zeros(X["m"].shape)
        for k in range(5): q = f == k; s[q] = shift(X, X, ~q, ic)[0][q]
        return s, shift(X, X, np.ones(len(f), bool), ic)[1]
    sT, cT = go(T, "T", False); sU, cU = go(U, "U", False); s0, _ = go(U, "U", True)
    V = {"TOP": chain(d, d["tp"] + sT[:, None], g), "TOP_half": chain(d, d["tp"] + sT[:, None] / 2, g), "OUT": base + sU[:, None], "OUT0": base + s0[:, None]}; dn = np.load(f"{CACHE}/net_NV_0.npz")[f"{nm}_a_mu"].mean(1) - base.mean(1); W_ = dict(m=dn, o=d["O"][:, :, 9:] - base.mean(1), lb=d["lb"])
    if nm == "b5": A5["W"] = W_
    sW, cW = go(W_, "W", False); V["BLEND"] = base + (sW + dn)[:, None]
    print(f"\n=== {nm} a, {d['n']} cases; with climatology {np.isfinite(T['m']).all((1, 2)).mean():.0%}")
    if nm == "b5":
        for i, v in enumerate(VARS): print(" slope a", v, "at 16/17/18:", " | ".join(BN[b] + " " + " ".join(f"{x:.2f}" for x in cT[i, :, b]) for b in range(3)), " at 19/22/26/30:", " | ".join(BN[b] + " " + " ".join(f"{cU[i, j, b]:.2f}" for j in (0, 3, 7, 11)) for b in range(3)))
    if nm == "b5": print(" blend weight 19/22/26/30:", " | ".join(v + " " + BN[b] + " " + " ".join(f"{cW[i, j, b]:.2f}" for j in (0, 3, 7, 11)) for i, v in enumerate(VARS) for b in range(3)))
    O = d["O"][:, :, 9:]; C0 = np.stack([cr(base[:, :, i], O[:, i]) for i in range(3)], 1)
    for k, A in V.items():
        C1 = np.stack([cr(A[:, :, i], O[:, i]) for i in range(3)], 1); print("--", k)
        for b in (0, 1, 2, 3):
            m = d["lb"] == b if b < 3 else d["lb"] >= 0; ch = boots(d["st"][m]); print(f" {(*BN, 'all')[b]:6s}", "  ".join(v + " 19-30 " + ch(np.nanmean(C1[m][:, i, :12], 1), np.nanmean(C0[m][:, i, :12], 1)) + " 19-22 " + ch(np.nanmean(C1[m][:, i, :4], 1), np.nanmean(C0[m][:, i, :4], 1)) for i, v in enumerate(VARS)))
