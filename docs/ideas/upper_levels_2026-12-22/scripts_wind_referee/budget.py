"""Where does the T error above 34 km still sit? Usage: budget.py   (SABER rows 2016-21, F1a mean + the height curve of s1.177; nothing fitted here, no pass rule: a measurement)
Pair products of errors e_i e_j give each part without noise bias:
 small  = var - cov of pairs on one day < 600 km apart (small waves + instrument noise; nobody can forecast it from the state)
 wave   = that cov - cov of pairs on one day at the same latitude (+-2.5) but >= 60 deg of longitude apart (planetary waves + weather)
 day    = that cov - cov of pairs at the same latitude and month but >= 1 year apart (zonal-mean state of that week/year)
 fixed  = cov of pairs same latitude and month, other year (a plain climatological mistake: free to fix)
In % of the error variance, by |lat| zone x half-year and 10 km band. mean = all."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import load, predict, np, ZO
d = load("saber", 2016, 2021); n = len(d["lat"]); mu, sd = predict(d)[1:]; H = ZO / 1e3
z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "curve_fit.npz")); cz = z["z"] / (1e3 if z["z"].max() > 1000 else 1); cv = np.interp(H, cz, z["curve"])
E = d["y"] - mu[:, 0]; print("rows", n, "curve", cv.round(1)[::3]); print("mean error as is", np.nanmean(E, 0).round(1)[::3], "after curve (sign +)", np.nanmean(E - cv, 0).round(1)[::3])
if np.nanmean((E - cv) ** 2) > np.nanmean((E + cv) ** 2): cv = -cv; print("curve sign flipped")
E = E - cv; la, lo, day, mo, yr = d["lat"].astype(float), d["lon"].astype(float), d["day"].astype(int), d["month"].astype(int), d["year"].astype(int); rng = np.random.default_rng(0)
bn = np.floor((la + 90) / 5).astype(int); BD = [(36, 46), (46, 56), (56, 66), (66, 77)]; IB = [np.where((H >= a) & (H < b))[0] for a, b in BD]
def pairs(key, k):
    """random pairs that share key"""
    o = np.argsort(key, kind="stable"); s = key[o]; st = np.searchsorted(s, s); en = np.searchsorted(s, s, "right"); A, Bq = [], []
    for _ in range(k): j = st + (rng.random(n) * (en - st)).astype(int); A.append(o); Bq.append(o[j])
    a, b = np.concatenate(A), np.concatenate(Bq); m = a != b; return a[m], b[m]
def dist(a, b):
    r = np.radians; return 6371 * np.arccos(np.clip(np.sin(r(la[a])) * np.sin(r(la[b])) + np.cos(r(la[a])) * np.cos(r(la[b])) * np.cos(r(lo[a] - lo[b])), -1, 1))
a1, b1 = pairs(day * 40 + bn, 30); D = dist(a1, b1); dl = abs((lo[a1] - lo[b1] + 180) % 360 - 180); near = D < 600; far = dl >= 60; pn, pf = (a1[near], b1[near]), (a1[far], b1[far]); a2, b2 = pairs(mo * 40 + bn, 12); m = yr[a2] != yr[b2]; py = (a2[m], b2[m]); print("pairs near", near.sum(), "far", far.sum(), "other year", m.sum())
zn = np.digitize(abs(la), [25, 50]); hf = np.isin((mo + 6 * (la < 0)) % 12, [10, 11, 0, 1, 2, 3])
def cov(p, q, l): k = q[p[0]]; x = E[p[0][k]][:, l] * E[p[1][k]][:, l]; return np.nanmean(x)
print("\nzone            band    rms K | small  wave   day  fixed  (% of variance) | near pairs")
for nm, q in [("all", np.ones(n, bool))] + [(f"{['0-25', '25-50', '50-90'][a]} {'winter' if h else 'summer'}", (zn == a) & (hf == h)) for a in range(3) for h in (1, 0)]:
    for (u, v), l in zip(BD, IB):
        V = np.nanmean(E[q][:, l] ** 2); cn, cf, cy = cov(pn, q, l), cov(pf, q, l), cov(py, q, l); print(f"{nm:14s} {u}-{v} {V**.5:6.1f} | " + " ".join("%5.0f" % (100 * x / V) for x in (V - cn, cn - cf, cf - cy, cy)) + f" | {q[pn[0]].sum()}")
