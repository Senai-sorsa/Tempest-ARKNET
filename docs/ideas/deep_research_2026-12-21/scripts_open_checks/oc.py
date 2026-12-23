"""Shared helpers for scripts_open_checks. DEV rows after 2023 are dropped on load."""
import os, sys
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd(), "scripts/global"]
from tempest.profiles.to_heights import HEIGHTS
K = "data/kit/rebuild/"; H = np.asarray(HEIGHTS, float); V = ("u", "v", "T")
BAND = {"0-1": H <= 1000, "1-5": (H > 1000) & (H <= 5000), "5-12": (H > 5000) & (H <= 12000), "12-18": H > 12000}

def cases(tag):
    c = pd.read_csv(K + tag + "_cases.csv"); k = (c.year <= (2021 if tag == "b5" else 2023)).to_numpy(); return c[k].reset_index(drop=True), k

def load(name, k, allc):
    z = np.load(K + name + ".npz"); assert list(z["case"]) == allc, name
    return {v: z[v][k].astype(np.float32) for v in V}

def truth(tag, k):
    z = np.load(K + tag + "_truth.npz"); return {v: z[v][k].astype(np.float32) for v in V}

def crps(x, y):
    """fair CRPS, (n, m, L), (n, L) -> (n, L)"""
    x = np.sort(x, 1); m = x.shape[1]; w = (2 * np.arange(1, m + 1) - m - 1).astype(np.float32)[None, :, None]
    return np.abs(x - y[:, None]).mean(1) - (w * x).sum(1) / (m * (m - 1))

class Boot:
    def __init__(s, g, n=2000, seed=0):
        s.u, s.i = np.unique(g, return_inverse=True); s.R = np.random.default_rng(seed).integers(0, len(s.u), (n, len(s.u)))
    def ratio(s, a, b):
        """% change of sum a over sum b, with bootstrap replicates"""
        ok = np.isfinite(a) & np.isfinite(b); A, B = (np.bincount(s.i[ok], q[ok].astype(float), len(s.u)) for q in (a, b))
        return 100 * (A.sum() / B.sum() - 1), 100 * (A[s.R].sum(1) / B[s.R].sum(1) - 1)
    def fmt(s, a, b):
        p, r = s.ratio(a, b); return f"{p:+.2f} [{np.percentile(r, 2.5):+.2f},{np.percentile(r, 97.5):+.2f}]"
