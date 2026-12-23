"""Size of what a straight line between 2 km levels misses, seen at the middle: r = x(z+1) - (x(z) + x(z+2)) / 2, rockets, 1 km grid.
Only layers with a reported level within 0.35 km of all three heights count (native.npz), so interpolation cannot make r too small. Usage: w5_mid.py <native.npz> <rocket.npz (lat by flight)>"""
import sys, numpy as np
a = np.load(sys.argv[1], allow_pickle=True); f, z = a["f"], a["z"]; ws, ts = a["wsen"].astype(str), a["tsen"].astype(str); r = np.load(sys.argv[2], allow_pickle=True)
L = {}
for s, la in zip(r["station"].astype(str), r["lat"]): L.setdefault(s, []).append(la)
L = {k: np.nanmedian(v) for k, v in L.items()}; sta = a["sta"].astype(str); lat = np.array([L.get(k, L.get(k.lstrip("0"), np.nan)) for k in sta])
print("stations", len(set(sta)), "flights with a latitude", np.isfinite(lat).sum(), "of", len(sta), "| sample ids", sta[:3], list(L)[:3])
n = len(ws); G = np.arange(20, 78); out = np.full((3, n, len(G)), np.nan, "f4"); st = np.searchsorted(f, np.arange(n + 1))
for i in range(n):
    s = slice(st[i], st[i + 1])
    for c, k in enumerate(("u", "v", "T")):
        x = a_ = None
        y = D_[k][s] if "D_" in globals() else None
        if y is None: D_ = {q: a[q] for q in ("u", "v", "T")}; y = D_[k][s]
        m = np.isfinite(y); zz = z[s][m]
        if m.sum() < 8: continue
        j = np.searchsorted(zz, G); lo = np.abs(G - zz[np.clip(j - 1, 0, len(zz) - 1)]); hi = np.abs(zz[np.clip(j, 0, len(zz) - 1)] - G)
        q = np.interp(G, zz, y[m], np.nan, np.nan); q[np.minimum(lo, hi) > .35] = np.nan; out[c, i] = q
mid = out[..., 1:-1] - (out[..., :-2] + out[..., 2:]) / 2; zc = G[1:-1]
np.savez_compressed(sys.argv[1].replace("native", "mid"), mid=mid, z=zc, lat=lat, sta=sta, wsen=ws, tsen=ts)
rms = lambda x: np.sqrt(np.mean(np.clip(x, -np.quantile(np.abs(x), .998), np.quantile(np.abs(x), .998)) ** 2)) if x.size > 150 else np.nan
for nm, g in (("wind 031", ws == "031"), ("wind 60x", np.isin(ws, ["600", "601"]))):
    print("==", nm, "rms r m/s and kurtosis by |lat| <25 | 25-50 | >50")
    for lo in range(20, 76, 4):
        o = []
        for p, q in ((0, 25), (25, 50), (50, 91)):
            m = g & (np.abs(lat) >= p) & (np.abs(lat) < q); x = mid[:2][:, m][..., (zc >= lo) & (zc < lo + 4)].ravel(); x = x[np.isfinite(x)]
            o.append(f"{rms(x):5.2f} k{np.mean(x**4)/np.mean(x**2)**2 if x.size>150 else np.nan:4.1f} n{x.size:6d}")
        print(f"{lo}-{lo+4} | " + " | ".join(o))
print("== T by sensor, rms r K")
u, c = np.unique(ts, return_counts=True); top = u[np.argsort(-c)][:6]
for lo in range(20, 72, 4):
    print(f"{lo}-{lo+4} | " + " | ".join(f"{k}: {rms((lambda x: x[np.isfinite(x)])(mid[2][ts == k][:, (zc >= lo) & (zc < lo + 4)].ravel())):.2f}" for k in top))
