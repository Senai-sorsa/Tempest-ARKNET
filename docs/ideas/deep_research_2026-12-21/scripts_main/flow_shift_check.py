"""Own check of the lagged-flow shift (innov_environment.md idea 1). Maps refitted here from the saved sums (years <= 2018); strengths frozen at the agent's 2019-21 choice.
Stacks: 8k draw a, and the 16k-base draw a (its own ensemble mean). Parts: slow = shift from the 90-day trailing mean of the lagged scores, fast = the rest.
RULE set before the run: CONFIRMED if on the 16k stack u 5-12 and T 12-18 are both better with CI < 0 and no cell is > 0.2 % worse with CI > 0.
"Mostly slow" if the slow part alone gives >= 70 % of the full gain in u 5-12. Placebo: the scores of 2 years earlier, same day."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd
from scipy.linalg import cho_factor, cho_solve
from tempest.profiles.to_heights import HEIGHTS
z = np.load(sys.argv[1] + "/sums.npz"); XX, YY, XY, X = (z[k] for k in ("XX", "YY", "XY", "X")); T = pd.DatetimeIndex(z["T"]).normalize(); assert (np.diff(T.values) == np.timedelta64(1, "D")).all()
st = list(z["st"]); P = len(z["lat"]); nl = len(z["LEV"]); A, S, C = (z["ix_" + k] for k in ("A", "S", "P5")); g, h = XX[:6].sum(0), XY[:6].sum(0); j = np.r_[A, S, C]; m = len(A) + len(S); best = None
for lam in (300., 1000., 3000., 10000., 30000.):
    b = cho_solve(cho_factor(g[np.ix_(j, j)] + np.diag(np.r_[np.full(len(A), 1.), np.full(len(S), 3000.), np.full(len(C), lam)])), h[j].astype(float))
    e = (YY[6] - 2 * np.einsum("ij,ij->j", b, XY[6][j], dtype=float) + np.einsum("ij,ij->j", b, XX[6][np.ix_(j, j)] @ b)).reshape(3 * nl, P).sum(1); b = b[m:].reshape(-1, 3 * nl, P)
    if best is None: best, be = b.copy(), e
    else: q = e < be; best[:, q] = b[:, q]; be = np.minimum(e, be)
sc = X[:, C[::3]].astype(float); w = 2 * np.pi * T.dayofyear.to_numpy() / 365.25; sea = np.stack([np.ones(len(w)), np.cos(w), np.sin(w)], 1); assert np.allclose((sc[:, :, None] * sea[:, None]).reshape(len(w), -1), X[:, C], atol=1e-4)
slow = pd.DataFrame(sc).rolling(90, min_periods=60).mean().to_numpy(); old = np.full_like(sc, np.nan); old[730:] = sc[:-730]; print("share of score variance in the slow part, 2022-23: %.2f" % (np.nanvar(slow[T.year >= 2022]) / np.nanvar(sc[T.year >= 2022])))
arms = {"full": sc, "slow": slow, "fast": sc - slow, "placebo -2 y": old}; H = np.asarray(HEIGHTS, float); W = np.stack([np.interp(H, [1457., 3012., 5574., 7185., 9164., 11784., 16180.], np.eye(nl)[i]) for i in range(nl)], 1); W[H < 1000] = 0
BD = {"0-1": H <= 1000, "1-5": (H > 1000) & (H <= 5000), "5-12": (H > 5000) & (H <= 12000), "12-18": H > 12000}; ST = {"u": (0, .5, .75, .75), "v": (0, .5, .75, .75), "T": (0, .75, .75, .75)}; B = "data/kit/rebuild/"
c = pd.read_csv(B + "dev_cases.csv"); k = c.year.isin([2022, 2023]).to_numpy(); ck = c[k].reset_index(drop=True); d = pd.DatetimeIndex(pd.to_datetime(ck.time_utc)).tz_localize(None).normalize(); r = pd.Series(np.arange(len(T)), T).reindex(d).to_numpy(int); s = np.array([st.index(q) for q in ck.station])
SH = {a: np.einsum("nc,cfn->nf", (v[r][:, :, None] * sea[r][:, None]).reshape(len(r), -1), best[:, :, s]).reshape(len(r), 3, nl) @ W.T for a, v in arms.items()}
def crps(x, y): x = np.sort(x, 1); M = x.shape[1]; q = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]; return np.abs(x - y[:, None]).mean(1) - (q * x).sum(1) / (M * (M - 1))
u, gi = np.unique(ck.station, return_inverse=True); RR = np.random.default_rng(0).integers(0, len(u), (4000, len(u)))
def ci(a, b): q = np.isfinite(a) & np.isfinite(b); a, b = (np.bincount(gi[q], v[q], len(u)) for v in (a, b)); return "%+.2f[%+.2f,%+.2f]" % (100 * (a.sum() / b.sum() - 1), *np.percentile(100 * (a[RR].sum(1) / b[RR].sum(1) - 1), [2.5, 97.5]))
with np.load(B + "dev_truth.npz") as t: Y = {v: t[v][k].astype(np.float32) for v in "uvT"}
for name in ("lr4nf4k_msw3a_lqm70s50_sshigh_uv", "lr4nf4kb16_msw3a"):
    print("\n" + name + "  CRPS %: " + " | ".join(arms))
    with np.load(B + name + ".npz") as f:
        assert list(f["case"]) == c.case.astype(str).tolist()
        for vi, v in enumerate("uvT"):
            e = f[v][k].astype(np.float32); q = np.zeros(len(H), np.float32)
            for (bn, hh), a in zip(BD.items(), ST[v]): q[hh] = a
            r0 = crps(e, Y[v]); rr = {a: crps(e + (q * SH[a][:, vi]).astype(np.float32)[:, None], Y[v]) for a in arms}
            for bn, hh in list(BD.items())[1:]: print(f"  {v} {bn:5s} " + " | ".join(ci(np.nanmean(rr[a][:, hh], 1), np.nanmean(r0[:, hh], 1)) for a in arms), flush=True)
