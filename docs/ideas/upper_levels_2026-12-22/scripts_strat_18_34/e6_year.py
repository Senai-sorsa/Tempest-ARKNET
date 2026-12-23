"""Experiments on the shared (year, regime) error. Uses the left-out-year predictions of the base net (nets.py, folds 0-5: 45 comparison stations 1991-2020, station and year unseen; fold 6: 2021).
A inflate : spread x one factor per variable, height and |lat| band (<15, 15-50, >50 N, >50 S), fitted on the other five blocks.
B recent  : add k x (mean miss of the OTHER comparison stations in the same band over 20 days ending L days before launch); k per variable, height and band from the other blocks (shrunk). L = 1, 10, 30, 90.
C shared  : for a quantity averaged over a month at one station (a campaign mean), members with independent errors against members with a shared part whose variance is the measured between-month part of the misses (other blocks).
RULE: A passes if cov90 is within 0.88-0.92 for u and T at 23-34 km in both the six blocks and 2021 and CRPS is not worse by > 0.2 %. B passes at lag L if CRPS of u 23-34 km is >= 2 % better with the CI (year blocks) clear of 0. C passes if cov90 of the monthly mean goes from < 0.8 to 0.85-0.95."""
from lib import *
S = os.environ["S34"]; B = [np.load(os.path.join(S, f"p_base_{f}.npz")) for f in range(7)]; f6 = np.concatenate([np.full(len(b["i"]), f) for f, b in enumerate(B)]); I = np.concatenate([b["i"] for b in B]); mu = np.concatenate([b["mu"] for b in B]); sd = np.concatenate([b["sd"] for b in B]); k2 = M["grp"][I] == 2; f6, I, mu, sd = f6[k2], I[k2], mu[k2], sd[k2]
Y = xy(I)[1]; r = Y - mu; bad = np.abs(r) > 6 * sd; r[bad] = np.nan; Y[bad] = np.nan; la = M["lat"][I]; bnd = np.where(np.abs(la) < 15, 0, np.where(np.abs(la) <= 50, 1, np.where(la > 50, 2, 3))); BN = ["<15", "15-50", ">50N", ">50S"]; yr = M["yr"][I]; day = M["time"][I].astype("datetime64[D]").astype(int); st = M["st"][I].astype(int); fm = lambda t: f"{t[0]:+5.2f} [{t[1]:+.2f},{t[2]:+.2f}]"
c0 = crps_g(Y, mu, sd); up = {v: np.r_[cols(v, "23-26"), cols(v, "27-30"), cols(v, "32-34")] for v in VARS}; blk = np.where(yr == 2021, 10000 + day // 14, yr); old, new = f6 < 6, f6 == 6
def sc(n, c): [print(f"  {n:10s} {v} 23-34 km: blocks {fm(boot(np.nanmean((c - c0)[q][:, up[v]], 1), blk[q], np.nanmean(c0[q][:, up[v]], 1))) if q is old else ''}{'2021 ' + fm(boot(np.nanmean((c - c0)[q][:, up[v]], 1), blk[q], np.nanmean(c0[q][:, up[v]], 1))) if q is new else ''}", end="\n" if q is new else " | ") for v in VARS for q in (old, new)]
cov = lambda s, m, q, cc: float(np.nanmean(np.where(np.isfinite(r[q][:, cc]), np.abs(((Y - m) / s)[q][:, cc]) < 1.645, np.nan)))
print("A inflation"); sA = sd.copy(); G = np.zeros((7, 4, 42))
for f in range(7):
    for b in range(4): o = old & (f6 != f) & (bnd == b); G[f, b] = np.sqrt(np.nanmean((r[o] / sd[o]) ** 2, 0)); q = (f6 == f) & (bnd == b); sA[q] *= G[f, b]
print("  factor u 20/25/30/34 km by band", {BN[b]: np.round(G[6, b][[1, 6, 11, 13]], 2).tolist() for b in range(4)}, "T", {BN[b]: np.round(G[6, b][[29, 34, 39, 41]], 2).tolist() for b in range(4)}); sc("inflate", crps_g(Y, mu, sA))
for v in VARS: print("  cov90", v, "  ".join(f"{b}: blocks {cov(sd, mu, old, cols(v, b)):.3f}->{cov(sA, mu, old, cols(v, b)):.3f}, 2021 {cov(sd, mu, new, cols(v, b)):.3f}->{cov(sA, mu, new, cols(v, b)):.3f}" for b in BAND))
print("\nB recent misses of other stations")
d0 = day.min(); nd = day.max() - d0 + 1; us, si = np.unique(st, return_inverse=True); sb = np.array([bnd[si == s][0] for s in range(len(us))]); rr = np.nan_to_num(r); ff = np.isfinite(r).astype("f4")
for L in (1, 10, 30, 90):
    a = np.zeros_like(r)
    for b in range(4):
        q = np.flatnonzero(bnd == b); e = np.clip(day[q] - d0 - L + 1, 0, nd); g = np.clip(e - 20, 0, nd)
        for c in np.concatenate([up[v] for v in VARS] + [cols(v, "19-22") for v in VARS]):
            cs = np.r_[0, np.cumsum(np.bincount(day[q] - d0, rr[q, c], nd))]; cn = np.r_[0, np.cumsum(np.bincount(day[q] - d0, ff[q, c], nd))]; s, n = cs[e] - cs[g], cn[e] - cn[g]
            for sx in np.flatnonzero(sb == b):
                w = si[q] == sx; os_ = np.r_[0, np.cumsum(np.bincount(day[q][w] - d0, rr[q, c][w], nd))]; on = np.r_[0, np.cumsum(np.bincount(day[q][w] - d0, ff[q, c][w], nd))]; s[w] -= os_[e[w]] - os_[g[w]]; n[w] -= on[e[w]] - on[g[w]]
            a[q, c] = s / (n + 5)
    m2, s2 = mu.copy(), sd.copy(); K = np.zeros((4, 42))
    for f in range(7):
        for b in range(4):
            o = old & (f6 != f) & (bnd == b); x, y = a[o], r[o]; k = np.nansum(x * y, 0) / (np.nansum(np.where(np.isfinite(y), x**2, 0), 0) * 1.1 + 1e-6); q = (f6 == f) & (bnd == b); m2[q] = mu[q] + k * a[q]; k = np.clip(k, -.5, 1.5); K[b] = k; s2[q] *= np.sqrt(np.nanmean(((y - k * x) / sd[o]) ** 2, 0) / np.nanmean((y / sd[o]) ** 2, 0))
    print(f"  L = {L} d; k for u 26 km by band {np.round(K[:, 7], 2).tolist()}"); sc(f"lag {L}", crps_g(Y, m2, s2)); cB = crps_g(Y, m2, s2)
    print("     u 23-34 by band:", "  ".join(f"{BN[b]} {fm(boot(np.nanmean((cB - c0)[old & (bnd == b)][:, up['u']], 1), blk[old & (bnd == b)], np.nanmean(c0[old & (bnd == b)][:, up['u']], 1)))}" for b in range(4)))
print("\nC monthly mean at one station, >= 15 soundings: cov90 and width of the interval (90 %, m/s or K)")
key = st * 100000 + (yr - 1990) * 100 + M["mo"][I]
for v, h in (("u", 25000), ("u", 30000), ("T", 25000), ("T", 30000)):
    c = VARS.index(v) * E + int(np.flatnonzero(EXT_M == h)[0]); ok = np.isfinite(r[:, c]); u, k = np.unique(key[ok], return_inverse=True); n = np.bincount(k); m = np.bincount(k, r[ok, c]) / n; vi = np.bincount(k, sd[ok, c] ** 2) / n; fo = np.zeros(len(u), int); fo[k] = f6[ok]; bo = np.zeros(len(u), int); bo[k] = bnd[ok]; g = n >= 15
    for nm, q in (("blocks", fo < 6), ("2021", fo == 6)):
        w0 = np.sqrt(vi / n); w1 = np.zeros(len(u))
        for f in range(7):
            for b in range(4): o = g & (fo < 6) & (fo != f) & (bo == b); t2 = max(0, np.mean(m[o] ** 2) - np.mean(vi[o] / n[o])) if o.sum() > 5 else 0; x = (fo == f) & (bo == b); w1[x] = np.sqrt(w0[x] ** 2 + t2)
        q = q & g; print(f"  {v} {h//1000} km {nm}: station-months {q.sum()}  independent {np.mean(np.abs(m[q]) < 1.645*w0[q]):.2f} (width {3.29*w0[q].mean():.1f})  shared {np.mean(np.abs(m[q]) < 1.645*w1[q]):.2f} (width {3.29*w1[q].mean():.1f})")
