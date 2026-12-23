"""L1 of w1_extract.py: does a law fitted on balloons at 18-26 km give the step size at 28-32 km? Plus the rocket response at 20-30 km (L2 input).
Usage: w4_law.py <dir with bal_t> <rocket.npz>. Fit years 2017-18, judge year 2019. D = E[(x(z+dz)-x(z))^2], wind = mean of u and v."""
import glob, sys, os
import numpy as np
fs = sorted(glob.glob(os.path.join(sys.argv[1], "*.npz"))); P = [np.load(f, allow_pickle=True) for f in fs]
X = np.concatenate([p["X"] for p in P]).astype("f4"); dzn = np.concatenate([p["dz"] for p in P]); yr = np.concatenate([p["year"] for p in P]); lat = np.concatenate([p["lat"] for p in P])
Z = np.arange(16000, 34001, 10); LAG = [50, 100, 300, 500, 1000, 2000]; B = list(range(16, 34, 2)); g, cp = 9.8, 1004.
print("profiles", len(X), "years", dict(zip(*np.unique(yr, return_counts=True))), "native spacing quantiles", np.nanquantile(dzn, [.1, .5, .9]).round(1), "reach 26/30/32/34 km", [int(np.isfinite(X[:, 0, (k - 16) * 100]).sum()) for k in (26, 30, 32, 34)])
def dband(x, L, lo):  # per-profile mean squared step, and count
    a = (lo - 16) * 100; s = x[..., a:a + 201]; n = L // 10
    if n > 100: s = x[..., max(a - (n - 100), 0):a + 201 + (n - 100)]
    d = s[..., n::5][..., :10**6] - s[..., :-n:5][..., :s[..., n::5].shape[-1]]
    return d
def stats(sel):
    o = {}
    for lo in B:
        a = (lo - 16) * 100; ok = np.isfinite(X[sel][:, 0, a]) & np.isfinite(X[sel][:, 0, min(a + 200, 1800)])
        x = X[sel][ok]
        if len(x) < 40: continue
        T = x[:, 2, a:a + 201]; Tb = np.nanmean(T, 1); gr = (np.nanmean(T[:, -20:], 1) - np.nanmean(T[:, :20], 1)) / 1810; N2 = np.nanmean(g / Tb * (gr + g / cp))
        r = [len(x), N2 * 1e4]
        for L in LAG:
            q = dband(x, L, lo) ** 2; r += [np.nanmean(q[:, :2]), np.nanmean(q[:, 2])]
        o[lo] = r
    return o
belts = [("all", 0, 91), ("<25", 0, 25), ("25-50", 25, 50), (">50", 50, 91)]
R = {}
for nm, a, b in belts:
    m = (np.abs(lat) >= a) & (np.abs(lat) < b); R[nm] = stats(m)
    print(f"== {nm}: band, n, N2 (1e-4) | wind D^0.5 at {LAG} m | T D^0.5 | q=D/(N2 dz2) wind")
    for lo, r in R[nm].items():
        w, t = np.array(r[2::2]), np.array(r[3::2]); print(f"{lo}-{lo+2} {r[0]:5d} {r[1]:.2f} | " + " ".join(f"{v:5.2f}" for v in np.sqrt(w)) + " | " + " ".join(f"{v:5.2f}" for v in np.sqrt(t)) + " | " + " ".join(f"{v:.3f}" for v in w / (r[1] * 1e-4 * np.array(LAG) ** 2)))
print("== L1: laws from 18-26 km, 2017-18 -> 28-32 km, 2019 (ratio predicted/seen; rule .85-1.15 at 100, 300, 1000 m)")
A, C = stats(yr < 2019), stats(yr == 2019)
for iv, vn in ((0, "wind"), (1, "T")):
    lows = [k for k in (18, 20, 22, 24) if k in A]
    for j, L in enumerate(LAG):
        y = np.array([A[k][2 + 2 * j + iv] for k in lows]); n2 = np.array([A[k][1] for k in lows]); zc = np.array(lows) + 1.
        s = np.polyfit(zc, np.log(y), 1); out = []
        for k in (28, 30):
            if k not in C: continue
            t = C[k][2 + 2 * j + iv]; out.append(f"{k}-{k+2}: N-scaled {np.mean(y/n2)*C[k][1]/t:.2f}, constant {y.mean()/t:.2f}, density-grown {np.mean(y*np.exp((k+1-zc)/7))/t:.2f}, e-fold 20 km {np.mean(y*np.exp((k+1-zc)/20))/t:.2f}, fitted slope ({1/s[0]:.0f} km) {np.exp(np.polyval(s,k+1))/t:.2f}")
        print(vn, L, "m |", " | ".join(out))
r = np.load(sys.argv[2], allow_pickle=True); rl = r["lat"]; iz = lambda z: int(z - 20); rs = r["wsen"].astype(str)
print("== rocket / balloon D^0.5 of wind on the 1 km grid, by belt (031 | 60x)")
for nm, a, b in belts[1:]:
    for lo in (20, 22, 24, 26, 28, 30):
        if lo not in R[nm]: continue
        s = []
        for sen in (["031"], ["600", "601"]):
            m = np.isin(rs, sen) & (np.abs(rl) >= a) & (np.abs(rl) < b); w = np.stack([r["U"][m], r["V"][m]], 1)
            for L, j in ((1, 4), (2, 5)):
                d = np.concatenate([(w[..., iz(lo) + i + L] - w[..., iz(lo) + i]).ravel() for i in range(0, 3 - L if L < 2 else 1)]); d = d[np.isfinite(d)]
                s.append(np.sqrt(np.mean(d ** 2) / R[nm][lo][2 + 2 * j]) if len(d) > 200 else np.nan)
        print(nm, f"{lo}-{lo+2}: 1 km {s[0]:.2f} 2 km {s[1]:.2f} | 1 km {s[2]:.2f} 2 km {s[3]:.2f}")
