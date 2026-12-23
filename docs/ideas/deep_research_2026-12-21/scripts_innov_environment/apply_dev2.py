"""Follow-up of apply_dev.py for the arm that passed: month-block intervals (all stations share one global state per day), years, zones, and gap 2 as a reference."""
import sys, os; sys.path[:0] = [os.getcwd(), "scripts/global"]
import numpy as np, pandas as pd
from scipy.linalg import cho_factor, cho_solve
from tempest.profiles.to_heights import HEIGHTS
S = sys.argv[1]; z = np.load(S + "/sums.npz"); XX, YY = z["XX"], z["YY"]; XY = z["XY"]; X = z["X"]; T = pd.DatetimeIndex(z["T"]).normalize(); st = list(z["st"]); ns = int(z["ns"]); P = len(z["lat"]); nl = len(z["LEV"]); ix = {k: z["ix_" + k] for k in ("A", "S", "I", "P5", "P2")}
F = np.load(S + "/F.npz")["F"].astype(float); F = np.clip((F - F.mean(0)) / (F.std(0) + 1e-9), -5, 5); F = F[:, F.std(0) > 1e-3]; rng = np.random.default_rng(0)
Phi = np.column_stack([np.ones(P), F / np.sqrt(F.shape[1]) * 1.5, np.tanh(F @ rng.normal(size=(F.shape[1], 160)) * 1.5 / np.sqrt(F.shape[1]) + rng.uniform(-1, 1, 160))]); hat = Phi @ np.linalg.solve(Phi.T @ Phi + 10 * np.eye(Phi.shape[1]), Phi.T)
hsum = XY[:6].sum(0); g = XX[:6].sum(0); LAM = [300., 1000., 3000., 10000., 30000.]
def fit(bl):               # slopes of the extra blocks (col, field, point), penalty per field on 2019-21
    j = np.concatenate([ix["A"], ix["S"]] + [ix[b] for b in bl]); m = len(ix["A"]) + len(ix["S"]); best = None
    for lam in LAM:
        pen = np.r_[np.full(len(ix["A"]), 1.), np.full(len(ix["S"]), 3000.), np.full(len(j) - m, lam)]; b = cho_solve(cho_factor((g[np.ix_(j, j)] + np.diag(pen)).astype(np.float32)), hsum[j])
        e = (YY[6] - 2 * np.einsum("ij,ij->j", b, XY[6][j], dtype=float) + np.einsum("ij,ij->j", b, XX[6][np.ix_(j, j)] @ b, dtype=float)).reshape(3 * nl, P).sum(1); b = b[m:].reshape(-1, 3 * nl, P)
        if best is None: best, be = b.copy(), e
        else: q = e < be; best[:, q] = b[:, q]; be = np.minimum(e, be)
    return np.concatenate([ix[b] for b in bl]), best
cI, bI = fit(["I"]); cP, bP = fit(["P5"]); cJ, bJ = fit(["I", "P5"]); nI = len(ix["I"]); net = lambda b: (b.reshape(-1, P) @ hat.T).reshape(b.shape).astype(np.float32)
c2, b2 = fit(["P2"]); arms = {"P": (cP, bP, 0), "P2 (gap 2, reference)": (c2, b2, 0)}
H = np.asarray(HEIGHTS, float); hl = np.array([1457., 3012., 5574., 7185., 9164., 11784., 16180.]); W = np.stack([np.interp(H, hl, np.eye(nl)[i]) for i in range(nl)], 1); W[H < 1000] = 0; row = pd.Series(np.arange(len(T)), T)
BD = {"1-5": (H > 1000) & (H <= 5000), "5-12": (H > 5000) & (H <= 12000), "12-18": H > 12000}; STK = ["lr4nf4k_msw3%s_lqm70s50_sshigh_uv" % q for q in "abc"]; B = "data/kit/rebuild/"
def crps(x, y): x = np.sort(x, 1); m = x.shape[1]; w = (2 * np.arange(1, m + 1) - m - 1).astype(np.float32)[None, :, None]; return np.abs(x - y[:, None]).mean(1) - (w * x).sum(1) / (m * (m - 1))
STR = [0, .25, .5, .75, 1., 1.25]
def run(tag):
    c = pd.read_csv(B + tag + "_cases.csv"); k = c.year.isin([2022, 2023] if tag == "dev" else [2019, 2020, 2021]).to_numpy(); ck = c[k].reset_index(drop=True); d = pd.DatetimeIndex(pd.to_datetime(ck.time_utc)).tz_localize(None).normalize(); s = np.array([st.index(q) for q in ck.station]); sh = {}
    for a, (col, b, lag) in arms.items():
        # season terms of the design are those of the input day itself; for the placebo 365 days earlier is the same season
        x = X[row.reindex(d - pd.Timedelta(days=lag)).to_numpy(int)][:, col]; sh[a] = np.einsum("nc,cfn->nf", x, b[:, :, s]).reshape(len(ck), 3, nl) @ W.T
    with np.load(B + tag + "_truth.npz") as t: y = {v: t[v][k].astype(np.float32) for v in "uvT"}
    out = {}
    for n in STK:
        with np.load(B + (n if tag == "dev" else "b5_" + n.split("_lqm")[0]) + ".npz") as f:
            assert list(f["case"]) == c.case.astype(str).tolist()
            for vi, v in enumerate("uvT"):
                e = f[v][k].astype(np.float32)
                for a in arms:
                    for q in STR:
                        if q == 0 and a != "P": continue
                        r = crps(e + np.float32(q) * sh[a][:, None, vi].astype(np.float32), y[v])
                        for bn, h in BD.items(): out[a, q, v, bn] = out.get((a, q, v, bn), 0) + np.nanmean(r[:, h], 1) / 3
    for a in arms:
        for v in "uvT":
            for bn in BD: out[a, 0, v, bn] = out["P", 0, v, bn]
    return ck, out
cb, ob = run("b5"); cd, od = run("dev"); print("cases b5", len(cb), "dev", len(cd), "years", cd.year.min(), cd.year.max(), flush=True)

mo = pd.DatetimeIndex(pd.to_datetime(cd.time_utc)).tz_localize(None).to_period("M").astype(str).to_numpy()
def ci(a, b, g, m=None):
    k = np.isfinite(a) & np.isfinite(b); k = k if m is None else k & m; u, gi = np.unique(g[k], return_inverse=True); RR = np.random.default_rng(0).integers(0, len(u), (2000, len(u)))
    A, C = (np.bincount(gi, q[k], len(u)) for q in (a, b)); r = 100 * (A[RR].sum(1) / C[RR].sum(1) - 1); return "%+.2f [%+.2f,%+.2f]" % (100 * (A.sum() / C.sum() - 1), *np.percentile(r, [2.5, 97.5]))
la = cd.lat.to_numpy()
for a in arms:
    print(f"\n{a}: strength from 2019-21 | DEV, station blocks | DEV, month blocks | 2022 | 2023 (month blocks) | NH>20 | tropics | SH<-20 (station blocks)")
    for v in "uvT":
        for bn in BD:
            q = STR[int(np.argmin([np.nanmean(ob[a, q, v, bn]) for q in STR]))]; e, r = od[a, q, v, bn], od[a, 0, v, bn]
            print(f"  {v} {bn:5s} {q:4.2f} | " + " | ".join([ci(e, r, cd.station.to_numpy()), ci(e, r, mo)] + [ci(e, r, mo, cd.year.to_numpy() == y) for y in (2022, 2023)] + [ci(e, r, cd.station.to_numpy(), m) for m in (la > 20, abs(la) <= 20, la < -20)]), flush=True)
