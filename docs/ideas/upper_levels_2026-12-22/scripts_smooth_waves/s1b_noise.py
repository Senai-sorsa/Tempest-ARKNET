"""S1 sensor noise against waves from pairs of soundings. usage: s1_noise.py <gs dir> <sw dir>. Rockets 1969-88, all stations with pairs < 3 h.
Half the mean squared pair difference = noise + change of the wind in dt. Fit V(dt) = N + S dt (dt < 60 min, 5 bins, weighted), N = noise at dt 0.
Noise share = N / var(rocket - (half F1a + half layer)). Station-day bootstrap. Pairs differing by > 6 robust sd at a level dropped there (bad cards), share given.
Same sensor type and different types apart: same type can share an error, different types cannot (much less).
REPAIR of s1_noise.py: there the pair difference was taken on rocket minus mean, and the mean holds the made-up 18-34 km input errors of each sounding (level table invalid, wavelength table fine). Here: raw rocket values.
No pass rule: a measurement. Written before the run: waves are real (not noise) at a height if the upper end of the noise share is < .5."""
import sys, os; A = [os.path.abspath(a) for a in sys.argv[1:3]]; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_geometry_stats"))
from gs import *
r = np.load(os.path.join(A[0], "rock.npz")); q = np.load(os.path.join(A[1], "prof.npz")); st = r["st"].astype(str); t = q["t"].astype("M8[m]").astype(int)
E = np.stack([r["Y"][:, i] - .5 * (r["F"][:, i + 1] + r["L"][:, i]) for i in (0, 1)] + [r["YT"] - r["F"][:, 0]], 1).astype(float); E[~np.isfinite(E)] = np.nan
E[:, 2][~np.isfinite(q["P"][:, 2, :][:, [min(int(round(z / 1e3)) - 20, 70) for z in uf.geometric(ZO)]])] = np.nan
a, b = [], []
for s in np.unique(st):
    k = np.flatnonzero(st == s); k = k[np.argsort(t[k])]; d = np.diff(t[k]); g = (d >= 1) & (d <= 60); a += list(k[:-1][g]); b += list(k[1:][g])
a, b = np.array(a), np.array(b); dt = t[b] - t[a]; same = q["wsen"][a] == q["wsen"][b]; day = np.unique(np.char.add(st[a], (t[a] // 1440).astype(str)), return_inverse=True)[1]
YY = np.stack([r["Y"][:, 0], r["Y"][:, 1], np.where(np.isfinite(E[:, 2]), r["YT"], np.nan)], 1).astype(float); D = YY[b] - YY[a]; mad = 1.4826 * np.nanmedian(np.abs(D), 0); bad = np.abs(D) > 6 * mad; print("pairs", len(a), "station-days", day.max() + 1, "same type", same.sum(), "| share dropped as bad %.3f" % (bad.sum() / np.isfinite(D).sum()))
D[bad] = np.nan; H = .5 * D ** 2; var = np.stack([np.nanvar(np.where(np.abs(E[:, i]) < 6 * 1.4826 * np.nanmedian(np.abs(E[:, i]), 0), E[:, i], np.nan), 0) for i in range(3)])
def icpt(H, dt):
    n = np.isfinite(H).astype(float); h = np.nan_to_num(H); x = dt[:, None, None] / 60.; Sw, Sx, Sxx, Sy, Sxy = n.sum(0), (n * x).sum(0), (n * x * x).sum(0), h.sum(0), (h * x).sum(0)
    with np.errstate(all="ignore"): det = Sw * Sxx - Sx ** 2; return (Sxx * Sy - Sx * Sxy) / det, (Sw * Sxy - Sx * Sy) / det
rng = np.random.default_rng(0); K = [0, 2, 4, 7, 9, 12, 14, 17, 19]
def show(nm, g):
    N, Sl = icpt(H[g], dt[g]); u = np.unique(day[g]); idx = {d_: np.flatnonzero(g & (day == d_)) for d_ in u}; B = []
    for _ in range(300): k = np.concatenate([idx[d_] for d_ in rng.choice(u, len(u))]); B.append(icpt(H[k], dt[k])[0])
    lo, hi = np.nanpercentile(B, [2.5, 97.5], 0); print(f"\n{nm}: pairs {g.sum()}, station-days {len(u)}")
    for i, c in enumerate("uvT"):
        for z in K:
            n = np.isfinite(H[g][:, i, z]).sum()
            if n > 60: print(f" {c} {ZO[z]/1e3:.0f} km n {n:4d} | noise sd {max(N[i,z],0)**.5:5.1f} [{max(lo[i,z],0)**.5:4.1f}, {max(hi[i,z],0)**.5:4.1f}] | all-row error sd {var[i,z]**.5:5.1f} | noise share {N[i,z]/var[i,z]:5.2f} [{lo[i,z]/var[i,z]:5.2f}, {hi[i,z]/var[i,z]:5.2f}] | change in 1 h, sd {max(Sl[i,z],0)**.5:4.1f}")
    return N
N = show("all pairs", np.ones(len(a), bool)); show("same type", same); show("different types", ~same)
# vertical correlation of the noise: pairs within 20 min, and noise share by wavelength (10 levels 36-54 and 46-64 km, straight line removed, Hann)
g = dt <= 20; Z0 = D[g]
print("\ncorrelation of pair differences (dt <= 20 min) between levels 2, 4, 6, 8, 10 km apart, mean over 36-66 km")
for i, c in enumerate("uvT"):
    o = []
    for l in range(1, 6):
        x, y = Z0[:, i, :16 - l], Z0[:, i, l:16]; k = np.isfinite(x) & np.isfinite(y); s = np.sqrt(np.nanmean(Z0[:, i, :16] ** 2, 0)); o.append(np.mean((x / s[:16 - l] * y / s[l:])[k]))
    print(" ", c, np.round(o, 2))
np.savez(os.path.join(A[1], "noise.npz"), N=N, a=a, b=b, dt=dt, same=same, day=day)
P = q["P"].astype(float); Zg = q["Z"]
def spec(X):
    n = X.shape[-1]; x = np.linspace(-1, 1, n); Q_ = np.linalg.qr(np.stack([np.ones(n), x, x * x], 1))[0]; X = X - (X @ Q_) @ Q_.T; w = np.hanning(n + 2)[1:-1]; return np.abs(np.fft.rfft(X * w, axis=-1)) ** 2 / (w ** 2).sum()
print("\nnoise share by vertical wavelength (1 km data, parabola removed per 17 km window): half the pair-difference power / single-column power, dt <= 15 / 15-30 / 30-60 min; and extrapolated to 0")
for lo_ in (36, 46, 54):
    for i, c in enumerate("uvT"):
        W = slice(lo_ - 20, lo_ - 20 + 17); X = P[:, i, W]; o1 = np.isfinite(X[a]).all(1) & np.isfinite(X[b]).all(1); d_ = X[b] - X[a]; o1 &= np.abs(np.nan_to_num(d_, nan=1e9)).max(1) < 8 * np.nanmedian(np.abs(d_)) + 20
        if o1.sum() < 100: continue
        R = .5 * spec(d_[o1]); M = .5 * (spec(X[a][o1]) + spec(X[b][o1])).mean(0); T_ = dt[o1]; n, s = icpt(R[:, None], T_)
        print(f" {lo_}-{lo_+16} km {c} n {o1.sum()} wavelength 17 8.5 5.7 4.2 3.4 2.8 2.4 km |", " | ".join(" ".join("%.2f" % x for x in (R[(T_ > p) & (T_ <= p2)].mean(0) / M)[1:8]) for p, p2 in ((0, 15), (15, 30), (30, 60))), "| dt0", " ".join("%.2f" % x for x in (n[0] / M)[1:8]), "| single-column sd", " ".join("%.2f" % x for x in np.sqrt(M[1:8] * 2 / 17)))
