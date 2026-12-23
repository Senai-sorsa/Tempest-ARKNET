"""Does each vertical pattern of the 0-18 km profile stay alike over the same distance? The corridor ties its anchors by ONE kernel exp(-(d/985 km)^2) on the net's random codes. Station pairs with balloons at the same hour.
Fit: <= 2021, unlocked stations, departures from station x month x hour means, patterns of m1; correlation of each pattern's amplitude by distance bin and belt; law -ln c = (d/L)^p per belt, variable and pattern.
Judge: 2022-23 pairs; members of each station = 100 of its own balloons <= 2021 (month +- 1), so only the DISTANCE link is judged. Both sets are centred on the whole pool's mean (trap of m3: two sets of 100 differ by chance).
Rule, set before the first run: law beats the one kernel by >= 5 % on the mean of the nine difference quantities at 100-300 and 300-600 km, no quantity worse with range above 0 (resampling station pairs).
Usage: n1_distance_memory.py <law out.npz>"""
import sys, glob; sys.path[:0] = [".", "scripts/global"]
import numpy as np, earthgram_global as EG
from pathlib import Path
from tempest.geo.holdout import locked_mask
H = np.asarray(EG.heights(), float); V = ("u", "v", "T"); M = dict(np.load(Path(__file__).with_name("m1_memory.npz"))); wt = M["wt"]; B = M["belts"]; rng = np.random.default_rng(7)
BIN = np.array([20, 100, 200, 300, 450, 600, 900, 1300]); mid_ = np.sqrt(BIN[1:] * BIN[:-1])
D = []
for f in sorted(glob.glob("data/igra_heights/*.npz")):
    d = dict(np.load(f))
    if len(d.get("time", [])) < 200: continue
    la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
    if locked_mask(np.array([la]), np.array([lo])).any(): continue
    tm = d["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; k = (y >= 2010) & (y <= 2023); ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]
    x = np.stack([d[v][k][:, ih] for v in V], 1); ok = (x > -9000).all((1, 2)); x = x[ok]; t = tm[k][ok].astype(int); y = y[k][ok]; t, i0 = np.unique(t, return_index=True); x = x[i0]; y = y[i0]
    if (y <= 2021).sum() < 200: continue
    D.append(dict(la=la, lo=lo, t=t, y=y, x=x, mo=t.astype("M8[h]").astype("M8[M]").astype(int) % 12, m={}))
la = np.radians([d["la"] for d in D]); lo = np.radians([d["lo"] for d in D]); hv = np.sin((la[:, None] - la) / 2) ** 2 + np.cos(la[:, None]) * np.cos(la) * np.sin((lo[:, None] - lo) / 2) ** 2; dk = 2 * 6371 * np.arcsin(np.sqrt(np.clip(hv, 0, 1)))
def anom(d, i):
    o = np.full((len(i), 3, 44), np.nan)
    for n, a in enumerate(i):
        g = (d["mo"][a], d["t"][a] % 24)
        if g not in d["m"]: j = (d["mo"] == g[0]) & (d["t"] % 24 == g[1]) & (d["y"] <= 2021); d["m"][g] = d["x"][j].mean(0) / 10 if j.sum() >= 30 else None
        if d["m"][g] is not None: o[n] = d["x"][a] / 10 - d["m"][g]
    return o
nb = len(BIN) - 1; acc = {(b, q): [] for b in range(3) for q in range(nb)}; J = []; npair = np.zeros((3, nb), int); I, Jj = np.where(np.triu(dk, 1) > 0); q_ = np.digitize(dk[I, Jj], BIN) - 1; be = np.searchsorted(B, np.abs(np.degrees((la[I] + la[Jj]) / 2)), "right") - 1
for b in range(3):
    for q in range(nb):
        s = rng.permutation(np.flatnonzero((q_ == q) & (be == b)))[:150]
        for a in s:
            p, r = D[I[a]], D[Jj[a]]; c, i, j = np.intersect1d(p["t"], r["t"], return_indices=True); yy = p["y"][i]; f_ = rng.permutation(np.flatnonzero(yy <= 2021))[:120]; g_ = rng.permutation(np.flatnonzero(yy >= 2022))[:6]
            if len(f_) >= 30: acc[b, q].append((anom(p, i[f_]), anom(r, j[f_]))); npair[b, q] += 1
            J += [(b, q, I[a], Jj[a], i[w], j[w], a) for w in g_]
R = np.full((3, 3, nb, 44), np.nan)
for (b, q), l in acc.items():
    if len(l) < 5: continue
    a0, a1 = (np.concatenate([z[n] for z in l]) for n in (0, 1)); k = np.isfinite(a0[:, 0, 0]) & np.isfinite(a1[:, 0, 0]); p, r = (np.einsum("mvh,vkh->mvk", z[k] * wt, M["E"][b]) for z in (a0, a1)); R[b, :, q] = (p * r).mean(0) / np.sqrt((p ** 2).mean(0) * (r ** 2).mean(0))
L = np.zeros((3, 3, 44)); P = np.ones((3, 3, 44))
for b in range(3):
    for v in range(3):
        for k in range(44):
            r = R[b, v, :, k]; j = np.isfinite(r) & (r > .03) & (r < .995)
            if j.sum() < 2: L[b, v, k] = 25; continue
            s = np.polyfit(np.log(mid_[j]), np.log(-np.log(r[j])), 1); pp = np.clip(s[0], .3, 2); P[b, v, k] = pp; L[b, v, k] = np.exp(-np.mean(np.log(-np.log(r[j])) - pp * np.log(mid_[j])) / pp)
np.savez(sys.argv[1], E=M["E"], wt=wt, belts=B, L=L, p=P, R=R, bins=BIN)
print(len(D), "stations; pairs by belt and bin", npair.tolist())
for b in range(3):
    for v in range(3):
        print(f"belt {B[b]}-{B[b+1]} {V[v]}: likeness of patterns 1 2 3 4 6 8 11 15 20")
        for q in range(nb): print(f"   {BIN[q]}-{BIN[q+1]} km: " + " ".join(f"{R[b, v, q, m-1]:5.2f}" for m in (1, 2, 3, 4, 6, 8, 11, 15, 20)) + f"   (one kernel {np.exp(-(mid_[q] / 985) ** 2):.2f})")
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]; dz = np.gradient(H); w = 8 * np.exp(H / 14400); k5 = H <= 5000; mid = (H >= 5000) & (H <= 15000)
def chg(p, q):
    d = q - p; e = d[:, :2, kk[1:]] - d[:, :2, kk[:-1]]; s = lambda z: np.hypot(*(z[:, :2, kk[1:]] - z[:, :2, kk[:-1]]).transpose(1, 0, 2))
    return {"wind difference, each height": d[:, :2].reshape(len(d), -1), "T difference, each height": d[:, 2], "difference of 1 km wind steps": e.reshape(len(d), -1), "largest wind difference 5-15 km": np.hypot(d[:, 0], d[:, 1])[:, mid].max(1)[:, None], "largest wind difference 0-5 km": np.hypot(d[:, 0], d[:, 1])[:, k5].max(1)[:, None],
            "difference of 1 km shear": s(q) - s(p), "largest difference of a 1 km step": np.hypot(e[:, 0], e[:, 1]).max(1)[:, None], "landing difference 5 km": (d[:, :2, k5] / w[k5] * dz[k5]).sum(2), "landing difference 18 km": (d[:, :2] / w * dz).sum(2)}
def crps(e, o): r = np.sort(e, 0); n = len(e); return abs(e - o).mean(0) - (r * (2 * np.arange(1, n + 1) - n - 1)[:, None]).sum(0) / n ** 2
def boot(A, B_, st):
    us, iv = np.unique(st, return_inverse=True); p, q = np.bincount(iv, A), np.bincount(iv, B_); g = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000); r = np.percentile((g @ p) / (g @ q) * 100 - 100, [2.5, 97.5]); return f"{A.sum() / B_.sum() * 100 - 100:+6.1f} [{r[0]:+.1f},{r[1]:+.1f}]"
S = {}; G_ = [[] for _ in range(4)]; grp = lambda q: 0 if q == 0 else 1 if q <= 2 else 2 if q <= 4 else 3
for b, q, s0, s1, i, j, a in J:
    d0, d1 = D[s0], D[s1]; o = []
    for d, n in ((d0, i), (d1, j)):
        m = d["mo"][n]; pa = np.flatnonzero((d["y"] <= 2021) & np.isin(d["mo"], [(m - 1) % 12, m, (m + 1) % 12]))
        if len(pa) < 60: break
        o.append((d["x"][pa].mean(0) / 10, d["x"][rng.choice(pa, 100, len(pa) < 100)] / 10))
    if len(o) < 2: continue
    (m0, x0), (m1, x1) = o; x0 = x0 - x0.mean(0) + m0; x1 = x1 - x1.mean(0) + m1; E = M["E"][b]; p, r_ = (np.einsum("mvh,vkh->mvk", z * wt, E) for z in (x0 - m0, x1 - m1)); km = dk[s0, s1]; T = chg(d0["x"][i][None] / 10, d1["x"][j][None] / 10); G_[grp(q)].append(a)
    for arm, r in (("one", np.full((3, 44), np.exp(-(km / 985) ** 2))), ("law", np.exp(-(km / L[b]) ** P[b]))):
        G = chg(x0, m1 + np.einsum("mvk,vkh->mvh", r * p + np.sqrt(1 - r ** 2) * r_, E) / wt)
        for K in G:
            u, h = np.percentile(G[K], [5, 95], axis=0); S.setdefault((grp(q), K, arm), []).append((crps(G[K], T[K][0]).mean(), ((T[K][0] >= u) & (T[K][0] <= h)).mean(), (G[K] ** 2).mean(), (T[K] ** 2).mean()))
for g in range(4):
    st = np.array(G_[g]); print(f"== {('20-100', '100-300', '300-600', '600-1300')[g]} km: {len(st)} cases, {len(set(st))} station pairs. CRPS law against one kernel | 90 % range holds one/law | size against balloons one/law"); mm = []
    for K in dict.fromkeys(k for q, k, _ in S if q == g):
        o, l = np.array(S[g, K, "one"]), np.array(S[g, K, "law"]); mm.append(l[:, 0].sum() / o[:, 0].sum() * 100 - 100); z = lambda a: np.sqrt(a[:, 2].mean() / a[:, 3].mean()); print(f"  {K:34s} {boot(l[:, 0], o[:, 0], st)} | {o[:, 1].mean():.2f} {l[:, 1].mean():.2f} | {z(o):.2f} {z(l):.2f}")
    print(f"  mean {np.mean(mm):+.1f}", flush=True)
