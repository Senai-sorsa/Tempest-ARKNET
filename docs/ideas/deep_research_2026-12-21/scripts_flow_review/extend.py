"""Result 1, part c. RULE, written before the run.
Choice: patterns and maps from <= 2018, penalty and variant from ERA5 2019-21 only. The variant with the lowest mean error ratio (against the map without lagged scores) over u and T, layers 400-200 and 100 hPa, all 544 points, is chosen.
Strengths per cell from the 2019-21 b5 benches. Then ONE look at DEV with that variant only. PASS: at least 0.3 % better than the 20-pattern version in u 5-12 or T 12-18, station-block interval below 0.
Usage: python extend.py <scratch>"""
from flow import *
a = anom(); y = target(); ff = np.flatnonzero(FIT); g0 = np.arange(N) > 25
W1 = window(a, 5, 9); W2 = window(a, 10, 19); three = FN[:3]
def ps(w_, names, k): x = sel_fields(w_, names); return std_(np.nan_to_num(x) @ eof(x, k)[0])
_, _, E0, _ = fit_maps(y, [])
# target for the supervised patterns: all fields and points, <= 2018, year/day cycle and slow drivers removed, unit variance
base = np.concatenate([cyc, sx(SLOW)], 1).astype(np.float32); f = ff[ff > 25]; yy = y[f] - base[f] @ np.linalg.lstsq(base[f], y[f], rcond=None)[0]; yy /= yy.std(0)
def rrr(pool, k, lam=3000.):     # reduced-rank regression with season: left singular vectors of the ridge slopes of a wide pool of scores
    X = sx(pool)[f].astype(np.float32); G = X.T.astype(float) @ X; b = np.linalg.solve(G + lam * np.eye(len(G)), (X.T @ yy).astype(float)); b = b.reshape(pool.shape[1], -1); e, U = np.linalg.eigh(b @ b.T); return std_(pool @ U[:, ::-1][:, :k])
p3, p5 = ps(W1, three, 100), ps(W1, FN, 100); q5 = ps(W2, FN, 100)
V = {"eof10": [ps(W1, three, 10)], "eof20": [ps(W1, three, 20)], "eof40": [ps(W1, three, 40)], "eof80": [ps(W1, three, 80)], "eof20 +T850": [ps(W1, three + ["T850"], 20)], "eof20 +z200": [ps(W1, three + ["z200"], 20)], "eof40 5 fields": [ps(W1, FN, 40)],
     "eof20 two windows": [ps(W1, three, 20), ps(W2, three, 20)], "rrr10": [rrr(p3, 10)], "rrr20": [rrr(p3, 20)], "rrr40": [rrr(p3, 40)], "rrr20 5 fields": [rrr(p5, 20)], "rrr40 5 fields": [rrr(p5, 40)], "rrr20 5 fields two windows": [rrr(np.concatenate([p5, q5], 1), 20)], "rrr40 5 fields two windows": [rrr(np.concatenate([p5, q5], 1), 40)]}
yy = None; R = {}
print("ERA5 2019-21 squared error %, all points: u 850-500, 400-200, 100 | v | T | mean of the four rule cells")
for n, bl in V.items():
    P, _, E, L = fit_maps(y, bl); d = {(v, l): 100 * (E[[vi * 7 + i for i in q]].sum() / E0[[vi * 7 + i for i in q]].sum() - 1) for vi, v in enumerate("uvT") for l, q in LYR.items()}; m = np.mean([d[v, l] for v in "uT" for l in ("400-200", "100")]); R[n] = (m, P)
    print("  %-28s" % n, " | ".join(" ".join("%+.2f" % d[v, l] for l in LYR) for v in "uvT"), "| %+.3f" % m, flush=True)
ch = min(R, key=lambda n: R[n][0]); print("CHOSEN:", ch)
def allsc(n): return np.concatenate(V[n], 1)
def slopes(n): return R[n][1]        # columns run score x season, block after block, as sx() of the joined scores
st, g = pick_strength(slopes(ch), allsc(ch)); s0, g_0 = pick_strength(slopes("eof20"), allsc("eof20")); print("b5 gain %, chosen | eof20 (in sample for the strength)"); [print("  ", *kk, "str %.2f %+.2f | str %.2f %+.2f" % (st[kk], g[kk], s0[kk], g_0[kk])) for kk in st]
if ch == "eof20": raise SystemExit("the claim's own version is chosen: no DEV look")
c, k, ck, r, s = cases("dev"); Y = truth("dev", k); bs, bm = Boot(ck.station), Boot(pd.to_datetime(ck.time_utc).dt.strftime("%Y-%m")); hN, hO = shift(slopes(ch), allsc(ch), r, s), shift(slopes("eof20"), allsc("eof20"), r, s); e = {}
for q in "abc":
    x = bench(STACK % q, c, k)
    for vi, v in enumerate("uvT"):
        for n, h_ in (("none", 0 * hO[:, vi]), ("eof20", prof(s0, v) * hO[:, vi]), ("new", prof(st, v) * hN[:, vi])): e[v, n] = e.get((v, n), 0) + fair(x[v] + h_[:, None], Y[v]) / 3
print("\nDEV, mean of a, b, c: new vs none | eof20 vs none | new vs eof20 [station] | [month]")
for v in "uvT":
    for bn, h in BD.items(): A, B_, C = (np.nanmean(e[v, n][:, h], 1) for n in ("new", "eof20", "none")); print(f"  {v} {bn:5s} {bs(A, C)} | {bs(B_, C)} | {bs(A, B_)} | {bm(A, B_)}")
