"""One last T step in place of two (dr.11 above 1 km + the temp_hard_cells cap at 300-1250 m): isotonic fit of T + integral of the limit lapse rate,
limit 10.5 K/km from 300 to 1000 m and 9.8 K/km above, thickness-weighted (layer mean kept). On the recipe with the T part of the dr.01 base blend above 11 km. DEV 2022-23 only, CPU.
RULE set first: PASS if on a, b and c the share above 10.5 K/km at 500-1000 m is <= balloon + 0.2 points, every scored cell changes by <= +0.1 %, and
the CRPS of T(1000)-T(500) is better with CI below 0. Usage: python joint_lapse_cap.py a|b|c"""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE
from scipy.optimize import isotonic_regression
B = "data/kit/rebuild/"; H = np.asarray(RE.H, float); r = sys.argv[1]
c = pd.read_csv(B + "dev_cases.csv"); k = (c.year <= 2023).to_numpy(); ids = c.case.astype(str).tolist(); c = c[k].reset_index(drop=True)
def load(f):
    with np.load(B + f) as z:
        assert list(z["case"]) == ids; return {v: z[v][k].astype(float) for v in RE.V}
Y, X = load("dev_truth.npz"), load(f"lr4nf4k_msw3{r}_lqm70s50_sshigh_uv.npz")
with np.load(B + "i5e_base.npz") as z: base = np.sort(z["T"][k].astype(float), 1)
w = np.clip((H - 11000) / 3000, 0, 1); T0 = X["T"] + .5 * w * (np.take_along_axis(base, X["T"].argsort(1).argsort(1), 1) - X["T"])
def adjust(T, z0, lim):
    j = H >= z0; z = H[j]; mid = (z[1:] + z[:-1]) / 2; G = np.r_[0, np.cumsum(np.array([lim(m) for m in mid]) * np.diff(z))]; ww = np.gradient(z)
    s = T[..., j] + G; bad = np.where((np.diff(s, axis=-1) < -1e-9).any(-1)); out = T.copy()
    for i, m in zip(*bad): s[i, m] = isotonic_regression(s[i, m], weights=ww).x
    out[..., j] = s - G; return out, len(bad[0]) / T.shape[0] / T.shape[1]
arms = {"dr.11 only": adjust(T0, 1000, lambda m: .0098), "joint 300 m up": adjust(T0, 300, lambda m: .0105 if m < 1000 else .0098)}
def score(T):
    o = {}; x = {**{v: X[v].astype(np.float32) for v in "uv"}, "T": T.astype(np.float32)}
    for s in range(0, len(c), 128):
        for q, a in RE.scores(x, Y, np.arange(s, min(len(c), s + 128))).items(): o.setdefault(q, []).append(a)
    o = {q: np.concatenate(a) for q, a in o.items()}; I = lambda h: int(np.flatnonzero(H == h)[0])
    for a, b in ((300, 500), (500, 1000), (1000, 2000)):
        d, t = T[..., I(b)] - T[..., I(a)], Y["T"][:, I(b)] - Y["T"][:, I(a)]; m = d.shape[1]
        o[f"dT {a}-{b}"] = np.abs(d - t[:, None]).mean(1) - (np.sort(d, 1) * (2 * np.arange(1, m + 1) - m - 1)).sum(1) / m ** 2
    return o
st, gi = np.unique(c.station, return_inverse=True); R = np.random.default_rng(0).integers(0, len(st), (2000, len(st)))
def ch(a, b):
    m = np.isfinite(a) & np.isfinite(b); A, C = (np.bincount(gi[m], q[m], len(st)) for q in (a, b)); z = 100 * (A[R].sum(1) / C[R].sum(1) - 1)
    return 100 * (A.sum() / C.sum() - 1), *np.percentile(z, [2.5, 97.5])
def share(T, a, b, lim):
    j = np.flatnonzero((H >= a) & (H <= b)); g = -1000 * np.diff(T[..., j], axis=-1) / np.diff(H[j]); g = g[np.isfinite(g)]; return 100 * (g > lim + .01).mean()
b0 = score(T0); print(r, "cases", len(c), "stations", len(st), "years", c.year.min(), c.year.max())
print("share % above limit: 300-500>10.5 500-1000>10.5 1-5km>9.8 5-12>9.8 12-18>9.8 | members touched")
for n, (T, q) in {"balloons": (Y["T"], 0), "recipe+blend": (T0, 0), **arms}.items():
    print(f"  {n:16s}", *("%.2f" % share(T, *a) for a in ((300, 500, 10.5), (500, 1000, 10.5), (1000, 5000, 9.8), (5000, 12000, 9.8), (12000, 18000, 9.8))), "| %.2f" % q)
for n, (T, _) in arms.items():
    s = score(T); d = {q: ch(s[q], b0[q]) for q in b0}; top = sorted(((v[0], q) for q, v in d.items() if not q.startswith("dT")), reverse=True)
    print(f"{n}: worst cells", [f"{q} {v:+.3f}" for v, q in top[:4]], "best", [f"{q} {v:+.3f}" for v, q in top[-3:]], "|", *(f"{q} {v[0]:+.2f} [{v[1]:+.2f},{v[2]:+.2f}]" for q, v in d.items() if q.startswith("dT")))
s = arms["joint 300 m up"][0]; e = s - T0; print("largest band mean T change (K)", "%.4f" % np.abs(e.mean((0, 1))).max(), "layer-mean kept err %.1e" % np.abs((e[..., H >= 300] * np.gradient(H[H >= 300])).sum(-1)).max())
