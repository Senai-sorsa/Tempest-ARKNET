"""Does the 16k base used only aloft (open_checks 3.2) add anything to the dr.01 blend? Existing benches, DEV 2022-23, CPU, nothing fitted.
16k step: add the quantile difference (16k 3-seed swap minus 8k 3-seed swap), ramp 9-12 km, member order kept, so the later post steps stay as they are.
dr.01 step: 50/50 quantile blend with i5e_base, ramp 11-14 km. RULE set first: worth a row only if, on a, b and c, 16k + dr.01 beats dr.01 alone in u 12-18 with CI < 0
and no other scored cell is worse by > 0.5 % with CI > 0. Usage: python base16_aloft.py a|b|c"""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE
B = "data/kit/rebuild/"; H = np.asarray(RE.H, float); r = sys.argv[1]
c = pd.read_csv(B + "dev_cases.csv"); k = (c.year <= 2023).to_numpy(); ids = c.case.astype(str).tolist(); c = c[k].reset_index(drop=True)
def load(f):
    with np.load(B + f) as z:
        assert list(z["case"]) == ids; return {v: z[v][k].astype(np.float64) for v in RE.V}
Y, X, a8, a16, bs = (load(f) for f in ("dev_truth.npz", f"lr4nf4k_msw3{r}_lqm70s50_sshigh_uv.npz", f"lr4nf4k_msw3{r}.npz", f"lr4nf4kb16_msw3{r}.npz", "i5e_base.npz"))
ramp = lambda lo, hi: np.clip((H - lo) / (hi - lo), 0, 1)
def up16(X, vs):
    return {v: X[v] + ramp(9000, 12000) * np.take_along_axis(np.sort(a16[v], 1) - np.sort(a8[v], 1), X[v].argsort(1).argsort(1), 1) if v in vs else X[v] for v in RE.V}
def blend(X):
    return {v: X[v] + .5 * ramp(11000, 14000) * (np.take_along_axis(np.sort(bs[v], 1), X[v].argsort(1).argsort(1), 1) - X[v]) for v in RE.V}
def score(x):
    o = {}; x = {v: x[v].astype(np.float32) for v in RE.V}
    for s in range(0, len(c), 128):
        for q, a in RE.scores(x, Y, np.arange(s, min(len(c), s + 128))).items(): o.setdefault(q, []).append(a)
    return {q: np.concatenate(a) for q, a in o.items()}
st, gi = np.unique(c.station, return_inverse=True); R = np.random.default_rng(0).integers(0, len(st), (2000, len(st)))
def ch(a, b):
    m = np.isfinite(a) & np.isfinite(b); A, C = (np.bincount(gi[m], q[m], len(st)) for q in (a, b)); z = 100 * (A[R].sum(1) / C[R].sum(1) - 1)
    return 100 * (A.sum() / C.sum() - 1), *np.percentile(z, [2.5, 97.5])
s0, s1, s2, s3 = (score(x) for x in (X, blend(X), up16(X, "uvT"), blend(up16(X, "uvT")))); s4 = score(blend(up16(X, "uv")))
P = {"dr.01 vs stack": (s1, s0), "16k vs stack": (s2, s0), "16k+dr.01 vs dr.01": (s3, s1), "16k(uv)+dr.01 vs dr.01": (s4, s1)}
print(r, len(c), len(st))
for n, (a, b) in P.items():
    d = {q: ch(a[q], b[q]) for q in b}; f = lambda q: "%s %+.2f [%+.2f,%+.2f]" % (q, *d[q])
    print(f"{n}: ", " | ".join(f(q) for q in d if "12-18" in q and q.startswith("crps")), "|| worse, CI>0:", [f(q) for q in d if d[q][1] > 0 and d[q][0] > .1], "|| other better, CI<0:", [f(q) for q in d if d[q][2] < 0 and d[q][0] < -.1 and "crps" not in q])
