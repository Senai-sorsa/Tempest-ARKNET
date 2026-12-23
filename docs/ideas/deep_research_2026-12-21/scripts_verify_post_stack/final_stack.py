"""Corrected stack vs the plan's stack vs today's stack: every crps, path and tail cell with the gate's own functions (RE.scores, RE.tails, EG.boot), DEV 2022-23.
Plan: blend, 3-zone re-order, PAVA above 1 km, 6-net wind mean. Corrected: same, but |lat| kernel 10 deg, fade 45-55 deg, nothing below 1 km (ramp 1-2 km). Usage: final_stack.py a|b|c"""
from common import *
r_ = sys.argv[1]
cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021); cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023)
kd = (pd.read_csv(B + "dev_cases.csv").year <= 2023).to_numpy(); base = {v: np.sort(np.load(B + "i5e_base.npz")[v][kd].astype(float), 1) for v in RE.V}; sd, sf = cd.station.to_numpy(), cf.station.to_numpy()
ef = std(xf["T"]); rf = (yf["T"] - xf["T"].mean(1)) / xf["T"].std(1, ddof=1); la, ld = cf.lat.abs().to_numpy(), cd.lat.abs().to_numpy()
us = np.unique(np.r_[sf, sd]); fo = dict(zip(us, np.random.default_rng(0).permutation(len(us)) % 4)); ff, fd = (np.array([fo[s] for s in q]) for q in (sf, sd)); zf, zd = np.digitize(la, [30, 50]), np.digitize(ld, [30, 50])
mu = lambda n, v: np.load(B + n + ".npz")[v][kd].astype(float).mean(1); sh = {v: np.mean([mu(f"gxs_lr4nf4kb16_s{q}", v) - mu(f"gxs_lr4nf4k_s{q}", v) for q in (100, 200, 300)], 0) / 2 for v in "uv"}
bl = blend(X, base); E = std(bl["T"]); dz, dk = np.zeros_like(E), np.zeros_like(E)
for z in range(3):
    for f in range(4): m = (zd == z) & (fd == f); dz[m] = E[m] @ fit(ef, rf, ((zf == z) & (ff != f)).astype(float))
for s in np.unique(sd):
    m = sd == s; w = np.exp(-.5 * ((la - ld[m][0]) / 10) ** 2) * (sf != s); w[w < 1e-3] = 0; dk[m] = E[m] @ fit(ef, rf, w)
dk *= np.clip((55 - ld) / 10, 0, 1)[:, None, None] * np.clip((H - 1000) / 1000, 0, 1); wind = {v: bl[v] + sh[v][:, None] for v in "uv"}; A = {"stack": X, "plan": {**wind, "T": adjust(apply(bl["T"], dz))}, "corrected": {**wind, "T": adjust(apply(bl["T"], dk))}}
def sc(x):
    x = {v: x[v].astype(np.float32) for v in RE.V}; o = {}
    for s in range(0, len(cd), 128):
        for k, q in RE.scores(x, Y, np.arange(s, min(len(cd), s + 128))).items(): o.setdefault(k, []).append(q)
    o = {k: np.concatenate(q) for k, q in o.items() if not k.startswith("bwind")}; o.update(RE.tails(x, Y, np.arange(len(cd)), sd)); o["p18/p1"] = cr(lay(x["T"].astype(float), 1000, 18000), lay(Y["T"], 1000, 18000)); return o
S = {k: sc(x) for k, x in A.items()}
def g(a, c): m, lo, hi = EG.boot(a - c, sd, np.random.default_rng(3)); k = 100 / np.nanmean(c); return f"{m * k:+.2f} [{lo * k:+.2f},{hi * k:+.2f}]" + ("  FAIL" if lo > 0 and m * k > .5 else "")
for k in S["stack"]: print(f"{r_} {k:24s} plan {g(S['plan'][k], S['stack'][k]):30s} corrected {g(S['corrected'][k], S['stack'][k]):30s} corrected vs plan {g(S['corrected'][k], S['plan'][k])}", flush=True)
