"""Equator repair of the joint wind draw (fault found by the other session): the season flips by six months at latitude 0, so the mean jumps there.
Repair: within 15 deg of the equator the month weights are a mix of both halves' seasons, share of the north .5 + lat / 30. Rule (before the run): largest change of the mean across 0.2 deg
of latitude or 1 day <= .5 m/s for a 10 m/s low departure at 36-64 km; at rocket stations within 15 deg, CRPS of wind, 1, 2, 5 km steps each not worse by over .5 % (same bundle, same random numbers).
Usage as w9_fair.py: z1_equator.py <rocket.npz> <rocket_served2.npz> <upper_wind_spread.npz> noisy"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import joint_wind_v2 as jw
b = dict(np.load(os.path.join(H, "joint_wind.npz")))
def old(lat, doy):
    a = np.clip(np.abs(lat), 15, 62.5); wb = np.stack([np.interp(a, jw.LATC, np.eye(3)[k]) for k in range(3)], 1); m = (np.asarray(doy, float) / 30.44 + np.where(np.asarray(lat) < 0, 6., 0.)) % 12
    xs = np.array([-2.5, .5, 3.5, 6.5, 9.5, 12.5]); ps = np.array([2, 0, 2, 1, 2, 0]); ws = np.stack([np.interp(m, xs, (ps == s).astype(float)) for s in range(3)], 1); return (wb[:, :, None] * ws[:, None]).reshape(len(a), 9)
def mean(w, sgn):
    C = np.einsum("nk,kij->nij", w, b["C"].astype(float)); L, I = jw.IL, jw.IH; Hm = C[:, I][:, :, L] @ np.linalg.inv(C[:, L][:, :, L] + np.eye(len(L))); return np.einsum("nij,nj->ni", Hm, 10 * sgn - w @ b["mm"][:, L])
la = np.arange(-70, 70.01, .2); D = np.arange(0, 366.)
for nm, W in (("old", old), ("new", jw.weights)):
    for s in (0., 1., -1.):
        j1 = max((np.abs(np.diff(mean(W(la, np.full(len(la), d)), s), axis=0)).max(), d) for d in range(15, 366, 30)); j2 = max((np.abs(np.diff(mean(W(np.full(366, l), D), s), axis=0)).max(), l) for l in (-60, -37.5, -10, 0., 10, 37.5, 60))
        print(f"{nm} weights, low departure {10*s:+.0f} m/s: largest change of the mean per 0.2 deg {j1[0]:.2f} (day {j1[1]}), per day {j2[0]:.2f} m/s (lat {j2[1]})")
s = open(os.path.join(H, "w9_fair.py"), encoding="utf8").read(); os.chdir(H); exec(compile(s[:s.index("base = smooth(")], "w9", "exec"))
t = np.where(np.abs(lat[K]) < 15)[0]; blk = np.unique([f"{p}{q}" for p, q in zip(s_[t], mon[t])], return_inverse=True)[1]; nb = blk.max() + 1; wB = np.random.default_rng(2).multinomial(nb, np.full(nb, 1 / nb), 1000)
print("tropical flights", len(t), "stations", sorted({(p, round(float(q))) for p, q in zip(s_[t], lat[K][t])})); doy = V["doy"][J][t].astype(float); X = {}
for nm, W in (("old", old), ("new", jw.weights)): jw.weights, keep = W, jw.weights; X[nm] = jw.draw(b, lat[K][t], doy, MU[t], MU[t][..., 0], LOW[t], np.random.default_rng(5)); jw.weights = keep
def crps(x, y): x = np.sort(x, 2); w = 2 * np.arange(1, n + 1) - n - 1; return np.abs(x - y[:, :, None]).mean(2) - (x * w[None, None, :, None]).sum(2) / (n * (n - 1))
g = np.where((hi >= 40) & (hi <= 64))[0]
for dz in (0, 1, 2, 5):
    k = g[:len(g) - dz]; f_ = lambda x: x[..., k + dz] - x[..., k] if dz else x[..., k]; y = f_(yh[t]); A, B_ = (np.nan_to_num(crps(f_(X[q]), y)).sum((1, 2)) for q in ("new", "old")); A, B_ = np.bincount(blk, A, nb), np.bincount(blk, B_, nb); r = 100 * ((wB @ A) / (wB @ B_) - 1)
    print("wind  " if dz == 0 else f"step {dz}", f"new vs old {100*(A.sum()/B_.sum()-1):+.2f} % [{np.quantile(r,.025):+.2f},{np.quantile(r,.975):+.2f}]")
