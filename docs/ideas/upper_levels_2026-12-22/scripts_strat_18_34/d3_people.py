"""Part 1: year, station, burst height, day against night, neighbours, density. Shipped net strat_v2_fit2021. <= 2021 only.
Flag rule: year or station bias > 1.5 m/s or 0.8 K; burst or day/night contrast > 0.5 K or 1 m/s with CI clear of 0; neighbour correlation of errors > 0.3 where members are independent; density cov90 outside 0.85-0.95."""
from lib import *
P = lambda t: f"{t[0]:+.2f} [{t[1]:+.2f},{t[2]:+.2f}]"
i = np.flatnonzero((M["grp"] >= 1) & (M["yr"] <= 2021)); X, Y = xy(i); mu, sd = EXT.predict(X)
r = Y - mu; z = r / sd; yr, st, g, la = M["yr"][i], M["st"][i], M["grp"][i], M["lat"][i]
print("YEAR bias of u, m/s (comparison stations; balloon minus model), 27-30 km: all | tropics | N >50 | S <-40;  T 27-30 all")
def b(q, v): return np.nanmean(r[q][:, cols(v, "27-30")]) if q.sum() > 60 else np.nan
yy = []
for y in range(1991, 2022):
    q = (g == 2) & (yr == y); a = [b(q, "u"), b(q & (np.abs(la) < 15), "u"), b(q & (la > 50), "u"), b(q & (la < -40), "u"), b(q, "T")]; yy.append(a); print(y, " ".join(f"{x:+6.2f}" for x in a))
yy = np.array(yy); print("sd over years", np.round(np.nanstd(yy, 0), 2), "| without 2021", np.round(np.nanstd(yy[:-1], 0), 2))
print("\nSTATIONS (comparison, 1991-2021): number with |bias| over the flag")
for v, f in (("u", 1.5), ("v", 1.5), ("T", .8)):
    for bd in BAND:
        k = []
        for s in np.unique(st[g == 2]):
            x = r[(st == s) & (g == 2)][:, cols(v, bd)]
            if np.isfinite(x).any(1).sum() > 200: k.append((np.nanmean(x), la[st == s].mean()))
        a = np.array(k); w = np.argsort(-np.abs(a[:, 0]))[:3]; print(f"  {v} {bd}: {np.sum(np.abs(a[:, 0]) > f)} of {len(a)}; worst three (bias @ lat):", ", ".join(f"{a[o,0]:+.2f} @ {a[o,1]:.0f}" for o in w))
print("\nBURST: last level with T; residual at 23-26 km minus the mean residual of the same station and 2 months, by last level (km)")
T = get("T", i, IE); last = np.where(np.isfinite(T), EXT_M / 1000, 0).max(1); key = st.astype(int) * 1000000 + (yr - 1990) * 100 + M["mo"][i] // 2; u, k = np.unique(key, return_inverse=True)
GB = ((26, 28), (28, 30), (30, 32), (32, 35))
for v in VARS:
    a = np.nanmean(r[:, cols(v, "23-26")], 1); ok = np.isfinite(a) & (last >= 26); m = np.bincount(k[ok], a[ok], len(u)) / np.maximum(np.bincount(k[ok], minlength=len(u)), 1); d = a - m[k]
    print("  ", v, "  ".join(f"{lo}-{hi}: {P(boot(d[ok & (last >= lo) & (last < hi)], st[ok & (last >= lo) & (last < hi)]))}" for lo, hi in GB))
t18 = X[:, 18].astype(float); f = np.isfinite(t18); m = np.bincount(k[f], t18[f], len(u)) / np.maximum(np.bincount(k[f], minlength=len(u)), 1); d = t18 - m[k]
print("   T at 18 km against the station's 2-month normal, by last level:", "  ".join(f"{lo}-{hi} {np.nanmean(d[(last >= lo) & (last < hi)]):+.2f} K (n {((last >= lo) & (last < hi)).sum()})" for lo, hi in ((19, 26), (26, 30), (30, 35))))
print("\nDAY minus NIGHT, same station, 6-18 h apart, sun > 10 deg against < -5 deg: balloon T difference | model mean difference, K")
el = solar_el(i); o = np.lexsort((M["time"][i], st)); t = M["time"][i].astype("datetime64[h]").astype(int); a, c = o[:-1], o[1:]
q = (st[a] == st[c]) & (t[c] - t[a] >= 6) & (t[c] - t[a] <= 18) & (((el[a] > 10) & (el[c] < -5)) | ((el[c] > 10) & (el[a] < -5))); a, c = a[q], c[q]; sg = np.where(el[a] > 10, 1, -1)[:, None]
mT = mu[:, 2 * E:] + X[:, 18:19]; dY = (T[a] - T[c]) * sg; dm = (mT[a] - mT[c]) * sg
for lo, hi in ((1991, 2000), (2001, 2010), (2011, 2020), (2021, 2021)):
    e = (yr[a] >= lo) & (yr[a] <= hi)
    for nm, h in (("22 km", 3), ("26 km", 7), ("30 km", 11), ("34 km", 13)):
        n = np.isfinite(dY[e, h]).sum()
        if n > 200: print(f"  {lo}-{hi} {nm}: balloon {P(boot(dY[e, h], st[a][e]))} | model {np.nanmean(np.where(np.isfinite(dY[e, h]), dm[e, h], np.nan)):+.2f}  pairs {n}")
print("\nNEIGHBOURS: correlation of the standardised errors, same hour, 2021, by distance (km); members at two places are drawn independently")
q = np.flatnonzero(yr == 2021); tq = t[q]; R = np.random.default_rng(0); S = {}; DB = ((0, 300), (300, 700), (700, 1500), (1500, 3000), (3000, 5000))
for tt in R.permutation(np.unique(tq))[:250]:
    w = q[tq == tt]
    if len(w) < 5: continue
    A, B = np.triu_indices(len(w), 1); p1, p2 = np.radians(M["lat"][i][w]), np.radians(M["lon"][i][w])
    dd = 6371 * np.arccos(np.clip(np.sin(p1[A]) * np.sin(p1[B]) + np.cos(p1[A]) * np.cos(p1[B]) * np.cos(p2[A] - p2[B]), -1, 1)); n = dd < 5000; A, B, dd = w[A[n]], w[B[n]], dd[n]
    for bi, (lo, hi) in enumerate(DB):
        m = (dd >= lo) & (dd < hi)
        for v in range(3):
            for h in (3, 7, 11):
                x, y = z[A[m], v * E + h], z[B[m], v * E + h]; f = np.isfinite(x) & np.isfinite(y) & (np.abs(x) < 5) & (np.abs(y) < 5); x, y = x[f], y[f]
                S[(v, h, bi)] = S.get((v, h, bi), np.zeros(3)) + [np.sum(x * y), np.sum(x * x), np.sum(y * y)]
for v in range(3):
    for h in (3, 7, 11): print(f"  {VARS[v]} {int(EXT_M[h]/1000)} km", "  ".join(f"{lo}-{hi}: {S[(v,h,bi)][0]/np.sqrt(S[(v,h,bi)][1]*S[(v,h,bi)][2]):+.2f}" for bi, (lo, hi) in enumerate(DB)))
print("\nDENSITY at 25 and 30 km from member T and the balloon's own 18 km pressure (hydrostatic, 1 km steps)")
lp = get("lnp", i, IC[2:] + IE, 2000.0); q = np.flatnonzero(np.isfinite(lp[:, [0, 7, 12]]).all(1) & np.isfinite(T[:, :12]).all(1) & np.isfinite(mu).all(1)); q = np.sort(R.permutation(q)[:15000]); T0 = X[q, 18:19]; zs = 18.5 + M["elev"][i][q] / 1000
def dens(Tp, n):
    Tp = np.c_[T0, Tp]; g0 = 9.80665 * (1 - 2 * (zs[:, None] + np.arange(n)) / 6371); k0 = 273.15 if np.nanmean(Tp) < 100 else 0.0
    return -(g0 * 1000 / (287.05 * (k0 + .5 * (Tp[:, 1:n + 1] + Tp[:, :n])))).sum(1), Tp[:, n] + k0
for h, n in ((25, 7), (30, 12)):
    hy, tn = dens(T[q, :12], n); yo = lp[q, n] - np.log(tn); F = []
    for s in range(40):
        W = R.standard_normal((len(q), 42)) @ EXT.L.T; dl, tm = dens(T0 + (mu[q] + sd[q] * W)[:, 2 * E:2 * E + 12], n); F.append(lp[q, 0] + dl - np.log(tm))
    F = np.stack(F, 1); rk = (F < yo[:, None]).mean(1); lq = np.abs(la[q])
    for nm, m in (("all", lq < 91), ("|lat|<20", lq < 20), ("|lat|>60", lq > 60)):
        e = 100 * (yo - F.mean(1))[m]; print(f"  {h} km {nm:9s} bias {np.mean(e):+.2f} %  error sd {np.std(e):.2f} %  member sd {100*F[m].std(1).mean():.2f} %  inside 5-95 % {np.mean((rk[m] > .05) & (rk[m] < .95)):.3f} | balloon pressure minus hydrostatic {100*np.median((lp[q, n] - lp[q, 0] - hy)[m]):+.2f} %")
