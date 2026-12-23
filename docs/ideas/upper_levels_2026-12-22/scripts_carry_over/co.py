"""Shared loaders for the carry_over scripts: cached balloon columns, recipe members, strat_v2_fit2021 draws, scores."""
import os, sys, numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
CACHE = os.environ["CO_CACHE"]
sys.path[:0] = [".", "scripts/global", "docs/ideas/deep_research_2026-12-21/scripts_upper_air", "docs/ideas/deep_research_2026-12-21/scripts_verify_post_stack"]
import ua; from ua import VARS, EXT_M, IC, H, ext, bootci, cr, TAB, SE, EXT
ua.CACHE = CACHE
Z = np.r_[np.arange(10, 31), 32, 34].astype(float); MISS = -32768; E = len(EXT_M); ZE = EXT_M / 1000; I18 = 8
from tempest.ingest.igra_to_heights import MISSING
def dec(A):
    x = A.astype("f4"); x[A == MISSING] = np.nan; x[:, :3] /= 10; x[:, 3] /= 2000; return x
def big(kind, cmp_only=None):
    """-> dict A (n, 4 [u v T lnp], 23 heights 10-34 km), t, s, lat, lon, elev"""
    p = [np.load(os.path.join(CACHE, f"co_{i}.npz")) for i in range(4)]
    d = {k: np.concatenate([q[f"{kind}_{k}"] for q in p]) for k in ("A", "t", "s", "lat", "lon", "elev", "cmp")}
    if cmp_only is not None: d = {k: v[d["cmp"] == cmp_only] for k, v in d.items()}
    yr = d["t"].astype("datetime64[Y]").astype(int) + 1970; assert yr.max() <= {"fit": 2018, "val": 2021, "b5": 2021, "dev": 2023}[kind]
    d["A"] = dec(d["A"]); return d
def cases(nm, s="a"):
    """cases c, members X {v: (n, 100, 44)}, top {v: (n, 100, 3)}, balloon top ot, balloon ext oe, balloon column B (n, 4, 23)"""
    c, ix, ot, oe, _ = ua.rows(nm); X = ua.members(nm, s, ix); d = big(nm); key = {(a, b): i for i, (a, b) in enumerate(zip(d["s"], d["t"].astype("datetime64[h]")))}
    j = np.array([key.get((a, b), -1) for a, b in zip(c.station, c.t.to_numpy().astype("datetime64[h]"))]); B = np.where((j >= 0)[:, None, None], d["A"][j], np.nan)
    return c.reset_index(drop=True), X, {v: X[v][:, :, IC] for v in VARS}, ot, oe, B
def clim_cols(c, F, M=100, seed=0, win=30):
    """(n, M, 4, 23) real <= 2018 balloon columns of the same station, day of year within `win`, launch hour within 3 h"""
    R = np.random.default_rng(seed); out = np.full((len(c), M, 4, 23), np.nan, "f4"); by = {s: np.flatnonzero(F["s"] == s) for s in np.unique(c.station)}
    dy = pd.DatetimeIndex(F["t"]).dayofyear.to_numpy(); hr = pd.DatetimeIndex(F["t"]).hour.to_numpy(); ct = pd.DatetimeIndex(c.t)
    for i in range(len(c)):
        q = by[c.station[i]]; a = np.abs((dy[q] - ct.dayofyear[i] + 183) % 366 - 183) <= win; h = np.abs((hr[q] - ct.hour[i] + 12) % 24 - 12) <= 3; k = q[a & h]
        if len(k) < 30: k = q[a]
        if len(k) >= 30: out[i] = F["A"][R.choice(k, M, replace=len(k) < M)]
    return out
def boots(st, nb=1000):
    us, gi = np.unique(st, return_inverse=True); R = np.random.default_rng(0).integers(0, len(us), (nb, len(us)))
    def ch(a, b, raw=False):
        m = np.isfinite(a) & np.isfinite(b)
        if m.sum() < 10: return "n/a"
        A, C = (np.bincount(gi[m], q[m], len(us)) for q in (a, b)); z = 100 * (A[R].sum(1) / C[R].sum(1) - 1); lo, hi = np.nanpercentile(z, [2.5, 97.5])
        return (100 * (A.sum() / C.sum() - 1), lo, hi) if raw else "%+.1f[%+.1f,%+.1f]" % (100 * (A.sum() / C.sum() - 1), lo, hi)
    return ch
lat_band = lambda la: np.digitize(np.abs(la), [25, 50]); BN = ("0-25", "25-50", "50-90")
