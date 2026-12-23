"""Items 2, 4 and 5 on the ERA5 store, rows <= 2021 only. Rewritten from scripts_features_derived/ridge_drivers.py.
z = (value - climatology mean) / climatology SD at 11 heights of u, v, T; l = log(z^2 + .05) is the spread target.
F = 160 random functions of the inputs the generator sees (no lat, lon, no slow driver). Arms (each block has its own penalty; per variable x band the
penalties are chosen on the OTHER five folds and "no extra block" is an allowed choice, so an extra arm cannot win by shrinking the shared terms):
  P  F                        A  P + 12 drivers x F                          (what the slope network can form)
  B  A + 10 modes x season x spherical harmonics, degree <= 6                (item 4)
  BQ A + 10 modes x 147 NEW random functions of the same inputs, Q A + 160 new functions (controls: the same number of columns, no place input)
  H1 A + tanh(lat/10) x F     H2 A + tanh(lat/10) x 12 drivers x 60 of F     (item 5: a sign-dependent mean, a sign-dependent response)
SPLIT year  : leave out 2-year blocks, 6 folds spread over 1991-2021
      cell  : the same years AND random 10-degree cells left out together (test rows: unseen years in unseen cells)
      region: the same years AND whole regions (120 degrees of longitude x hemisphere) left out together
Item 2 (SPLIT year): out-of-year against in-sample squared error of place-dependent slopes on the 7 slow drivers only.
Score: % change of squared error (CRPS change is about half); CI from 10-degree cells and, separately, from years.
Usage: s245_ridge.py N SPLIT [rotation]. Pass rule, item 4: B vs A AND B vs BQ CI (both kinds) below 0 with <= -0.4 % in u 12-18 and v 12-18 on cell AND region splits, no
band worse with CI above 0. Item 5: H1 vs Q or H2 vs A CI below 0 with <= -0.4 % in any u or v band on the cell split. Item 2: stop if the 17 km ratio is < 1.05."""
import os, sys, time
sys.path.insert(0, os.getcwd())
import numpy as np, pandas as pd, scipy.sparse as sp
from scipy.linalg import cho_factor, cho_solve
from scipy.special import sph_harm_y
from tempest.generator.sample import to_physical
from tempest.generator.train import _load_one
from tempest.geo import clim_global as cg
from tempest.geo.holdout import locked_mask
from tempest.ingest.vortex import ix_table
from tempest.scoring.score import physical_names
N, SPLIT, ROT = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0
NF, NH2, L, HS = 160, 60, 6, (100, 500, 2000, 4000, 6000, 8000, 10000, 13000, 15000, 17000, 18000)
BANDS = {"0-1": (0, 1), "1-5": (2, 3), "5-12": (4, 5, 6), "12-18": (7, 8, 9, 10)}
t0 = time.time(); rng = np.random.default_rng(0); say = lambda *a: print(*a, f"[{time.time()-t0:.0f} s]", flush=True)
ov, base = _load_one("data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz"), _load_one("data/train/rebuild_g4v3_1M.npz")
names = [str(x) for x in ov["cond_names"]]; year = np.asarray(base["year"]); sel = np.sort(rng.choice(np.flatnonzero(year <= 2021), N, replace=False))
C = np.asarray(ov["cond"][sel], np.float32); times = np.asarray(base["row_time"][sel]); lat, lon = (C[:, names.index(k)].astype(float) for k in ("lat", "lon"))
keep = ~locked_mask(lat, lon); sel, C, times, lat, lon = sel[keep], C[keep], times[keep], lat[keep], lon[keep]; yr = year[sel].astype(int); assert yr.max() <= 2021
pn = physical_names(); cols = [pn.index(f"{v}_{h}") for v in "uvT" for h in HS]; tab = cg.load("models/global/clim_1deg_le2020.npz"); tn = [str(x) for x in tab["names"]]; tcol = [tn.index(pn[c]) for c in cols]
Z = np.empty((len(sel), len(cols)), np.float32)
for i in range(0, len(sel), 25000):
    s = slice(i, i + 25000); mu, sd = cg.predict(tab, lat[s], lon[s], times[s]); Z[s] = np.clip((to_physical(np.asarray(base["target"][sel[s]], np.float32))[:, cols] - mu[:, tcol]) / sd[:, tcol], -8, 8)
z_ = lambda v, h: Z[:, "uvT".index(v) * len(HS) + HS.index(h)]; TURN = ((100, 500), (100, 2000), (500, 2000))   # turning product u_lo v_hi - v_lo u_hi, a joint moment
Y = np.concatenate([Z, np.log(Z * Z + 0.05), np.stack([np.clip(z_("u", a) * z_("v", b) - z_("v", a) * z_("u", b), -8, 8) for a, b in TURN], 1)], 1); tt = pd.DatetimeIndex(times); say(len(sel), "rows, z sd %.2f" % Z.std(), "years", yr.min(), yr.max())
drv = ["oni", "wwv", "qbo30", "qbo50", "vf50", "ad", "year", "eesc"]; day = tt.strftime("%Y-%m-%d"); std = lambda x: (x - x.mean(0)) / (x.std(0) + 1e-9)
D = std(np.column_stack([C[:, [names.index(k) for k in drv]]] + [pd.Series({k2[1]: v for k2, v in ix_table(k).items() if k2[0] == "N"}).reindex(day).fillna(0).to_numpy() for k in ("nao", "pna", "rmm1", "rmm2")]).astype(float)).astype(np.float32)
drop = {"lat", "lon", *drv}; use = [i for i, k in enumerate(names) if k not in drop]; say("place and season inputs:", len(use))
S = np.clip(std(C[:, use].astype(float)), -5, 5); W = rng.normal(size=(S.shape[1], NF - 1)) * 1.5 / np.sqrt(S.shape[1])
F = np.column_stack([np.ones(len(S)), np.tanh(S @ W + rng.uniform(-1, 1, NF - 1))]).astype(np.float32)
F2 = np.tanh(S @ (rng.normal(size=(S.shape[1], NF)) * 1.5 / np.sqrt(S.shape[1])) + rng.uniform(-1, 1, NF)).astype(np.float32); S = C = None
th, ph = np.radians(90 - lat), np.radians(lon % 360); sh = []
for l_ in range(L + 1):
    for m in range(l_ + 1): y = sph_harm_y(l_, m, th, ph); sh += [y.real] + ([y.imag] if m else [])
sh = std(np.column_stack(sh)); sh[:, 0] = 1; doy = 2 * np.pi * tt.dayofyear.to_numpy() / 365.25; G = np.concatenate([sh, sh * np.cos(doy)[:, None], sh * np.sin(doy)[:, None]], 1).astype(np.float32)
hem = np.tanh(lat / 10).astype(np.float32)[:, None]; kr = lambda a, b: (a[:, :, None] * b[:, None, :]).reshape(len(a), -1)
slow = [i for i, k in enumerate(drv) if k != "ad"]; mode = [i for i in range(D.shape[1]) if i not in (6, 7)]
X = lambda s: np.concatenate([F[s], kr(D[s], F[s]), kr(D[s][:, mode], G[s]), hem[s] * F[s], kr(D[s], hem[s] * F[s][:, :NH2]), F2[s], kr(D[s][:, mode], F2[s][:, :G.shape[1]])], 1)
n = np.cumsum([0, NF, D.shape[1] * NF, len(mode) * G.shape[1], NF, D.shape[1] * NH2, NF, len(mode) * G.shape[1]]); iP, iA, iB, iH1, iH2, iQ, iBQ = (np.arange(a, b) for a, b in zip(n[:-1], n[1:])); p = n[-1]; nil = iP[:0]
iS = iA[np.repeat(np.isin(np.arange(D.shape[1]), slow), NF)]
yf = lambda y: ((y - 1991) // 2) % 6
cell = (np.floor(lat / 10).astype(int) + 9) * 36 + np.floor(lon % 360 / 10).astype(int); cu, ci = np.unique(cell, return_inverse=True); zc = np.array([0 if c // 36 - 9 >= 2 else 1 if c // 36 - 9 >= -2 else 2 for c in cu])   # NH > 20, tropics, SH < -20
fy = yf(yr); sf = {"year": fy, "cell": np.random.default_rng(1).integers(0, 6, len(cu))[ci], "region": (np.floor(lon % 360 / 120).astype(int) % 3) + 3 * (lat < 0)}[SPLIT]; sf = sf if SPLIT == "year" else (sf + ROT) % 6
TX, TY = np.zeros((p, p), np.float32), np.zeros((p, Y.shape[1]))
for i in range(0, len(Y), 4000):
    q = np.arange(i, min(i + 4000, len(Y))); x = X(q); TX += x.T @ x; TY += x.T @ Y[q]
sc = len(Y) / 4e5; LA, LX = [v * sc for v in (1e4, 1e5, 1e6)], [v * sc for v in (1e4, 1e5, 1e6, 1e7)]; LS = [v * sc for v in (1e2, 1e3, 1e4, 1e5)]
arms = {"P": (nil, nil), "A": (iA, nil), "B": (iA, iB), "H1": (iA, iH1), "H2": (iA, iH2), "Q": (iA, iQ), "BQ": (iA, iBQ)}; say("gram", p, "test share %.3f" % ((fy == sf).mean()))
opts = [(a, la, lx) for a, (m, e) in arms.items() for la in (LA if len(m) else [0]) for lx in (LX if len(e) else [0])] + ([("S", l, 0) for l in LS] if SPLIT == "year" else []); arms["S"] = (iS, nil)
def solve(g, h, o):
    m, e = arms[o[0]]; ix = np.r_[iP, m, e]; pen = np.r_[np.full(NF, 100. * sc), np.full(len(m), o[1]), np.full(len(e), o[2])]
    return ix, cho_solve(cho_factor(g[np.ix_(ix, ix)].astype(np.float64) + np.diag(pen), overwrite_a=True), h[ix]).astype(np.float32)
def err(rows, beta):                                # squared error summed per cell and per year
    out = {o: (np.zeros((nc, Y.shape[1])), np.zeros((31, Y.shape[1]))) for o in beta}
    for i in range(0, len(rows), 4000):
        q = rows[i:i + 4000]; x = X(q); M, M2 = (sp.csr_matrix((np.ones(len(q)), (k[q], np.arange(len(q)))), (g_, len(q))) for k, g_ in ((ci, nc), (yr - 1991, 31)))
        for o, (ix, b) in beta.items(): e = ((Y[q] - x[:, ix] @ b) ** 2).astype(float); out[o][0][:] += M @ e; out[o][1][:] += M2 @ e
    return out
nc = len(cu); EC, EY = {o: np.zeros((6, nc, Y.shape[1])) for o in opts}, {o: np.zeros((31, Y.shape[1])) for o in opts}
for f in range(6):
    g, h = TX.copy(), TY.copy(); ho = np.flatnonzero((fy == f) | (sf == f))      # training rows = all rows minus the held-out ones
    for i in range(0, len(ho), 4000): x = X(ho[i:i + 4000]); g -= x.T @ x; h -= x.T @ Y[ho[i:i + 4000]]
    beta = {o: solve(g, h, o) for o in opts}; r = np.flatnonzero((fy == f) & (sf == f))
    for o, q in err(r, beta).items(): EC[o][f] += q[0]; EY[o] += q[1]
    say("fold", f, len(r))
FY = yf(np.arange(1991, 2022)); nh = len(HS); R1, R2 = rng.integers(0, nc, (1000, nc)), rng.integers(0, 31, (1000, 31))
def picked(a, c, zone):
    cand = [o for o in opts if o[0] == a or (a in ("B", "H1", "H2", "Q", "BQ") and o[0] == "A")]; e = np.stack([EC[o][:, zone][:, :, c].sum(2) for o in cand]); tot = e.sum(2); b = [int(np.argmin(tot.sum(1) - tot[:, f])) for f in range(6)]   # (option, fold, cell)
    ye = np.stack([EY[o][:, c].sum(1) for o in cand]); return sum(e[b[f], f] for f in range(6)), np.array([ye[b[FY[k]], k] for k in range(31)]), [cand[j][0] for j in b]
def line(a, b_, zone, off, years):
    for vi, v in enumerate("uvT"):
        out = []
        for bn, hs in BANDS.items():
            c = [off + vi * nh + h for h in hs]; (n1, y1, w), (n0, y0, _) = picked(a, c, zone), picked(b_, c, zone); P = lambda u, d, R: np.nanpercentile(100 * (u[R].sum(1) / d[R].sum(1) - 1), [2.5, 97.5])
            j = np.random.default_rng(2).integers(0, len(n1), (1000, len(n1))); lo, hi = P(n1, n0, j); s = f"{bn} {100*(n1.sum()/n0.sum()-1):+.2f} [{lo:+.2f},{hi:+.2f}]"
            if years: s += " y[%+.2f,%+.2f]" % tuple(P(y1, y0, R2))
            out.append(s + f" {sum(x == a for x in w)}/6")
        print(f"  {v} " + " | ".join(out), flush=True)
allz = np.ones(nc, bool)
print(f"\n{SPLIT}, turning product of z at (lower, upper) height, squared error %")
for zn, zz in (("all", allz), ("NH > 20", zc == 0), ("tropics", zc == 1), ("SH < -20", zc == 2)):
    for a, b_ in (("H1", "A"), ("H1", "Q"), ("B", "A")):
        t = []
        for k, hh in enumerate(TURN): (n1, _, w), (n0, _, _) = picked(a, [6 * nh + k], zz), picked(b_, [6 * nh + k], zz); j = np.random.default_rng(2).integers(0, len(n1), (1000, len(n1))); t.append("%s %+.2f [%+.2f,%+.2f] %d/6" % (hh, 100 * (n1.sum() / n0.sum() - 1), *np.percentile(100 * (n1[j].sum(1) / n0[j].sum(1) - 1), [2.5, 97.5]), sum(x == a for x in w)))
        print(f"  {zn}: {a} vs {b_} " + " | ".join(t))
print("  mean turning product by zone: " + " | ".join(zn + " " + " ".join("%+.3f" % v for v in Y[(np.abs(lat) > 20) & ((lat > 0) == p_)][:, 6 * nh:].mean(0)) for zn, p_ in (("NH", True), ("SH", False))), flush=True)
for part, off in (("mean of z", 0), ("log spread of z", 3 * nh)):
    for a, b_ in (("A", "P"), ("B", "A"), ("BQ", "A"), ("B", "BQ"), ("H1", "A"), ("Q", "A"), ("H1", "Q"), ("H2", "A")): print(f"\n{SPLIT}, {part}: {a} vs {b_}, squared error %, [cells] y[years], folds that picked the extra block"); line(a, b_, allz, off, True)
for z, zn in enumerate(("NH > 20", "tropics", "SH < -20")):
    for a, b_ in (("B", "A"), ("B", "BQ"), ("H1", "A"), ("H1", "Q"), ("H2", "A")): print(f"\n{SPLIT}, mean of z, {zn}: {a} vs {b_}"); line(a, b_, zc == z, 0, False)
if SPLIT == "year":
    beta = {o: solve(TX, TY, o) for o in opts if o[0] in "SP"}; IN = {o: q[1] for o, q in err(np.arange(len(Y)), beta).items()}
    print("\nItem 2: squared error out of year / in sample, 7 slow drivers x F, per penalty; last columns: gain of the slopes over P in sample and out of year, %")
    pk = next(o for o in opts if o[0] == "P")
    for o in [o for o in opts if o[0] in "SP"]:
        for vi, v in enumerate("uvT"):
            s = []
            for hh in (13000, 17000): c = vi * nh + HS.index(hh); a, b_ = EY[o][:, c], IN[o][:, c]; q = a[R2].sum(1) / b_[R2].sum(1); s.append(f"{hh//1000} km {a.sum()/b_.sum():.3f} [{np.percentile(q,2.5):.3f},{np.percentile(q,97.5):.3f}] in {100*(b_.sum()/IN[pk][:, c].sum()-1):+.1f} out {100*(a.sum()/EY[pk][:, c].sum()-1):+.1f}")
            c = [vi * nh + h for h in range(nh)]; print(f"  {o[0]} pen {o[1]/sc:.0e} {v} " + " | ".join(s) + f" | all heights {EY[o][:, c].sum()/IN[o][:, c].sum():.3f}", flush=True)
say("done")
