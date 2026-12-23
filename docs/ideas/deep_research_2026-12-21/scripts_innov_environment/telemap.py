"""Index response maps, stage 1. See innov_environment.md for the pass rule. Daily ERA5 store, points = bench stations' nearest + random ones.
One ridge per point and field with a common design matrix, so only X'Y per year group is needed. Files up to 2023 are opened for the lagged flow
patterns (inputs) only; every fit and every score here uses years <= 2021.
Blocks (each times 1, cos, sin of the year): S slow drivers + polar cap, I daily indices (5-day mean, 2-day gap), I0 same-day indices (reference),
P5 / P2 / P0: 20 patterns of the global flow, 5-day mean with gap 5 / 2, and same day (reference, not available in use)."""
import os, sys, time
sys.path[:0] = [os.getcwd()]
import numpy as np, pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.spatial import cKDTree
from tempest.geo import global_store as gs
from tempest.ingest import indices as IX
from tempest.ingest.fetch_global import CODE
from tempest.ingest.vortex import ad_table, ix_table, vd_table
OUT = sys.argv[1]; NP = int(sys.argv[2]); LEV = [850, 700, 500, 400, 300, 200, 100]; NPC = 20; t0 = time.time()
say = lambda *a: print(*a, f"[{time.time()-t0:.0f} s]", flush=True)
pts = gs.points(); la, lo = pts["lat"].astype(float), pts["lon"].astype(float)
xyz = lambda a, b: np.stack([np.cos(np.radians(a)) * np.cos(np.radians(b)), np.cos(np.radians(a)) * np.sin(np.radians(b)), np.sin(np.radians(a))], 1)
c = pd.concat([pd.read_csv(f"data/kit/rebuild/{t}_cases.csv") for t in ("dev", "b5")]); c = c[c.year <= 2023]; st = c.groupby("station")[["lat", "lon"]].first()
tree = cKDTree(xyz(la, lo)); si = tree.query(xyz(st.lat.to_numpy(), st.lon.to_numpy()))[1]; rng = np.random.default_rng(0)
rest = np.setdiff1d(np.arange(len(la)), si); pid = np.r_[si, rng.choice(rest, NP, replace=False)]; ns = len(si)
names = gs.months(1991, 2023); assert max(names) <= "2023-12"
def raw(d, k, l, p): s, o = CODE[k]; return d[k][:, l][..., p].astype(np.float32) * np.float32(s) + np.float32(o)
# pass 1: coarse flow, 10-degree cell means of z500, u850, u200
cell = (np.floor((la + 90) / 10).clip(0, 17) * 36 + np.floor(lo % 360 / 10)).astype(int); cu, ci = np.unique(cell, return_inverse=True); cn = np.bincount(ci)
fc, tm = [], []
for n in names:
    with np.load(f"{gs.STORE}/{n}.npz") as d:
        lv = list(d["pressure_level"]); tm.append(d["valid_time"].astype("datetime64[h]")); f = []
        for k, l in (("z", 500), ("u", 850), ("u", 200)):
            x = raw(d, k, lv.index(l), slice(None)); f.append(np.stack([np.bincount(ci, r, len(cu)) / cn for r in x]))
    fc.append(np.concatenate(f, 1).astype(np.float32))
fc = np.concatenate(fc); T = pd.DatetimeIndex(np.concatenate(tm)); say("coarse flow", fc.shape, str(T[0]), str(T[-1]))
w = 2 * np.pi * T.dayofyear.to_numpy() / 365.25; g = 2 * np.pi * T.hour.to_numpy() / 24; o = np.ones(len(T)); yr = T.year.to_numpy()
A = np.stack([o] + [q(k * w) for k in (1, 2, 3) for q in (np.cos, np.sin)] + [np.cos(g), np.sin(g)] + [a * b for a in (np.cos(g), np.sin(g)) for b in (np.cos(w), np.sin(w))] + [np.cos(2 * g), np.sin(2 * g)], 1)
fit = yr <= 2018; an = fc - A @ np.linalg.lstsq(A[fit], fc[fit], rcond=None)[0]; an /= an[fit].std(0) + 1e-6
an *= np.sqrt(np.tile(np.cos(np.radians((cu // 36) * 10 - 85.)), 3)); full = pd.DatetimeIndex(T.normalize()); s5 = pd.DataFrame(an, full).asfreq("D").rolling(5, min_periods=3).mean()
f5 = s5[s5.index.year <= 2018].dropna().to_numpy(); ev, U = np.linalg.eigh(f5.T @ f5 / len(f5)); U = U[:, ::-1][:, :NPC]; say("20 patterns hold %.2f of the 5-day variance" % (ev[::-1][:NPC].sum() / ev.sum()))
pc = lambda gap: s5.shift(gap).reindex(full).to_numpy() @ U; Pd = an @ U
day = full.strftime("%Y-%m-%d"); ser = lambda t, h="N": pd.Series({k[1]: v for k, v in t.items() if k[0] == h}).reindex(day).to_numpy(float)
I = np.stack([ser(ad_table(), "N"), ser(ad_table(), "S")] + [ser(ix_table(k)) for k in ("nao", "pna", "rmm1", "rmm2")], 1)
I0 = np.stack([ser(ad_table(window=2, gap=0), "N"), ser(ad_table(window=2, gap=0), "S")] + [ser(ix_table(k, window=2, gap=0)) for k in ("nao", "pna", "rmm1", "rmm2")], 1)
M = IX.load().loc[:"2023-12"]; mon = lambda s: s.reindex(T.to_period("M").to_timestamp()).to_numpy(float)
S = np.stack([mon(M[k]) for k in ("oni", "wwv", "qbo30", "qbo50")] + [ser(vd_table(), "N"), ser(vd_table(), "S"), yr + w / 6.283 - 2005], 1)
blocks = dict(S=S, I=I, I0=I0, P5=pc(5), P2=pc(2), P0=Pd); X, ix = [A], {"A": np.arange(A.shape[1])}; k = A.shape[1]; season = np.stack([o, np.cos(w), np.sin(w)], 1)
for b, v in blocks.items():
    say(b, "missing share %.4f" % np.isnan(v).mean()); m, s = np.nanmean(v[fit], 0), np.nanstd(v[fit], 0); v = np.nan_to_num((v - m) / s)
    X.append((v[:, :, None] * season[:, None]).reshape(len(v), -1)); ix[b] = np.arange(k, k + X[-1].shape[1]); k += X[-1].shape[1]
X = np.concatenate(X, 1).astype(np.float32); grp = np.where(yr <= 2018, ((yr - 1991) // 2) % 6, 6)
nf = 3 * len(LEV); XY = np.zeros((7, k, len(pid) * nf), np.float32); YY = np.zeros((7, len(pid) * nf)); XX = np.zeros((7, k, k)); a = 0
for n, t in zip(names, tm):                                          # pass 2
    q = slice(a, a + len(t)); a += len(t)
    if int(n[:4]) > 2021: continue
    with np.load(f"{gs.STORE}/{n}.npz") as d:
        lv = [list(d["pressure_level"]).index(l) for l in LEV]; y = np.concatenate([raw(d, v, lv, pid) for v in "uvt"], 1)    # (day, field, point)
    # a rough constant removed keeps float32 sums accurate
    y = y.reshape(len(t), nf, -1) - np.repeat([0., 0., 240.], len(LEV))[None, :, None].astype(np.float32); y = y.reshape(len(t), -1); f = grp[q][0]
    XY[f] += X[q].T @ y; YY[f] += (y.astype(float) ** 2).sum(0); XX[f] += X[q].T.astype(float) @ X[q]
say("sums done", XY.shape)
np.savez(OUT, XY=XY, YY=YY, XX=XX, pid=pid, ns=ns, st=np.array(st.index, str), lat=la[pid], lon=lo[pid], LEV=LEV, **{"ix_" + b: v for b, v in ix.items()}, X=X, T=T.values)
