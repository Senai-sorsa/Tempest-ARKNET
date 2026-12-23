"""Row independence in the fine-tune table (<= 2021 only). Usage: ess.py TABLE.npz"""
import sys, json, numpy as np
from tempest.generator.train import load_npz
d = load_npz(sys.argv[1])
print({k: (getattr(d[k], 'shape', None), str(d[k].dtype)) for k in d})
yr = np.asarray(d["year"]).astype(int); ok = yr <= 2021
print("rows", len(yr), "<=2021", ok.sum(), "year min/max used", yr[ok].min(), yr[ok].max(), "rows <1991:", (yr[ok] < 1991).sum())
y, c = np.unique(yr[ok], return_counts=True); print(dict(zip(y.tolist(), c.tolist())))
n = [str(x) for x in d["cond_names"]]; C = d["cond"]
g = lambda k: np.asarray(C[:, n.index(k)], np.float64)[ok]
lat, lon, hs, hc, ds, dc = (g(k) for k in ("lat", "lon", "hour_sin", "hour_cos", "doy_sin", "doy_cos"))
doy = np.mod(np.arctan2(ds, dc) / (2*np.pi) * 365.25, 365.25); hr = np.mod(np.arctan2(hs, hc)/(2*np.pi)*24, 24)
Y = yr[ok]; G = np.asarray(d["row_group"])[ok] if "row_group" in d else np.zeros(len(Y), int)
day = Y*366 + np.floor(doy + 1e-3).astype(int)
site = np.unique(np.round(np.c_[lat, lon], 2), axis=0, return_inverse=True)[1].ravel()
u = lambda *a: len(np.unique(np.stack(a, 1), axis=0))
print("ALL sites", len(np.unique(site)), "site-days", u(site, day), "days", len(np.unique(day)), "14d blocks", len(np.unique(day//14)), "years", len(np.unique(Y)))
T = d["target"]; tn = [str(x) for x in d["target_names"]]; res = {}
print("targets", tn[:2], tn[44:46], tn[88:90])
nh = 44
def lev(v, j):   # physical level = cumsum of the height differences
    s = v*nh; out = np.zeros(ok.sum())
    for a in range(s, s+j+1): out += np.asarray(T[:, a], np.float64)[ok]
    return out
from tempest.generator.train import HEIGHTS
H = np.asarray(HEIGHTS); J = [int(np.argmin(abs(H-z))) for z in (500, 3000, 9000, 15000)]
cols = {f"{v}{H[j]:.0f}": lev(i, j) for i, v in enumerate("uvT") for j in J}
for gg in [None] + sorted(np.unique(G).tolist()):
    m = np.ones(len(Y), bool) if gg is None else G == gg
    if gg is not None: print(f"group {gg}: rows {m.sum()} sites {len(np.unique(site[m]))} site-days {u(site[m], day[m])} days {len(np.unique(day[m]))} years {len(np.unique(Y[m]))} rows/site-day {m.sum()/u(site[m], day[m]):.2f}")
# anomaly = level minus site x month mean; then share of its variance that is common to a site-month-year block / a site-day
mo = (doy // 30.44).astype(int).clip(0, 11)
def codes(*a): return np.unique(np.stack(a, 1), axis=0, return_inverse=True)[1].ravel()
def icc(x, k):   # one-way ANOVA intraclass correlation and mean cluster size n0
    n_ = np.bincount(k).astype(float); mu = np.bincount(k, x)/n_; N, K = len(x), len(n_)
    msb = (n_*(mu-x.mean())**2).sum()/(K-1); msw = ((x-mu[k])**2).sum()/(N-K); n0 = (N-(n_**2).sum()/N)/(K-1)
    r = (msb-msw)/(msb+(n0-1)*msw); nd = (n_**2).sum()/N
    return r, nd, N/(1+(nd-1)*max(r, 0))
sm = codes(site, mo)
blocks = {"site-day": codes(site, day), "site-14d": codes(site, day//14), "site-year": codes(site, Y), "all-day": codes(day), "year": codes(Y)}
for name, x in cols.items():
    a = x - (np.bincount(sm, x)/np.bincount(sm))[sm]
    print(f"{name:8s} sd {a.std():6.2f} " + "  ".join("%s icc %.3f neff %.0f" % (b, *[icc(a, k)[i] for i in (0, 2)]) for b, k in blocks.items()), flush=True)
