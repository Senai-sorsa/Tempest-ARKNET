"""One quick CPU proxy: does a place-explicit (or lagged, or trend) driver response explain more of the profile anomaly than
drivers x functions of the inputs the generator already sees? ERA5 store rows <= 2021 only, six leave-five-years-out folds.

z = (level value - climatology mean) / climatology SD at 11 heights of u, v, T; second target l = log(z^2 + 0.05) (spread).
  P    : random-feature functions of the present place / season / hour inputs only (no driver)
  A    : P + drivers x (same functions)                      = what the slope network can form today
  A-tr : A without year and eesc (what the trend terms are worth)
  B    : A + climate-mode drivers x season x spherical harmonics = place-explicit response (lat / lon hidden from the net)
  K    : A + year and eesc x season x spherical harmonics     = place-explicit trend
  C    : A + lagged drivers x functions                      = QBO 30 / 50 hPa and ONI 3 and 6 months back
Penalties: A's block and the extra block have their own; per variable x band they are chosen on the OTHER five folds, and
"no extra block" is an allowed choice, so an extra arm cannot win by shrinking A's terms.
Score: change in out-of-fold squared error, %, CI by year bootstrap. CRPS change is about half of it.
"""
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.special import sph_harm_y

sys.path.insert(0, os.getcwd())
from tempest.generator.sample import to_physical
from tempest.geo import clim_global as cg
from tempest.geo.holdout import locked_mask
from tempest.ingest import indices
from tempest.ingest.vortex import ix_table
from tempest.scoring.score import physical_names

N = int(sys.argv[1]) if len(sys.argv) > 1 else 400_000
NF, L, HS = 160, 6, (100, 500, 2000, 4000, 6000, 8000, 10000, 13000, 15000, 17000, 18000)
BANDS = {"0-1": (0, 1), "1-5": (2, 3), "5-12": (4, 5, 6), "12-18": (7, 8, 9, 10)}
t0 = time.time()
rng = np.random.default_rng(0)
ov = np.load("data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz")
names = [str(x) for x in ov["cond_names"]]
base = np.load("data/train/rebuild_g4v3_1M.npz")
year = base["year"]
sel = np.sort(rng.choice(np.flatnonzero(year <= 2021), N, replace=False))
C = ov["cond"][sel].astype(np.float64)
times = base["row_time"][sel]
lat, lon = C[:, names.index("lat")], C[:, names.index("lon")]
keep = ~locked_mask(lat, lon)
sel, C, times, lat, lon = sel[keep], C[keep], times[keep], lat[keep], lon[keep]
yr = year[sel].astype(int)
assert yr.max() <= 2021
tg = base["target"][sel].astype(np.float32)
pn = physical_names()
cols = [pn.index(f"{v}_{h}") for v in "uvT" for h in HS]
tab = cg.load("models/global/clim_1deg_le2020.npz")
tcol = [[str(x) for x in tab["names"]].index(pn[c]) for c in cols]
Z = np.empty((len(sel), len(cols)), np.float32)
for i in range(0, len(sel), 25000):
    s = slice(i, i + 25000)
    mu, sd = cg.predict(tab, lat[s], lon[s], times[s])
    Z[s] = np.clip((to_physical(tg[s])[:, cols] - mu[:, tcol]) / sd[:, tcol], -8, 8)
del tg, tab
Y = np.concatenate([Z, np.log(Z * Z + 0.05)], 1)
print(f"{len(sel)} rows, z sd {Z.std():.2f}, {time.time() - t0:.0f} s", flush=True)

drv = ["oni", "wwv", "qbo30", "qbo50", "vf50", "ad", "year", "eesc"]
D = C[:, [names.index(k) for k in drv]]
day = pd.DatetimeIndex(times).strftime("%Y-%m-%d")
D = np.column_stack([D] + [pd.Series({k2[1]: v for k2, v in ix_table(k).items() if k2[0] == "N"}).reindex(day).fillna(0).to_numpy()
                           for k in ("nao", "pna", "rmm1", "rmm2")])
tbl = indices.load("data/raw/indices")
tt = pd.DatetimeIndex(times)
lag = np.column_stack([indices.at(tbl, tt - pd.DateOffset(months=m))[:, :3] for m in (3, 6)])
lag = np.where(np.isfinite(lag), lag, np.nanmean(lag, 0))
std = lambda x: (x - x.mean(0)) / (x.std(0) + 1e-9)
D, lag = std(D), std(lag)
drop = {"lat", "lon", "year", "eesc", "oni", "wwv", "qbo30", "qbo50", "vf50", "ad"}
S = np.clip(std(C[:, [i for i, k in enumerate(names) if k not in drop]]), -5, 5)
W = rng.normal(size=(S.shape[1], NF - 1)) * 1.5 / np.sqrt(S.shape[1])
F = np.column_stack([np.ones(len(S)), np.tanh(S @ W + rng.uniform(-1, 1, NF - 1))]).astype(np.float32)
th, ph = np.radians(90 - lat), np.radians(lon)
sh = []
for l_ in range(L + 1):
    for m in range(l_ + 1):
        y = sph_harm_y(l_, m, th, ph)
        sh += [y.real] + ([y.imag] if m else [])
sh = std(np.column_stack(sh)); sh[:, 0] = 1
doy = 2 * np.pi * tt.dayofyear.to_numpy() / 365.25
G = np.concatenate([sh, sh * np.cos(doy)[:, None], sh * np.sin(doy)[:, None]], 1).astype(np.float32)
D, lag = D.astype(np.float32), lag.astype(np.float32)
kr = lambda a, b: (a[:, :, None] * b[:, None, :]).reshape(len(a), -1)

nP, nA, nB, nC = NF, D.shape[1] * NF, D.shape[1] * G.shape[1], lag.shape[1] * NF
iP = np.arange(nP); iA = nP + np.arange(nA); iB = nP + nA + np.arange(nB); iC = nP + nA + nB + np.arange(nC)
isT = np.isin(np.arange(D.shape[1]), [drv.index("year"), drv.index("eesc")])
tA, tB = np.repeat(isT, NF), np.repeat(isT, G.shape[1])
arms = {"P": (iP[:0], iP[:0]), "A": (iA, iP[:0]), "A-tr": (iA[~tA], iP[:0]), "B": (iA, iB[~tB]), "K": (iA, iB[tB]), "C": (iA, iC)}
X = lambda s: np.concatenate([F[s], kr(D[s], F[s]), kr(D[s], G[s]), kr(lag[s], F[s])], 1)
p = nP + nA + nB + nC
trop = (np.abs(lat) < 25).astype(int)
fold = np.minimum((yr - 1991) * 6 // 31, 5)
XX, XY = np.zeros((6, p, p), np.float32), np.zeros((6, p, Y.shape[1]), np.float64)
for f in range(6):
    r = np.flatnonzero(fold == f)
    for i in range(0, len(r), 10000):
        q = r[i:i + 10000]; x = X(q)
        XX[f] += x.T @ x; XY[f] += x.T @ Y[q]
print(f"gram p={p}, {time.time() - t0:.0f} s", flush=True)
LA, LX = (1e4, 1e5, 1e6), (1e5, 1e6, 1e7)
LA, LX = [v * len(sel) / 4e5 for v in LA], [v * len(sel) / 4e5 for v in LX]
combos = {a: [(la, lx) for la in (LA if len(m) else [0]) for lx in (LX if len(e) else [0])] for a, (m, e) in arms.items()}
E = {(a, c): np.zeros((2, 31, Y.shape[1])) for a in arms for c in combos[a]}
for f in range(6):
    g, h, beta = XX.sum(0) - XX[f], XY.sum(0) - XY[f], {}
    for a, c in E:
        m, e = arms[a]
        ix = np.r_[iP, m, e]
        pen = np.r_[np.full(nP, 100.0), np.full(len(m), c[0]), np.full(len(e), c[1])]
        beta[a, c] = cho_solve(cho_factor(g[np.ix_(ix, ix)].astype(np.float64) + np.diag(pen), overwrite_a=True), h[ix]).astype(np.float32)
    r = np.flatnonzero(fold == f)
    for i in range(0, len(r), 10000):
        q = r[i:i + 10000]; x = X(q)
        for a in arms:
            xa = x[:, np.r_[iP, arms[a][0], arms[a][1]]]
            for c in combos[a]:
                np.add.at(E[a, c], (trop[q], yr[q] - 1991), (Y[q] - xa @ beta[a, c]) ** 2)
    print(f"fold {f} done, {time.time() - t0:.0f} s", flush=True)
ZONES = {'all': slice(None), 'tropics |lat| < 25': slice(1, 2)}
yf = np.minimum(np.arange(31) * 6 // 31, 5)
opts = {a: [(a, c) for c in combos[a]] + ([("A", c) for c in combos["A"]] if a in "BKC" else []) for a in arms}


def picked(a, cols_, zone):
    """Yearly squared error of arm a on these columns; each fold uses the option that is best on the other five."""
    e = np.stack([E[o][zone][:, :, cols_].sum((0, 2)) for o in opts[a]])
    return np.concatenate([e[np.argmin(e[:, yf != f].sum(1))][yf == f] for f in range(6)])


J = rng.integers(0, 31, (2000, 31))
nh = len(HS)
for zn, zone in ZONES.items():
    for part, off in (("mean of z", 0), ("log spread of z", 3 * nh)):
        for a, b in (("A", "P"), ("A", "A-tr"), ("B", "A"), ("K", "A"), ("C", "A")):
            out = []
            for vi, v in enumerate("uvT"):
                for bn, hs in BANDS.items():
                    c = [off + vi * nh + h for h in hs]
                    n, d = picked(a, c, zone), picked(b, c, zone)
                    bs = 100 * (n[J].sum(1) / d[J].sum(1) - 1)
                    out.append(f"{v} {bn} {100 * (n.sum() / d.sum() - 1):+.2f} [{np.percentile(bs, 2.5):+.2f},{np.percentile(bs, 97.5):+.2f}]")
            print(f"\n{zn}, {part}: {a} vs {b}, MSE change %\n  " + "\n  ".join(" | ".join(out[i:i + 4]) for i in range(0, 12, 4)), flush=True)
print(f"done {time.time() - t0:.0f} s")
