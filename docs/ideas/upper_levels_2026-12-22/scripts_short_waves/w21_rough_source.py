"""Where does the calm / rough contrast of the rockets at 1 km come from: sensor, station, period (data reduction) or the day? Share of the variance of log(rms 1 km bend, 38-60 km) explained by each group; same-day pairs.
Usage: w21_rough_source.py <rocket.npz>"""
import sys, numpy as np
R = dict(np.load(sys.argv[1], allow_pickle=True)); Z = R["Z"].astype(int); g = np.where((Z >= 38) & (Z < 60))[0]
def rb(a, dz): return np.sqrt(np.nanmean((a[:, g + dz] - 2 * a[:, g] + a[:, g - dz]) ** 2, 1))
st, se = R["station"].astype(str), R["wsen"].astype(str); y = R["t"].astype("M8[Y]").astype(int) + 1970; mo = R["t"].astype("M8[M]").astype(int) % 12; day = R["t"].astype("M8[D]").astype(str)
for dz in (1, 2, 3):
    f = np.log(np.maximum(.5 * (rb(R["U"], dz) + rb(R["V"], dz)), .05)); ok = np.isfinite(f) & (np.isfinite(R["U"][:, g]).mean(1) > .9); f = f[ok]; tot = f.var(); K = {"sensor": se[ok], "station": st[ok], "year": y[ok], "month": mo[ok]}
    def ev(*k):
        key = np.unique(np.array(["|".join(t) for t in zip(*[np.asarray(K[a]).astype(str) for a in k])]), return_inverse=True)[1]; n = np.bincount(key); m = np.bincount(key, f) / n; big = n[key] > 10; return 1 - ((f - m[key])[big] ** 2 * (n[key] / np.maximum(n[key] - 1, 1))[big]).mean() / tot
    print(f"bend over {dz} km, n {ok.sum()}, log sd {tot**.5:.2f} | explained:", {"+".join(k): round(float(ev(*k)), 2) for k in (("sensor",), ("station",), ("year",), ("month",), ("station", "sensor"), ("station", "sensor", "year"), ("station", "sensor", "year", "month"))})
    k2 = np.array([a + b + c for a, b, c in zip(st[ok], day[ok], se[ok])]); u, i, n = np.unique(k2, return_inverse=True, return_counts=True); key = np.unique(np.array(["|".join(t) for t in zip(st[ok], se[ok], y[ok].astype(str))]), return_inverse=True)[1]; r = f - (np.bincount(key, f) / np.bincount(key))[key]
    pr = [np.where(i == j)[0][:2] for j in np.where(n >= 2)[0]]; pr = np.array(pr); print("   same station, day, sensor pairs", len(pr), "link of the leftover", np.corrcoef(r[pr[:, 0]], r[pr[:, 1]])[0, 1].round(2))
    if dz == 1: print("   median by sensor", {s: (round(float(np.exp(np.median(f[se[ok] == s]))), 1), int((se[ok] == s).sum())) for s in np.unique(se[ok]) if (se[ok] == s).sum() > 100}); print("   by 3 years", {int(a): round(float(np.exp(np.median(f[(y[ok] >= a) & (y[ok] < a + 3)]))), 1) for a in range(1969, 1989, 3)}); print("   by station", {s: round(float(np.exp(np.median(f[st[ok] == s]))), 1) for s in np.unique(st[ok]) if (st[ok] == s).sum() > 150})
