"""Idea 3: no live data. The shared state is DRAWN from the filter's long-run law, one path in time per member, shared by all sites, days and heights. The own noise of a launch
shrinks so that a single launch keeps exactly the same spread. Everything is Gaussian, so scores are closed form (no sampling error).
Tested on judged stations, blocks left out (law fitted on the other blocks): (a) station-month means (8 launches or more), (b) mean and difference of two sites on the same day,
(c) change at one site over 5-15 days. Heights 22, 26, 30 km; u, v, T.
Arms: now (every launch independent), month (one offset per station and month, variance fitted per output on the other blocks: the earlier proposal), state (this idea).
RULE (before the run): PASS = for u and T, station-month 90 % band holds .85-.95 in at least 5 of 6 cells and CRPS at least 5 % better than now with interval below 0,
 AND two-site means better than now, AND no (b), (c) statistic worse than now by more than 0.5 %. It beats "month" only if (b) is better than "month" with interval below 0. KILL = (a) band below .80 in 3 or more cells."""
from s1_kf import *
from collections import defaultdict
i, r, Y, mu, sd, held, src = load_base(); bk = block(M["yr"][i]); j = np.flatnonzero(held); st, dy, yr, mo, la, lo = M["st"][i][j].astype(np.int64), DAY[i][j], M["yr"][i][j], M["mo"][i][j], M["lat"][i][j], M["lon"][i][j]; R_, S_ = (Y - mu)[j], sd[j]; b_ = bk[j]; HT = H_(la, lo)
HK = [3, 7, 11]; OUT = [(v, a * E + h) for a, v in enumerate(VARS) for h in HK]; KM = [22, 26, 30]
gm = np.unique(st * 100000 + yr.astype(int) * 12 + mo, return_inverse=True)[1]; od = np.argsort(gm, kind="stable"); G = np.split(od, np.flatnonzero(np.diff(gm[od])) + 1)
rows = defaultdict(list)      # (stat, out index) -> (error, var now, var month, var state, year)
for f in range(6):
    q = np.load(os.path.join(SS, f"kf_{f}.npz")); V, A2, Q = q["V"], q["A"], q["Q"]; Pi = Q / (1 - A2[:, :, None] * A2[:, None, :]); A = A2 ** (1 / STEP); mv = np.zeros(42); cnt = 0
    num, den = np.zeros(42), np.zeros(42)                      # monthly offset variance (in units of spread^2) from pairs in one station-month, other blocks
    for g in G:
        if b_[g[0]] == f or len(g) < 4: continue
        x = R_[g] / S_[g]; ok = np.isfinite(x); x = np.where(ok, np.clip(x, -6, 6), 0); n = ok.sum(0); num += x.sum(0) ** 2 - (x ** 2).sum(0); den += n * (n - 1)
    mv = np.clip(num / den, 0, 1)
    def cov(a, b, dt, o):          # state covariance of the standardised miss between rows a and b, output o; dt >= 0 days
        return np.einsum("nk,k->n", np.stack([np.einsum("ni,ij,nj->n", HT[a] * A[k] ** dt[:, None], Pi[k], HT[b]) for k in range(K)], 1), V[o] ** 2)
    w = np.flatnonzero(b_ == f); D_ = np.arange(32); hP = {}
    for g in G:
        if b_[g[0]] != f or len(g) < 8: continue
        s = st[g[0]]
        if s not in hP: h = HT[g[0]]; hP[s] = np.stack([(h * A[k] ** D_[:, None]) @ Pi[k] @ h for k in range(K)])       # (K, 32)
        dd = np.abs(dy[g][:, None] - dy[g][None])
        for c, (v, o) in enumerate(OUT):
            ok = np.isfinite(R_[g, o]); n = ok.sum()
            if n < 8: continue
            s_ = S_[g[ok], o]; C = (V[o] ** 2 @ hP[s].reshape(K, -1))[dd[np.ix_(ok, ok)]]; np.fill_diagonal(C, 1); rows["a month mean", c].append((R_[g[ok], o].mean(), (s_ ** 2).sum() / n ** 2, (mv[o] * s_.sum() ** 2 + (1 - mv[o]) * (s_ ** 2).sum()) / n ** 2, s_ @ C @ s_ / n ** 2, yr[g[0]]))
    # (b) same day pairs
    rg = np.random.default_rng(f); u = np.unique(dy[w]); od2 = w[np.argsort(dy[w], kind="stable")]; cut = np.searchsorted(dy[od2], np.r_[u, u[-1] + 1]); pa, pb = [], []
    for t in range(len(u)):
        c = od2[cut[t]:cut[t + 1]]
        if len(c) > 1: x, y = rg.choice(c, 12), rg.choice(c, 12); m = st[x] != st[y]; pa.append(x[m]); pb.append(y[m])
    pa, pb = np.concatenate(pa), np.concatenate(pb); dist = 6371 * np.arccos(np.clip(np.sin(np.radians(la[pa])) * np.sin(np.radians(la[pb])) + np.cos(np.radians(la[pa])) * np.cos(np.radians(la[pb])) * np.cos(np.radians(lo[pa] - lo[pb])), -1, 1)); reg = (np.floor((la[pa] + 90) / 10) == np.floor((la[pb] + 90) / 10)) & (np.floor(lo[pa] / 30) == np.floor(lo[pb] / 30))
    # (c) same site, 5-15 days apart
    k = np.lexsort((dy[w], st[w])); x = w[k]; ca, cb_ = [], []
    for s in range(1, 25): m = (st[x[s:]] == st[x[:-s]]) & (dy[x[s:]] - dy[x[:-s]] >= 5) & (dy[x[s:]] - dy[x[:-s]] <= 15); ca.append(x[s:][m]); cb_.append(x[:-s][m])
    ca, cb_ = np.concatenate(ca), np.concatenate(cb_); z = rg.permutation(len(ca))[:20000]; ca, cb_ = ca[z], cb_[z]; same_m = gm[ca] == gm[cb_]
    for c, (v, o) in enumerate(OUT):
        for nm, x, y, dt, sm, mask in (("b two sites < 2000 km", pa, pb, np.zeros(len(pa)), reg, dist < 2000), ("b two sites > 2000 km, both tropics", pa, pb, np.zeros(len(pa)), reg, (dist >= 2000) & (np.abs(la[pa]) < 15) & (np.abs(la[pb]) < 15)), ("b two sites > 2000 km, rest", pa, pb, np.zeros(len(pa)), reg, (dist >= 2000) & ~((np.abs(la[pa]) < 15) & (np.abs(la[pb]) < 15))), ("c one site 5-15 days", ca, cb_, (dy[ca] - dy[cb_]).astype(float), same_m, np.ones(len(ca), bool))):
            t = mask & np.isfinite(R_[x, o]) & np.isfinite(R_[y, o]); x, y, dt, sm = x[t], y[t], dt[t], sm[t]; sx, sy = S_[x, o], S_[y, o]; p = sx * sy * cov(x, y, dt, o)
            for sg, t2 in ((1, "mean"), (-1, "change" if nm[0] == "c" else "difference")):
                q4 = 1 if sg == -1 else .25; e = (R_[x, o] + sg * R_[y, o]) * np.sqrt(q4); i0 = q4 * (sx ** 2 + sy ** 2); rows[nm + ", " + t2, c].append(np.stack([e, i0, i0 + 2 * q4 * sg * mv[o] * sm * sx * sy, i0 + 2 * q4 * sg * p, yr[x]], 1))
    print("block", f, "month offset share u v T at 22, 26, 30:", np.round(mv[[o for _, o in OUT]], 2), flush=True)
print("\nstatistic, output: 90 % band holds now / month / state | CRPS change against now: month, state | state against month [95 % interval, years]")
for (nm, c) in sorted(rows):
    x = np.concatenate([np.atleast_2d(np.asarray(a)) for a in rows[nm, c]]); e, y = x[:, 0], x[:, 4]; s = [np.sqrt(np.maximum(x[:, k], 1e-6)) for k in (1, 2, 3)]; C = [crps_g(e, 0, a) for a in s]; cv = [np.mean(np.abs(e) < 1.645 * a) for a in s]
    q = [boot(C[1] - C[0], y, C[0]), boot(C[2] - C[0], y, C[0]), boot(C[2] - C[1], y, C[1])]; print(f"{nm:46s} {OUT[c][0]} {KM[c % 3]} n {len(e):6d} | {cv[0]:.2f} {cv[1]:.2f} {cv[2]:.2f} | " + " | ".join("%+.1f [%+.1f, %+.1f]" % a for a in q))
