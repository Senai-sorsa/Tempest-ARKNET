"""All kept post steps together, in order: 16k aloft (dr.26) -> base blend (dr.01) -> T re-order (dr.02, |lat| kernel 10 deg, fade 45-55, off below 1 km) -> joint lapse cap (dr.11).
The 6-net wind-mean shift is left out: it uses the same 16k nets as dr.26. DEV 2022-23, CPU; the re-order map is fit on b5 cases <= 2021 with the case's station left out.
RULE set first, on each of a, b, c: PASS if (1) vs today's stack no scored cell, tail or path is > 0.5 % worse with CI > 0; (2) u 12-18, T 12-18 and p18/p1 better with CI < 0;
(3) the cap after the re-order moves no scored cell by more than +0.1 % and p18/p1 by no more than +0.5 %; (4) the share above 10.5 K/km at 500-1000 m is <= balloons + 0.2 points.
Usage (repo root): python full_post_stack.py a|b|c"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_verify_post_stack"))
from common import *
r_ = sys.argv[1]; L = lambda f: load("dev_cases.csv", "dev_truth.npz", f, 2023)
cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021)
cd, Y, X = L(f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz"); a8, a16, bs = ({v: np.sort(q, 1) for v, q in L(f)[2].items()} for f in (f"lr4nf4k_msw3{r_}.npz", f"lr4nf4kb16_msw3{r_}.npz", "i5e_base.npz"))
sd, sf, la, ld = cd.station.to_numpy(), cf.station.to_numpy(), cf.lat.abs().to_numpy(), cd.lat.abs().to_numpy()
up = np.clip((H - 9000) / 3000, 0, 1); x1 = {v: X[v] + up * np.take_along_axis(a16[v] - a8[v], rk(X[v]), 1) for v in RE.V}; x2 = blend(x1, bs)
ef = std(xf["T"]); rf = (yf["T"] - xf["T"].mean(1)) / xf["T"].std(1, ddof=1); E = std(x2["T"]); d = np.zeros_like(E)
for s in np.unique(sd):
    m = sd == s; w = np.exp(-.5 * ((la - ld[m][0]) / 10) ** 2) * (sf != s); w[w < 1e-3] = 0; d[m] = E[m] @ fit(ef, rf, w)
d *= np.clip((55 - ld) / 10, 0, 1)[:, None, None] * np.clip((H - 1000) / 1000, 0, 1); x3 = {**x2, "T": apply(x2["T"], d)}
def cap(T):
    j = H >= 300; z = H[j]; mid = (z[1:] + z[:-1]) / 2; g = np.r_[0, np.cumsum(np.where(mid < 1000, .0105, .0098) * np.diff(z))]; ww = np.gradient(z); s = T[..., j] + g; out = T.copy()
    for i, m in zip(*np.where((np.diff(s, axis=-1) < -1e-9).any(-1))): s[i, m] = isotonic_regression(s[i, m], weights=ww).x
    out[..., j] = s - g; return out
x4 = {**x3, "T": cap(x3["T"])}; x2c = {**x2, "T": cap(x2["T"])}
def sc(x):
    x = {v: x[v].astype(np.float32) for v in RE.V}; o = {}
    for s in range(0, len(cd), 128):
        for k, q in RE.scores(x, Y, np.arange(s, min(len(cd), s + 128))).items(): o.setdefault(k, []).append(q)
    o = {k: np.concatenate(q) for k, q in o.items() if not k.startswith("bwind")}; o.update(RE.tails(x, Y, np.arange(len(cd)), sd)); o["p18/p1"] = cr(lay(x["T"].astype(float), 1000, 18000), lay(Y["T"], 1000, 18000)); return o
S = {k: sc(x) for k, x in dict(stack=X, noreorder=x2c, nocap=x3, full=x4).items()}
def g(a, c): m, lo, hi = EG.boot(a - c, sd, np.random.default_rng(3)); k = 100 / np.nanmean(c); return m * k, lo * k, hi * k
f = lambda q: "%+.2f [%+.2f,%+.2f]" % q
def share(T, a, b, lim): j = np.flatnonzero((H >= a) & (H <= b)); q = -1000 * np.diff(T[..., j], axis=-1) / np.diff(H[j]); q = q[np.isfinite(q)]; return 100 * (q > lim + .01).mean()
print(r_, "cases", len(cd), "years", cd.year.min(), cd.year.max(), "fit years", cf.year.min(), cf.year.max()); V, C = {}, {}
for k in S["stack"]:
    V[k], C[k] = g(S["full"][k], S["stack"][k]), g(S["full"][k], S["nocap"][k])
    print(f"{r_} {k:24s} full vs stack {f(V[k]):26s} cap after re-order {f(C[k]):26s} re-order's part {f(g(S['full'][k], S['noreorder'][k]))}")
sh = {n: (share(T, 500, 1000, 10.5), share(T, 1000, 5000, 9.8), share(T, 5000, 12000, 9.8)) for n, T in dict(balloons=Y["T"], stack=X["T"], full=x4["T"]).items()}
print(r_, "share above limit 500-1000/1-5/5-12:", {n: ["%.2f" % q for q in v] for n, v in sh.items()})
R1 = [k for k, v in V.items() if v[0] > .5 and v[1] > 0]; R2 = all(V[k][2] < 0 for k in ("crps u 12-18 km", "crps T 12-18 km", "p18/p1")); R3 = [k for k, v in C.items() if v[0] > (.5 if k == "p18/p1" else .1)]; R4 = sh["full"][0] <= sh["balloons"][0] + .2
print(r_, "RULE 1 worse:", R1, "| 2:", R2, "| 3 moved:", R3, "| 4:", R4, "=>", "PASS" if not R1 and R2 and not R3 and R4 else "FAIL")
