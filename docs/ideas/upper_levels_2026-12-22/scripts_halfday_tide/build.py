"""24 h and 12 h tide table for u and v from MERRA-2 month means by hour of day (M2IUNPASM, 8 hours, 10-0.1 hPa, 2016-21, fit years only).
Fit in local solar time. MIG = same at all longitudes (sun-following). LOC = own fit at each longitude (all parts).
Moved from pressure to the 30 heights with the month-mean ln p of merra2_clim.npz; held constant above 0.1 hPa, 0 below 20 hPa equivalent (linear in ln p).
Out: C (month, u/v, z, lat, lon, 4) cos24 sin24 cos12 sin12; M the same without lon. Args: out.npz"""
import sys, glob, numpy as np, h5py
fs = sorted(glob.glob("data/raw/merra2_m2iu_s1171/*.nc4")); assert len(fs) == 72 and fs[-1][-10:-6] == "2021"
A = np.zeros((12, 2, 8, 12, 91, 144)); N = np.zeros_like(A)
for f in fs:
    m = int(f[-6:-4]) - 1
    with h5py.File(f) as h:
        for i, c in enumerate("UV"):
            x = h[c][:].astype(float); x[abs(x) > 500] = np.nan; A[m, i] += np.nan_to_num(x); N[m, i] += np.isfinite(x)
        lon, lat, P, t = h["lon"][:], h["lat"][:], h["lev"][:].astype(float), h["time"][:] / 60.0
A = A / N; print("missing", np.isnan(A).mean(), "hours", t)
L = 2 * np.pi * (t[:, None] + lon / 15) / 24                                # (8, lon)
G = np.stack([np.cos(L), np.sin(L), np.cos(2 * L), np.sin(2 * L)], -1)      # 8 evenly spaced hours: exact projection
B = A - A.mean(2, keepdims=True)
C = 2 / 8 * np.einsum("mchplo,hok->mcplok", B, G)
with np.load("data/kit/v3/d6/merra2_clim.npz") as c: ln = c["mean"][:, :, 5].astype(float).mean(1).reshape(12, 30, 91, 144); z = c["z"]; assert (c["lat"] == lat).all() and (c["lon"] == lon).all()
print("ln p at 30 heights, month 1 equator", ln[0, :, 45, 0].round(2)[[0, 10, 20, 29]])
print("ln p missing", np.isnan(ln).mean(), "at heights", np.unique(np.where(np.isnan(ln))[1])); f = np.isnan(ln); ln = np.where(f, np.broadcast_to(np.nanmean(ln, (0, 2, 3), keepdims=True), ln.shape), ln)
q = np.log(P * (100 if np.nanmax(ln) > 9 else 1)); O = np.zeros((12, 2, 30, 91, 144, 4), "f4"); q0 = q[0] + np.log(2)
for m in range(12):
    for j in range(91):
        for o in range(144):
            v = np.interp(-ln[m, :, j, o], -np.r_[q0, q], np.arange(13.0)); a = np.minimum(v.astype(int), 11); w = (v - a)[None, :, None]
            K = np.concatenate([np.zeros((2, 1, 4)), C[m, :, :, j, o]], 1); O[m, :, :, j, o] = (1 - w) * K[:, a] + w * K[:, a + 1]
M = O.mean(4); np.savez(sys.argv[1], C=O, M=M, z=z, lat=lat, lon=lon)
za = np.hypot(M[..., 2], M[..., 3]); zd = np.hypot(M[..., 0], M[..., 1])
for i, c in enumerate("uv"):
    for nm, x in (("24 h", zd), ("12 h", za)): print(c, nm, "year-mean size m/s at 36 44 52 60 64 km; rows lat 0 20 40 60 80 N"); [print("  ", " ".join("%5.1f" % x[:, i, list(z).index(k), 45 + n].mean() for k in (36e3, 44e3, 52e3, 60e3, 64e3))) for n in (0, 10, 20, 30, 40)]
print("share of tide power that follows the sun (24 h, 12 h):", [(M[..., k:k + 2] ** 2).sum() * 144 / (O[..., k:k + 2] ** 2).sum() for k in (0, 2)])
