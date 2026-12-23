"""E13b. Repair of w3_wave_wind.py: that run kept only rows with MERRA-2 up to 76 km (a third, no polar winter). Here levels stop at 72 km
and a missing level only drops its own band. Same rule, same split.
E13, NEW: wind waves measured by a thermometer. No instrument on disk gives instant winds at 40-76 km, but SABER sees temperature waves.
Gravity-wave theory ties them: wind variance per component = r (g / N)^2 var(T'/T), with r = 0.5 * kinetic / potential energy ratio.
T' = second difference over 4 km of T (same operator on wind), N from the mean column (10-degree band, month).
CLOSURE TEST on MERRA-2 (it has both): r fitted per 10 km band on 2016-19 from MERRA-2 T and winds, |lat| 20-80; predicted against true
small-scale wind sd on 2020-21, by band, latitude group and season. PASS (before the run): ratio predicted / true within 0.75-1.33 in at
least 80 % of the cells, and r between 0.3 and 1.5 in every band (theory: 0.5 for equal energies, about 0.8 for the usual 5/3 ratio).
Then SABER (instrument noise removed) gives the wind sd MERRA-2 is missing (derived number, not measured)."""
from common import *
from common import ZO, load, np, uf
BB = [(40, 46), (48, 56), (58, 66), (66, 72)]
zc = ZO[2:-2]


def d2(T):
    return T[:, :-4] - 2 * T[:, 2:-2] + T[:, 4:]


def parts(d):
    T, u, v = (d["X"][:, i, uf.OUT_K].astype(float) for i in range(3))
    ok = np.isfinite(T[:, :13]).all(1) & np.isfinite(u[:, :13]).all(1) & np.isfinite(d["y"]).all(1)
    d = {k: x[ok] for k, x in d.items()}; T, u, v = T[ok], u[ok], v[ok]
    lt = d["lat"].astype(float)
    _, key = np.unique((np.floor(lt / 10) * 100 + d["month"]).astype(int), return_inverse=True)
    nk = key.max() + 1

    def cell_mean(X):
        g = np.isfinite(X); Y = np.where(g, X, 0.0)
        return np.stack([np.bincount(key, Y[:, j], nk) / np.maximum(np.bincount(key, g[:, j], nk), 1) for j in range(X.shape[1])], 1)[key]

    base = cell_mean(T)
    N2 = 9.5 / base * (np.gradient(base, 2000.0, axis=1) + 0.0098)
    f = (9.5 / np.sqrt(np.clip(N2, 1e-4, 1e-3)) / base)[:, 2:-2]
    noise = np.interp(ZO, [60e3, 80e3], [1.0, 2.0]); nv = noise[:-4] ** 2 + 4 * noise[2:-2] ** 2 + noise[4:] ** 2

    def var(X):
        D = d2(X)
        return (D - cell_mean(D)) ** 2

    return dict(m=f ** 2 * var(T), s=f ** 2 * (var(d["y"]) - nv), w=0.5 * (var(u) + var(v)), lat=lt, mon=d["month"])


a, b = parts(load("saber", 2016, 2019)), parts(load("saber", 2020, 2021))
ql = lambda B: (zc >= B[0] * 1e3) & (zc <= B[1] * 1e3)
def mm(X, p, k, B):
    ok = np.isfinite(p['m'] + p['w'] + p['s'])
    return np.where(ok, X, np.nan)[k][:, ql(B)][ok[k][:, ql(B)]].mean()


mid = lambda p: (np.abs(p["lat"]) >= 20) & (np.abs(p["lat"]) <= 80)
r = [mm(a["w"], a, mid(a), B) / mm(a["m"], a, mid(a), B) for B in BB]
print("rows", len(a["lat"]), len(b["lat"]), "bands km", BB, " r per band", " ".join("%.2f" % x for x in r))
cells = []
for l0, l1 in ((20, 50), (50, 80)):
    for h in (1, -1):
        for s, ms in (("DJF", (11, 0, 1)), ("MAM", (2, 3, 4)), ("JJA", (5, 6, 7)), ("SON", (8, 9, 10))):
            k = (b["lat"] * h >= l0) & (b["lat"] * h < l1) & np.isin(b["mon"], ms)
            if k.sum() < 40:
                continue
            q = [np.sqrt(r[j] * mm(b["m"], b, k, B) / mm(b["w"], b, k, B)) for j, B in enumerate(BB)]
            cells += q
            print(f"  lat {l0}-{l1} {'N' if h > 0 else 'S'} {s} n {k.sum():4d} predicted / true sd", " ".join("%.2f" % x for x in q))
cells = np.array(cells)
print("share of cells within 0.75-1.33: %.2f" % np.mean((cells > .75) & (cells < 1.333)))
win = np.where(b["lat"] > 0, np.isin(b["mon"], (11, 0, 1)), np.isin(b["mon"], (5, 6, 7)))
for nm, k in (("20-80 all", mid(b)), ("|lat|<20", np.abs(b["lat"]) < 20), ("50-80 winter", (np.abs(b["lat"]) > 50) & win)):
    M_ = [mm(b["w"], b, k, B) for B in BB]
    S_ = [r[j] * mm(b["s"], b, k, B) for j, B in enumerate(BB)]
    print(nm, "second-difference wind sd per component m/s")
    print("   MERRA-2 true       ", " ".join("%5.1f" % np.sqrt(x) for x in M_))
    print("   implied by SABER T ", " ".join("%5.1f" % np.sqrt(max(x, 0)) for x in S_))
    print("   missing, as wave sd (second difference / sqrt 6)", " ".join("%5.1f" % np.sqrt(max(x - y, 0) / 6) for x, y in zip(S_, M_)))
