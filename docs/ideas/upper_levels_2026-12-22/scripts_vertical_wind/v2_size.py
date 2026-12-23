"""How large is the vertical air motion 0-34 km, seen in balloon rise rate? 1,606 flights of 2018-19 (v1_extract), 50 m grid.
rise(z) = still-air rise(z) + w(z) + drag noise. Still-air rise = one quadratic in z per flight and per layer (0.5-10, 10-18, 18-26, 26-34 km); the rest is split by vertical size with running means.
Fine scales (< 500 m) hold balloon self-motion and are reported apart, not called w. Noise check: correlation of neighbouring 500 m means (white noise gives 0); station pairs cannot be used here."""
import glob, sys
import numpy as np
F = sorted(glob.glob(sys.argv[1] + "/*.npz")); D = [dict(np.load(f)) for f in F]
t = np.concatenate([d["X"][:, 2] for d in D]).astype(float); lat = np.concatenate([d["lat"] for d in D]); mon = np.concatenate([d["month"] for d in D]); st = np.concatenate([d["stype"] for d in D])
z = np.arange(681) * 50.; r = np.full_like(t, np.nan); r[:, 1:-1] = 100. / (t[:, 2:] - t[:, :-2]); r[(r < .5) | (r > 15)] = np.nan
print("flights", len(t), "rise rate median by 5 km", [f"{np.nanmedian(r[:, a:a + 100]):.1f}" for a in range(0, 680, 100)])
def rm(x, k):
    c = np.cumsum(np.pad(np.where(np.isfinite(x), x, 0), ((0, 0), (1, 0))), 1); n = np.cumsum(np.pad(np.isfinite(x).astype(float), ((0, 0), (1, 0))), 1)
    a = np.clip(np.arange(x.shape[1]) - k // 2, 0, x.shape[1]); b = np.clip(a + k, 0, x.shape[1]); m = n[:, b] - n[:, a]
    return np.where(m >= .8 * k, (c[:, b] - c[:, a]) / np.maximum(m, 1), np.nan)
L = [(0.5, 10), (10, 18), (18, 26), (26, 34)]; res = np.full_like(r, np.nan)
for a, b in L:
    i = np.arange(int(a * 20), int(b * 20)); x = np.linspace(-1, 1, len(i)); A = np.stack([x ** 0, x, x ** 2], 1)
    for n in range(len(r)):
        g = np.isfinite(r[n, i])
        if g.sum() > .8 * len(i): res[n, i] = r[n, i] - A @ np.linalg.lstsq(A[g], r[n, i][g], rcond=None)[0]
s500, s2k = rm(res, 10), rm(res, 40); band = {"under 500 m": res - s500, "0.5-2 km": s500 - s2k, "over 2 km": s2k, "all over 500 m": s500}
summer = np.isin((mon + 6 * (lat < 0)) % 12, [4, 5, 6, 7, 8, 9]); tr = abs(lat) < 25
G = {"all": lat < 99, "<25": tr, "winter half": ~tr & ~summer, "summer half": ~tr & summer}
def rob(x): x = x[np.isfinite(x)]; return np.nan if len(x) < 500 else (np.percentile(x, 84) - np.percentile(x, 16)) / 2
print("size of w (m/s, half the 16-84 % range / rms), layers", L)
for g, m in G.items():
    for b, x in band.items():
        print(f"{g:12s} {b:15s}", " ".join(f"{rob(x[m][:, int(p * 20):int(q * 20)]):.2f}/{np.sqrt(np.nanmean(x[m][:, int(p * 20):int(q * 20)] ** 2)):.2f}" for p, q in L), "n", m.sum())
c = s500[:, 5::10]; print("correlation of 500 m means at 500 m, 1, 2, 4 km apart, by layer (white noise: 0)")
for p, q in L:
    o = []
    for k in (1, 2, 4, 8):
        a, b = c[:, int(p * 2):int(q * 2) - k], c[:, int(p * 2) + k:int(q * 2)]; h = np.isfinite(a) & np.isfinite(b); o.append(f"{np.corrcoef(a[h], b[h])[0, 1]:.2f}")
    print(p, q, o)
print("rare values |w over 500 m| > 1, 2, 3, 5 m/s, % of levels", [(p, q, [f"{100 * np.nanmean(np.where(np.isfinite(s500[:, int(p * 20):int(q * 20)]), abs(s500[:, int(p * 20):int(q * 20)]) > v, np.nan)):.2f}" for v in (1, 2, 3, 5)]) for p, q in L])
sz = np.sqrt(np.nanmean(s500 ** 2, 1)); u, k = np.unique(st, return_counts=True)
print("rms by sonde type (over 500 m, all heights)", {int(a): (int(n), round(float(np.nanmedian(sz[st == a])), 2)) for a, n in zip(u, k) if n > 40})
