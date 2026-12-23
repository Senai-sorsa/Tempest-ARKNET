"""Does a linear map of the ensemble-mean profile (all heights, u v T, by zone) still explain observed errors? If so the net leaves mean skill
on the table that a post step (or a better head) could take. Ridge on height PCs, target = error / member SD, fitted on b5 2019-21 (un-mapped 3-seed
pool) with the scored stations left out (4 folds), penalty chosen inside the fit set by leaving stations out; scored on DEV 2022-23 after the
base blend. Arms: bias only (zone x half-year), own variable, all three. Members are only shifted. CPU, prints only.
Usage: python mos_ridge.py a|b|c"""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE, earthgram_global as EG
B = "data/kit/rebuild/"; H = np.asarray(RE.H, float); r_ = sys.argv[1]
def load(cases, truth, bench, last):
    c = pd.read_csv(B + cases); k = (c.year <= last).to_numpy(); t, m = np.load(B + truth), np.load(B + bench)
    assert list(t["case"]) == c.case.astype(str).tolist() == list(m["case"])
    return c[k].reset_index(drop=True), {v: t[v][k].astype(float) for v in RE.V}, {v: m[v][k].astype(float) for v in RE.V}
cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021)
cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023)
W = np.clip((H - 11000) / 3000, 0, 1)
base = np.load(B + "i5e_base.npz"); kd = (pd.read_csv(B + "dev_cases.csv").year <= 2023).to_numpy()
X = {v: X[v] + .5 * W * (np.take_along_axis(np.sort(base[v][kd].astype(float), 1), X[v].argsort(1).argsort(1), 1) - X[v]) for v in RE.V}
zone = lambda c: np.digitize(c["lat"].abs(), [30, 50])
half = lambda c: ((pd.to_datetime(c["time_utc"]).dt.month.isin([4, 5, 6, 7, 8, 9])).to_numpy() ^ (c["lat"] < 0).to_numpy()).astype(int)
us = np.unique(np.r_[cf.station, cd.station]); fo = dict(zip(us, np.random.default_rng(0).permutation(len(us)) % 4))
ff, fd = cf.station.map(fo).to_numpy(), cd.station.map(fo).to_numpy(); L = 10. ** np.arange(1, 6)
def feats(mt, m, tr, vs):
    """height PCs (6 per variable) of the ensemble mean, scaled on the fit rows -> (fit, scored)"""
    a, b = [], []
    for v in vs:
        mu = mt[v][tr].mean(0); P = np.linalg.svd(mt[v][tr] - mu, full_matrices=False)[2][:6].T; p, q = (mt[v] - mu) @ P, (m[v] - mu) @ P
        s = p[tr].std(0); a.append(p / s); b.append(q / s)
    return np.concatenate(a, 1), np.concatenate(b, 1)
def fitp(A, Z, l):
    ok = np.isfinite(Z); O = np.zeros((A.shape[1], Z.shape[1])); D = np.full(A.shape[1], l); D[:2] = 1e-3   # half-year offsets unpenalised
    for j in range(Z.shape[1]):
        k = ok[:, j]; O[:, j] = np.linalg.solve(A[k].T @ A[k] + np.diag(D), A[k].T @ Z[k, j])
    return O
mt, m = ({v: x[v].mean(1) for v in RE.V} for x in (xf, X)); sdf, sdd = ({v: x[v].std(1, ddof=1) for v in RE.V} for x in (xf, X))
def arm(vs):
    out, pen = {v: np.zeros_like(m[v]) for v in RE.V}, []
    for v in RE.V:
        Z = (yf[v] - mt[v]) / sdf[v]
        for z in range(3):
            for f in range(4):
                tr, te = (zone(cf) == z) & (ff != f), (zone(cd) == z) & (fd == f)
                if not te.any(): continue
                a, b = np.eye(2)[half(cf)], np.eye(2)[half(cd)]
                if vs:
                    p, q = feats(mt, m, tr, [v] if vs == "own" else RE.V); a, b = np.c_[a, p], np.c_[b, q]
                    err = [sum(np.nansum((Z[tr & (ff == g)] - a[tr & (ff == g)] @ fitp(a[tr & (ff != g)], Z[tr & (ff != g)], l)) ** 2) for g in range(4) if g != f) for l in L]
                    l = L[int(np.argmin(err))]; pen.append(l)
                else: l = 0.
                out[v][te] = (b[te] @ fitp(a[tr], Z[tr], l)) * sdd[v][te]
    return {v: X[v] + out[v][:, None] for v in RE.V}, pen
def score(x):
    o = {}; x32 = {v: x[v].astype(np.float32) for v in RE.V}
    for s in range(0, len(cd), 128):
        for k, q in RE.scores(x32, Y, np.arange(s, min(len(cd), s + 128))).items(): o.setdefault(k, []).append(q)
    return {k: np.concatenate(q) for k, q in o.items()}
b0 = score(X); res = {}
for n in ("", "own", "all"):
    x, pen = arm(n); res[n or "bias"] = score(x); print(n or "bias", "penalties:", dict(zip(*np.unique(pen, return_counts=True))) if pen else "-", flush=True)
print(r_, "n", len(cd), "fit", len(cf), "change vs blend stack, %")
for k, b in b0.items():
    t = []
    for n in res:
        mu, lo, hi = EG.boot(res[n][k] - b, cd.station.to_numpy(), np.random.default_rng(3)); e = 100 / np.nanmean(b); t.append("%+.2f [%+.2f,%+.2f]" % (mu * e, lo * e, hi * e))
    print(f"{k:16s}", *(f"{q:>24s}" for q in t))
