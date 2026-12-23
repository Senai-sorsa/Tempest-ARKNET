"""Did MERRA-2 take over the MLS height pattern when it began to use MLS T (Aug 2004)? Usage: brk.py <zm.npz>
MERRA-2 minus SABER, zonal mean T 50S-50N on ln p, same days: 2002-02..2004-07 against 2005-2007, month by month. Reference shape: MLS minus SABER 2004-21.
RULE (before the run): 'taken over' if the change by height has correlation >= .8 with the MLS minus SABER shape from 5 to 0.1 hPa and a slope >= .5."""
import sys, glob, os, numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4))
G = np.linspace(np.log(20.), np.log(.02), 47); LAT = np.arange(-50, 51, 5.)
def sab(f):
    d = np.load(f); la, T, L = d["lat"], d["T"].astype(float), d["lnp_hpa"].astype(float); up = np.gradient(la) > 0; b = np.round((la + 50) / 5).astype(int); P = np.full((len(T), 47), np.nan)
    for i in np.where(abs(la) <= 52)[0]:
        o = np.isfinite(T[i]) & np.isfinite(L[i])
        if o.sum() > 40: P[i] = np.interp(-G, -L[i][o], T[i][o], left=np.nan, right=np.nan)
    P[(P < 130) | (P > 340)] = np.nan
    return np.stack([np.mean([np.nanmean(P[(b == j) & (up == s)], 0) for s in (0, 1)], 0) for j in range(21)])
def mer(f):
    import h5py
    with h5py.File(f, 'r') as d:
        la = np.asarray(d["lat"][:]); T, p = (np.asarray(d[v][:, :, 20:71, ::4], float).mean((0, 3)) for v in ("T", "PL")); la = la[20:71]
    x = np.log(p / 100); out = np.stack([np.interp(-G, -x[:, j], T[:, j], left=np.nan, right=np.nan) if x[0, j] > x[-1, j] else np.interp(-G, -x[::-1, j], T[::-1, j], left=np.nan, right=np.nan) for j in range(len(la))], 0)
    return np.stack([np.interp(LAT, la, out[:, k]) for k in range(47)], 1)
def one(a): return sab(a[1]) , mer(a[0])
if __name__ == "__main__":
    J = []
    for f in sorted(glob.glob(f"{ROOT}/data/raw/merra2_d6/200[24-7]*.nc4") + glob.glob(f"{ROOT}/data/raw/merra2_d6/2003*.nc4")):
        n = os.path.basename(f)[:8]; t = np.datetime64(f"{n[:4]}-{n[4:6]}-{n[6:]}"); g = f"{ROOT}/data/raw/sat_d8/saber/{n[:4]}_{(t - np.datetime64(n[:4] + '-01-01')).astype(int) + 1:03d}.npz"
        if os.path.exists(g) and not np.datetime64("2004-08-01") <= t < np.datetime64("2005-01-01"): J.append((f, g, t))
    with Pool(5) as p: R = p.map(one, J, chunksize=4)
    t = np.array([j[2] for j in J]); mo = t.astype("M8[M]").astype(int) % 12; late = t >= np.datetime64("2005-01-01"); w = np.cos(np.radians(LAT))[:, None]
    X = np.stack([m - s for s, m in R]); D = np.array([np.nansum(x * w, 0) / np.sum(np.isfinite(x) * w, 0) for x in X])
    f = lambda e, r=None: np.nanmean([np.nanmean(D[(late == e) & (mo == m)], 0) for m in range(12) if ((late == e) & (mo == m)).any()], 0)
    a, b = f(False), f(True); z = np.load(sys.argv[1]); q = abs(z["LAT"]) <= 50; ref = np.average(np.nanmean((z["mls"] - z["saber"])[:, q], 0), 0, np.cos(np.radians(z["LAT"][q])))
    print("days before", (~late).sum(), "after", late.sum()); print("   hPa  MERRA2-SABER before  after  change | MLS-SABER")
    for k in range(4, 40, 2): print(f"{np.exp(G[k]):7.3f} {a[k]:+8.2f} {b[k]:+8.2f} {b[k]-a[k]:+8.2f} | {ref[k]:+6.2f}")
    k = (G <= np.log(5)) & (G >= np.log(.1)); c = (b - a)[k]; r = ref[k]
    print(f"5-0.1 hPa: corr of change with MLS-SABER {np.corrcoef(c, r)[0,1]:.2f}, slope {np.polyfit(r, c, 1)[0]:.2f}; rms of MERRA2-SABER before {np.sqrt(np.mean(a[k]**2)):.2f} after {np.sqrt(np.mean(b[k]**2)):.2f} K; corr of 'after' with MLS-SABER {np.corrcoef(b[k], r)[0,1]:.2f}")
