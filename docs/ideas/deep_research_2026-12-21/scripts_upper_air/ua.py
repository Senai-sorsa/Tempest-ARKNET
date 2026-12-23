"""Shared loader: cached balloon rows (cache_rows.py) + model members -> matched cases; strat_v2_fit2021 draws on CPU."""
import os, sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global", "docs/ideas/deep_research_2026-12-21/scripts_verify_post_stack"]
import strat_ext as SE
from tempest.output.strat_ext import EXT_M, VARS, StratExt
import common as PS
H = PS.H; IC = [int(np.flatnonzero(H == h)[0]) for h in (16000, 17000, 18000)]; ZU = np.r_[16000., 17000, 18000, EXT_M]
CACHE = r"C:\Users\Senai\AppData\Local\Temp\claude\s\635688087704\scratchpad"
B = "data/kit/rebuild/"; EXT = StratExt("models/global/strat_v2_fit2021"); TAB = SE.qbo_table()
BENCH = {"dev": "lr4nf4k_msw3%s_lqm70s50_sshigh_uv.npz", "b5": "b5_lr4nf4k_msw3%s.npz"}
def rows(nm):
    """cases (one row per matched balloon) with station, lat ...; otop, oext, clim top dicts; idx into the bench"""
    z = np.load(os.path.join(CACHE, f"rows_{nm}.npz")); c = pd.read_csv(B + nm + "_cases.csv").iloc[z["idx"]].reset_index(drop=True)
    c["t"] = z["time"]; c["elev_"] = z["elev"]; assert c.year.max() <= 2023
    return c, z["idx"], {v: z[v + "_c"].astype(float) for v in VARS}, {v: z[v + "_e"].astype(float) for v in VARS}, {v: z[v + "_k"].astype(float) for v in VARS}
def members(nm, s, idx, name=None):
    """full 0-18 km members {v: (n, 100, 44)} of the matched cases"""
    m = np.load(B + (name or BENCH[nm] % s)); assert (m["case"][idx].astype(str) == pd.read_csv(B + nm + "_cases.csv").case.to_numpy(str)[idx]).all()
    return {v: m[v][idx].astype(float) for v in VARS}
def ext(c, top, seed):
    """top {v: (n, M, 3)} -> {v: (n, M, 14)}; the same seed gives the same noise to the same member slot"""
    n, M = top["T"].shape[:2]; r = lambda x: np.repeat(np.asarray(x), M)
    s = SE.sample_ext(EXT, r(c.lat), r(c.lon), r(c.t), r(c.elev_), {v: top[v].reshape(n * M, 3) for v in VARS}, TAB, seed=seed)
    return {v: np.asarray(s[v]).reshape(n, M, -1) for v in VARS}
BD = {"19-22": (19000, 22000), "23-26": (23000, 26000), "27-30": (27000, 30000), "32-34": (32000, 34000)}
def band(x, b): z0, z1 = BD[b]; return np.nanmean(np.where(np.isfinite(x), x, np.nan)[:, (EXT_M >= z0) & (EXT_M <= z1)], 1)
def bootci(f, st, nb=500, seed=0):
    """f(index array of cases) -> array; station bootstrap 95 % range"""
    us, gi = np.unique(st, return_inverse=True); by = [np.flatnonzero(gi == i) for i in range(len(us))]; R = np.random.default_rng(seed)
    return np.nanpercentile([f(np.concatenate([by[j] for j in R.integers(0, len(us), len(us))])) for _ in range(nb)], [2.5, 97.5], axis=0)
def cr(t, o):
    """CRPS of members t (n, m[, k]) against o (n[, k]); same estimator as PS.cr, which takes no height axis"""
    m = t.shape[1]; w = (2 * np.arange(1, m + 1) - m - 1).reshape((1, m) + (1,) * (t.ndim - 2))
    return np.where(np.isfinite(o), np.abs(t - o[:, None]).mean(1) - (np.sort(t, 1) * w).sum(1) / m ** 2, np.nan)
