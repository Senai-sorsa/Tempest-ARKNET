"""Shared loaders for the error-anatomy diagnostics. Read-only on data/kit; 2024 rows of the old dev bench are dropped on load."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_exp as RE
K = os.path.join(ROOT, "data", "kit", "rebuild")
V, H, BAND = ("u", "v", "T"), np.asarray(EG.heights(), float), RE.BAND
SEEDS = (100, 200, 300)

def load(tag, seeds=SEEDS):
    p = "" if tag == "dev" else "b5_"
    c = pd.read_csv(f"{K}/{tag}_cases.csv"); k = (c.year <= 2023).to_numpy()
    def g(f):
        z = np.load(f"{K}/{f}.npz", allow_pickle=True); n = len(z["case"])
        # a file may hold every case or only the <= 2023 ones; align by case id, never by position
        pos = pd.Series(range(n), index=z["case"]).reindex(c.case[k]); assert pos.notna().all(), f
        i = pos.to_numpy(int); return {v: z[v][i].astype(np.float32) for v in V}
    y, cl = g(f"{tag}_truth"), g(f"{tag}_clim")
    X = [g(f"{p}gxs_lr4nf4k_s{s}") for s in seeds]
    c = c[k].reset_index(drop=True); assert c.year.max() <= 2023
    return c, y, cl, X

crps = EG.crps

def boot_idx(st, nb=200, seed=3):
    """station-block bootstrap as case weights (nb, n)"""
    u, inv = np.unique(st, return_inverse=True); r = np.random.default_rng(seed)
    w = np.stack([np.bincount(r.integers(0, len(u), len(u)), minlength=len(u)) for _ in range(nb)])
    return w[:, inv].astype(float)
