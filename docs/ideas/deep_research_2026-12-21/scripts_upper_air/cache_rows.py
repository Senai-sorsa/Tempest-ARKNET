"""Small caches of balloon rows matched to DEV (2022-23) and b5 (2019-21) cases, plus 50 station-climatology tops (<= 2020 soundings).
strat_rows.npz is STREAMED one height at a time (14 MB) and only picked rows are kept (never the whole array in memory, so no .ramlock).
Picked rows are <= 2023 by construction (asserted); 2024-25 rows pass through the decompressor and are dropped unseen.
Usage: cache_rows.py <cache dir>"""
import os, sys, zipfile, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import strat_ext as SE, v3_u2_strat_e2e as U
from tempest.output.strat_ext import EXT_M, VARS
out = sys.argv[1]; M = 50; F = "data/train/strat_rows.npz"
z = np.load(F); d = {k: z[k] for k in ("time", "st", "station", "lat", "lon", "elev")}; Hh = z["heights"]
yr = d["time"].astype("datetime64[Y]").astype(int) + 1970; days = d["time"].astype("datetime64[D]").astype(np.int64)
mo = d["time"].astype("datetime64[M]").astype(int) % 12; hr = (d["time"].astype("datetime64[h]").astype(np.int64) % 24)
S = {}; old = np.flatnonzero(yr <= 2020); old = old[np.argsort(d["st"][old], kind="stable")]; so = d["st"][old]
for nm, ys in (("dev", (2022, 2023)), ("b5", (2019, 2020, 2021))):
    c = pd.read_csv(os.path.join(U.REB, nm + "_cases.csv")); ri = U.match(d, c)
    k = np.flatnonzero(c.year.isin(ys).to_numpy() & (ri >= 0)); r = ri[k]; assert set(yr[r]) <= set(ys)
    rng = np.random.default_rng(3); pool = np.full((len(k), 4 * M), -1)
    for i, j in enumerate(r):
        q = old[slice(*np.searchsorted(so, [d["st"][j], d["st"][j] + 1]))]; q = q[(mo[q] == mo[j]) & (np.abs((hr[q] - hr[j] + 12) % 24 - 12) <= 2) & (np.abs(days[q] - days[j]) > 20)]
        q = rng.permutation(q)[:4 * M]; pool[i, :len(q)] = q
    S[nm] = (c, k, r, pool); print(nm, len(k), "matched", flush=True)
need = np.unique(np.concatenate([np.r_[s[2], s[3].ravel()] for s in S.values()])); need = need[need >= 0]; assert yr[need].max() <= 2023
cols = [int(np.flatnonzero(Hh == h)[0]) for h in list(SE.COND) + list(EXT_M)]; X = {}
for v in VARS:
    with zipfile.ZipFile(F).open(v + ".npy") as f:
        np.lib.format.read_magic(f); sh, fo, dt = np.lib.format.read_array_header_1_0(f); assert fo and dt.itemsize == 2 and sh == (len(yr), len(Hh))
        res = np.empty((len(need), len(cols)), "f4")
        for j in range(sh[1]):                                   # stored height by height
            b = np.frombuffer(f.read(2 * sh[0]), dt)[need].astype("f4")
            if j in cols: res[:, cols.index(j)] = np.where(b == SE.MISSING, np.nan, b / 10)
    X[v] = res; print(v, "streamed", flush=True)
for nm, (c, k, r, pool) in S.items():
    g = np.searchsorted(need, r); fin = np.all([np.isfinite(X[v][g, :3]).all(1) for v in VARS], 0); k, r, pool, g = k[fin], r[fin], pool[fin], g[fin]
    ct = {v: np.full((len(k), M, 3), np.nan, "f4") for v in VARS}
    for i in range(len(k)):
        q = np.searchsorted(need, pool[i][pool[i] >= 0]); q = q[np.all([np.isfinite(X[v][q, :3]).all(1) for v in VARS], 0)][:M]
        if len(q) == M:
            for v in VARS: ct[v][i] = X[v][q, :3]
    np.savez(os.path.join(out, f"rows_{nm}.npz"), idx=k, time=d["time"][r], lat=d["lat"][r], lon=d["lon"][r], elev=d["elev"][r],
             **{v + "_c": X[v][g, :3] for v in VARS}, **{v + "_e": X[v][g, 3:] for v in VARS}, **{v + "_k": ct[v] for v in VARS})
    print(nm, len(k), "cases with a full 16-18 km balloon,", c.station.iloc[k].nunique(), "stations; climatology top for", int(np.isfinite(ct["T"][:, 0, 0]).sum()), flush=True)
