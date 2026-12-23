"""Three short checks. (1) Issue 1 again with member seeds a, b, c (b5): CRPS change with the real balloon top instead of the chain. (2) The same split by QBO phase at 50 hPa (seed a, tropics and poles), b5 and DEV look.
(3) Pressure anchored at the top: chain ln p step 10 -> 30 km moved by w x (station climatology mean <= 2018 - chain mean), w per |lat| band, 5 station folds on b5, DEV look. PASS for (3): CRPS of that step >= 5 % lower on b5 pooled or in a band, CI < 0, no band worse by > 1 % with CI > 0."""
from co import *
F = big("fit", True); G = 9.80665
def th(T):
    o = np.zeros(T.shape[:-1])
    for j in range(1, 21): o = o - G * (6371 / (6371 + (Z[j] + Z[j - 1]) / 2)) ** 2 * 1000 / 287.05 * .5 * (1 / (T[..., j] + 273.15) + 1 / (T[..., j - 1] + 273.15))
    return 100 * o
W = {}
for nm, s in (("b5", "a"), ("b5", "b"), ("b5", "c"), ("dev", "a")):
    c, X, tp, ot, oe, B = cases(nm, s); lb = lat_band(c.lat); st = c.station.to_numpy(); ch_ = ext(c, tp, 11); re_ = ext(c, {k: np.repeat(ot[k][:, None], 100, 1) for k in VARS}, 11)
    A = {k: cr(ch_[k], oe[k]) for k in VARS}; R = {k: cr(re_[k], oe[k]) for k in VARS}; q5 = SE.qbo_at(TAB, c.t); q5 = np.asarray(q5)[:, -1]; print(f"\n=== {nm} {s}; qbo50 range {q5.min():.1f} {q5.max():.1f}")
    gs = {"all": lb >= 0, "50-90": lb == 2}
    if s == "a": gs |= {f"{BN[b]} QBO50 {n}": (lb == b) & m for b in (0, 2) for n, m in (("east", q5 < 0), ("west", q5 >= 0))}
    for g, m in gs.items(): f = boots(st[m]); print(f"{g:18s} n {m.sum():4d} st {len(np.unique(st[m]))} " + " | ".join(k + " " + " ".join(f"{n}:{f(np.nanmean(R[k][m][:, w], 1), np.nanmean(A[k][m][:, w], 1))}" for n, w in (("19-22", slice(0, 4)), ("23-26", slice(4, 8)), ("27-30", slice(8, 12)))) for k in VARS))
    if s != "a": continue
    iz = [int(np.flatnonzero(H == z * 1000)[0]) for z in range(10, 19)]; T = np.concatenate([X["T"][:, :, iz], ch_["T"]], 2)[:, :, :21]; X = None; off = 273.15 if np.nanmean(T) > 100 else 0.; L = th(T - off); o = 100 * (B[:, 3, 20] - B[:, 3, 0]); cl = clim_cols(c, F, win=45); cm = np.nanmean(100 * (cl[:, :, 3, 20] - cl[:, :, 3, 0]), 1); cl = None
    x, y = cm - L.mean(1), o - L.mean(1); us = np.unique(st); fo = np.random.default_rng(3).permutation(len(us))[np.searchsorted(us, st)] % 5; sh = np.zeros(len(c)); ok = np.isfinite(x) & np.isfinite(y)
    for b in range(3):
        if nm == "b5":
            W[b] = (x[ok & (lb == b)] @ y[ok & (lb == b)]) / (x[ok & (lb == b)] @ x[ok & (lb == b)])
            for k in range(5): t = ok & (lb == b) & (fo != k); sh[(lb == b) & (fo == k)] = (x[t] @ y[t]) / (x[t] @ x[t]) * np.nan_to_num(x[(lb == b) & (fo == k)])
        else: sh[lb == b] = W[b] * np.nan_to_num(x[lb == b])
    c0, c1 = cr(L[:, :, None], o[:, None])[:, 0], cr((L + sh[:, None])[:, :, None], o[:, None])[:, 0]; print("ln p anchor: weights", {BN[b]: round(float(W[b]), 2) for b in W}, " ".join(f"{(*BN, 'all')[b]}: {boots(st[m])(c1[m], c0[m])}" for b in range(4) for m in [lb == b if b < 3 else lb >= 0]))
