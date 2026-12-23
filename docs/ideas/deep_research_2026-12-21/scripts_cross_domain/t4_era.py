"""Training balloons: is vertical roughness a function of year (reporting resolution)? Same DEV stations only, plus the DEV truth."""
from common import *
np.set_printoptions(linewidth=230, precision=2, suppress=True)
yr, rp = np.asarray(mm(BASE, "year")), np.asarray(mm(BASE, "row_point")); t, cond = mm(BASE, "target"), mm(BASE, "cond"); nm = list(np.load(BASE)["cond_names"])
print(nm[:6]); ct, y0 = bench("dev_truth"); st = np.array([a.split("|")[0] for a in ct]); print("DEV case example", ct[0])
B = {"0.3-1": (5, 8), "1-5": (8, 17), "5-11": (17, 29), "11-15.5": (29, 38), "15.5-18": (38, 43)}
curv = lambda x: np.abs(np.diff(x, 2, axis=-1))                 # 0 wherever three levels lie on a straight line
rng = np.random.default_rng(0)
def rows(a, lab):                                              # a (n, 3, 44) as steps
    for k, v in enumerate("uvT"):
        d = a[:, k]; ok = np.isfinite(d).all(1); d = d[ok]
        if len(d) < 30: continue
        c = np.abs(np.diff(d, axis=-1)); s = np.abs(d)
        print(f"  {lab:12s} {v} n{len(d):6d} ", "  ".join(f"{b}: med|step| {np.median(s[:, i:j]):.2f} straight {np.mean(c[:, i:j-1] < .05):.2f}" for b, (i, j) in B.items()))
edges = [(1900, 1989), (1990, 1994), (1995, 1999), (2000, 2004), (2005, 2009), (2010, 2014), (2015, 2018), (2019, 2021)]
print("years", yr.min(), yr.max(), "rows per bin", [(e, int(((yr >= e[0]) & (yr <= e[1])).sum())) for e in edges])
def take(m, n=4000):
    r = np.flatnonzero(m); r = np.sort(rng.choice(r, min(n, len(r)), replace=False)); a = np.asarray(t[r], np.float32); return np.stack([a[:, k * 44 + 1:k * 44 + 44] for k in range(3)], 1)
print("ALL stations, by period")
for e in edges:
    m = (yr >= e[0]) & (yr <= e[1])
    if m.sum() > 200: rows(take(m), f"{e[0]}-{e[1]}")
print("DEV truth"); rows(np.stack([np.diff(y0[v], axis=-1) for v in "uvT"], 1), "DEV 2022-23")
print("b5 truth 2019-21"); cb, yb = bench("b5_truth"); rows(np.stack([np.diff(yb[v], axis=-1) for v in "uvT"], 1), "b5 19-21")
# spread between stations in the straight-line share, 2015-21
m = np.flatnonzero(yr >= 2015); u, i = np.unique(rp[m], return_inverse=True); r = np.sort(rng.choice(len(m), min(60000, len(m)), replace=False)); a = np.asarray(t[m[r]], np.float32)
c = (np.abs(np.diff(a[:, 45:88], axis=-1))[:, 29:42] < .05).mean(1); g = np.bincount(i[r], c, len(u)) / np.maximum(np.bincount(i[r], minlength=len(u)), 1); n = np.bincount(i[r], minlength=len(u)); g = g[n > 20]
print("stations", len(g), "v 11-18 km straight share quantiles 5,25,50,75,95:", np.quantile(g, [.05, .25, .5, .75, .95]))
