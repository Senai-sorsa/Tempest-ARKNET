"""Shared pieces for the flow review: own scores, own maps, own CRPS. Same place model as the claim: y = [year/day cycle] + [slow drivers x season] + [lagged scores x season] + e, ridge."""
import os, sys
sys.path[:0] = [os.getcwd(), "scripts/global"]
import numpy as np, pandas as pd
from tempest.profiles.to_heights import HEIGHTS
from tempest.ingest import indices as IX
from tempest.ingest.vortex import ad_table, ix_table, vd_table
O = sys.argv[1] + "/review/"; Z = np.load(O + "coarse.npz"); T = pd.DatetimeIndex(Z["T"]); DAY = T.normalize(); yr = T.year.to_numpy(); assert yr.max() == 2023 and (np.diff(DAY.values) == np.timedelta64(1, "D")).all()
N = len(T); doy = T.dayofyear.to_numpy(); w = 2 * np.pi * doy / 365.25; hr = 2 * np.pi * T.hour.to_numpy() / 24; SEA = np.stack([np.ones(N), np.cos(w), np.sin(w)], 1); FIT = yr <= 2018; SEL = (yr >= 2019) & (yr <= 2021); NF = 21
cyc = np.stack([np.ones(N)] + [f(k * w) for k in (1, 2, 3) for f in (np.cos, np.sin)] + [f(hr) * g for f in (np.cos, np.sin) for g in (1, np.cos(w), np.sin(w))] + [np.cos(2 * hr), np.sin(2 * hr)], 1)
nc = len(Z["cell"]); lat_c = (Z["cell"] // 36) * 10 - 85.; FN = ["z500", "u850", "u200", "T850", "z200"]
def anom():
    F = Z["F"]; a = F - cyc @ np.linalg.lstsq(cyc[FIT], F[FIT], rcond=None)[0]; a /= a[FIT].std(0) + 1e-6; return a * np.tile(np.sqrt(np.cos(np.radians(lat_c))), 5)
def window(a, lo, hi):      # mean of the days t-hi .. t-lo; nan at the start of the record
    c = np.r_[np.zeros((1, a.shape[1])), np.cumsum(a, 0, dtype=float)]; r = np.full(a.shape, np.nan); t = np.arange(hi, N); r[t] = (c[t - lo + 1] - c[t - hi]) / (hi - lo + 1); return r
def sel_fields(a, names): return np.concatenate([a[:, FN.index(n) * nc:(FN.index(n) + 1) * nc] for n in names], 1)
def eof(x, k):              # patterns from years <= 2018 only
    q = x[FIT & np.isfinite(x[:, 0])]; e, U = np.linalg.eigh(q.T @ q / len(q)); return U[:, ::-1][:, :k], e[::-1] / e.sum()
def std_(x): m, s = np.nanmean(x[FIT], 0), np.nanstd(x[FIT], 0); return np.nan_to_num((x - m) / s)
day = DAY.strftime("%Y-%m-%d"); M_ = IX.load().loc[:"2023-12"]
def ser(t, h="N"): return pd.Series({k[1]: v for k, v in t.items() if k[0] == h}).reindex(day).to_numpy(float)
def mon(k): return M_[k].reindex(T.to_period("M").to_timestamp()).to_numpy(float)
GRP = {"ENSO (oni, wwv)": [mon("oni"), mon("wwv")], "QBO": [mon("qbo30"), mon("qbo50")], "vf50 N,S": [ser(vd_table(), "N"), ser(vd_table(), "S")], "AO, AAO": [ser(ad_table(), "N"), ser(ad_table(), "S")], "NAO, PNA": [ser(ix_table("nao")), ser(ix_table("pna"))], "RMM": [ser(ix_table("rmm1")), ser(ix_table("rmm2"))]}
SLOW = std_(np.stack([*GRP["ENSO (oni, wwv)"], *GRP["QBO"], *GRP["vf50 N,S"], yr + w / 6.283 - 2005.], 1)); IDX = std_(np.stack([*GRP["AO, AAO"], *GRP["NAO, PNA"], *GRP["RMM"]], 1))
def sx(s): return (s[:, :, None] * SEA[:, None]).reshape(N, -1)
Yv = np.load(O + "y.npy", mmap_mode="r"); NY = len(Yv); NP = Yv.shape[2]; NS = len(Z["st"]); assert yr[NY - 1] == 2021
LAM = (300., 1000., 3000., 10000., 30000., 100000.)
def target():               # float32 (day, field * point), a constant removed
    y = np.array(Yv).reshape(NY, -1); y -= y[FIT[:NY]].mean(0); return y
def fit_maps(y, blocks, lams=LAM, pen_slow=3000.):
    """blocks: standardised score arrays (whole record). Fit <= 2018, one penalty per field from the 2019-21 error over all points.
    -> slopes of the blocks, slopes of the slow drivers, 2019-21 error per field and point, penalties."""
    X = np.concatenate([cyc, sx(SLOW)] + [sx(b) for b in blocks], 1).astype(np.float32); f, s = np.flatnonzero(FIT), np.flatnonzero(SEL); G = X[f].T.astype(float) @ X[f]; h = (X[f].T @ y[:len(f)]).astype(float); n0 = cyc.shape[1]; n1 = n0 + 3 * SLOW.shape[1]; best = None
    for lam in lams:
        b = np.linalg.solve(G + np.diag(np.r_[np.full(n0, 1.), np.full(n1 - n0, pen_slow), np.full(X.shape[1] - n1, lam)]), h).astype(np.float32); r = y[s] - X[s] @ b; e = (r.astype(float) ** 2).sum(0).reshape(NF, NP); t = e.sum(1); b = b.reshape(-1, NF, NP)
        if best is None: best, E, tt, L = b.copy(), e, t, np.full(NF, lam)
        else: q = t < tt; best[:, q] = b[:, q]; E[q] = e[q]; tt = np.minimum(t, tt); L[q] = lam
        if X.shape[1] == n1: break
    return best[n1:], best[n0:n1], E, L
H = np.asarray(HEIGHTS, float); HL = [1457., 3012., 5574., 7185., 9164., 11784., 16180.]; WH = np.stack([np.interp(H, HL, np.eye(7)[i]) for i in range(7)], 1); WH[H < 1000] = 0
BD = {"1-5": (H > 1000) & (H <= 5000), "5-12": (H > 5000) & (H <= 12000), "12-18": H > 12000}; B = "data/kit/rebuild/"; STACK = "lr4nf4k_msw3%s_lqm70s50_sshigh_uv"; STN = list(Z["st"])
LYR = {"850-500": [0, 1, 2], "400-200": [3, 4, 5], "100": [6]}
def cases(tag):
    c = pd.read_csv(B + tag + "_cases.csv"); ys = [2022, 2023] if tag == "dev" else [2019, 2020, 2021]; k = c.year.isin(ys).to_numpy(); ck = c[k].reset_index(drop=True); assert ck.year.max() <= 2023
    d = pd.DatetimeIndex(pd.to_datetime(ck.time_utc)).tz_localize(None).normalize(); r = np.asarray((d - DAY[0]).days); assert (DAY[r] == d).all(); return c, k, ck, r, np.array([STN.index(s) for s in ck.station])
def truth(tag, k):
    with np.load(B + tag + "_truth.npz") as t: return {v: t[v][k].astype(np.float32) for v in "uvT"}
def bench(name, c, k):
    with np.load(B + name + ".npz") as f:
        assert list(f["case"]) == c.case.astype(str).tolist(); return {v: f[v][k].astype(np.float32) for v in "uvT"}
def shift(slopes, scores, r, s):     # (case, var, height)
    x = sx(scores)[r]; return (np.einsum("nc,cfn->nf", x, slopes[:, :, s]).reshape(len(r), 3, 7) @ WH.T).astype(np.float32)
def fair(x, y): x = np.sort(x, 1); m = x.shape[1]; q = (2 * np.arange(1, m + 1) - m - 1).astype(np.float32)[None, :, None]; return np.abs(x - y[:, None]).mean(1) - (q * x).sum(1) / (m * (m - 1))
class Boot:
    def __init__(s, g, n=4000): s.u, s.g = np.unique(np.asarray(g), return_inverse=True); s.R = np.random.default_rng(1).integers(0, len(s.u), (n, len(s.u)))
    def __call__(s, a, b, txt=True):
        q = np.isfinite(a) & np.isfinite(b); A, C = (np.bincount(s.g[q], v[q], len(s.u)) for v in (a, b)); o = (100 * (A.sum() / C.sum() - 1), *np.percentile(100 * (A[s.R].sum(1) / C[s.R].sum(1) - 1), [2.5, 97.5])); return "%+.2f [%+.2f,%+.2f]" % o if txt else o
STR = (0, .25, .5, .75, 1., 1.25)
def pick_strength(slopes, scores):   # per cell, raw swap benches of 2019-21, mean of a, b, c
    c, k, ck, r, s = cases("b5"); y = truth("b5", k); sh = shift(slopes, scores, r, s); tot = {}
    for q in "abc":
        x = bench(f"b5_lr4nf4k_msw3{q}", c, k)
        for vi, v in enumerate("uvT"):
            for g in STR:
                e = fair(x[v] + g * sh[:, None, vi], y[v])
                for bn, h in BD.items(): tot[v, bn, g] = tot.get((v, bn, g), 0) + np.nanmean(np.nanmean(e[:, h], 1)) / 3
    return {(v, bn): min(STR, key=lambda g: tot[v, bn, g]) for v in "uvT" for bn in BD}, {(v, bn): 100 * (min(tot[v, bn, g] for g in STR) / tot[v, bn, 0] - 1) for v in "uvT" for bn in BD}
def prof(st, v):
    a = np.zeros(len(H), np.float32)
    for bn, h in BD.items(): a[h] = st[v, bn]
    return a
