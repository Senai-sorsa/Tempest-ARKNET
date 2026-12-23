"""Third witness: does MERRA-2 minus ground lidar change in Aug 2004 like MLS minus SABER? Usage: brk_lidar.py <zm.npz>
Lidar nights within 1.5 days of a MERRA-2 file, mean over 2 km layers, 34-70 km; per site, before (2000..2004-07) and after (2005..2010).
RULE (before the run): confirmed if the site-weighted change by height has correlation >= .6 with the MLS minus SABER shape, 36-64 km, and at least 2 of 3 of the best-filled sites have a positive one."""
import sys, glob, os, numpy as np
from multiprocessing import Pool
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); Z = np.arange(34, 71, 2.)
def mer(a):
    import h5py
    f, la, lo = a
    with h5py.File(f, "r") as d:
        o = []
        for x, y in zip(la, lo):
            j = int(round((x + 90) / 2)); i = int(round((y + 180) / 2.5)) % 144; T, H, P = (d[v][0, :, j, i].astype(float) for v in ("T", "H", "PL")); T[T > 1e4] = np.nan; H = H / 1e3; s = np.argsort(H)
            o.append((np.interp(Z, H[s], T[s], left=np.nan, right=np.nan), np.interp(Z, H[s], np.log(P[s] / 100), left=np.nan, right=np.nan)))
    return o
if __name__ == "__main__":
    d = np.load(f"{ROOT}/data/raw/ndacc_lidar_T.npz"); t = d["time"]; st = d["prof_start"]; en = np.r_[st[1:], len(d["z_m"])]; z, T = d["z_m"] / 1e3, d["T_K"]
    F = {np.datetime64(f"{n[:4]}-{n[4:6]}-{n[6:8]}"): f for f in glob.glob(f"{ROOT}/data/raw/merra2_d6/*.nc4") for n in [os.path.basename(f)]}; K = np.array(sorted(F))
    ok = np.isfinite(d["lat"]) & np.isfinite(d["lon"]) & (t < np.datetime64("2011-01-01")) & ~((t >= np.datetime64("2004-08-01")) & (t < np.datetime64("2005-01-01"))); I, Q = [], []
    for i in np.where(ok)[0]:
        g = abs(K.astype("M8[m]") - t[i]).astype(int); k = g.argmin()
        if g[k] <= 2160: I.append(i); Q.append(K[k])
    I, Q = np.array(I), np.array(Q); uq = np.unique(Q); ix = [np.where(Q == q)[0] for q in uq]
    with Pool(5) as p: R = p.map(mer, [(F[q], d["lat"][I[i]], d["lon"][I[i]]) for q, i in zip(uq, ix)], chunksize=4)
    M, P, L = (np.full((len(I), len(Z)), np.nan) for _ in range(3))
    for i, r in zip(ix, R):
        for a, (m, p) in zip(i, r): M[a], P[a] = m, p
    for a, i in enumerate(I):
        zz, tt = z[st[i]:en[i]], T[st[i]:en[i]]; o = np.isfinite(tt) & (tt > 150) & (tt < 340); b = np.round((zz[o] - 34) / 2).astype(int)
        for k in range(len(Z)):
            q = b == k
            if q.any(): L[a, k] = tt[o][q].mean()
    D = M - L; D[abs(D) > 40] = np.nan; site = d["site"][I]; late = t[I] >= np.datetime64("2005-01-01"); mo = t[I].astype("M8[M]").astype(int) % 12
    c = np.load(sys.argv[1]); qq = abs(c["LAT"]) <= 50; ref = np.average(np.nanmean((c["mls"] - c["saber"])[:, qq], 0), 0, np.cos(np.radians(c["LAT"][qq]))); ref = np.interp(-np.nanmean(P, 0), -c["G"], ref)
    k = (Z >= 36) & (Z <= 64); W = []; print("z km       ", Z.astype(int)); print("MLS-SABER  ", ref.round(1)); G2 = lambda x: np.array([np.nanmean(x[:, j]) if np.isfinite(x[:, j]).sum() >= 15 else np.nan for j in range(len(Z))])
    for s in np.unique(site):
        a, b = (site == s) & ~late, (site == s) & late
        if min(a.sum(), b.sum()) < 25: print(s, "skipped", a.sum(), b.sum()); continue
        Mo = [m for m in range(12) if (a & (mo == m)).sum() >= 1 and (b & (mo == m)).sum() >= 1]; A, B = G2(D[a & np.isin(mo, Mo)]), G2(D[b & np.isin(mo, Mo)]); ch = B - A; o = k & np.isfinite(ch); se = np.sqrt(np.nanvar(D[a], 0) / a.sum() + np.nanvar(D[b], 0) / b.sum()); W.append((ch, 1 / se ** 2))
        print(f"{s} n {a.sum()}/{b.sum()} corr {np.corrcoef(ch[o], ref[o])[0,1]:+.2f}\n   before ", A.round(1), "\n   after  ", B.round(1), "\n   change ", ch.round(1), "\n   +-     ", se.round(1))
    C, V = np.stack([w[0] for w in W]), np.stack([w[1] for w in W]); V[~np.isfinite(C)] = 0; m = np.nansum(C * V, 0) / V.sum(0); o = k & np.isfinite(m)
    print("all sites  ", m.round(1), f"\ncorr with MLS-SABER 36-64 km {np.corrcoef(m[o], ref[o])[0,1]:+.2f}, slope {np.polyfit(ref[o], m[o], 1)[0]:.2f}")
