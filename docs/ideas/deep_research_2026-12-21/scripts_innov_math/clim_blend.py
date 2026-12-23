"""Known places only: quantile blend of T near the ground with the station's own 1991-2020 balloon climatology (bench file dev_clim), on top of the stack of record. x' = x + w(z) (sorted clim at x's rank - x), w = w0 up to
1 km, falling to 0 at 2 km. Member order (joint shape) kept. w0 = 0.3 is the test; 0.5 is shown only. Placebo: climatology of the nearest OTHER station in latitude (|dlat| smallest), which carries no local knowledge.
RULE set first: PASS if T 0-1 km gains >= 1 % (fair CRPS) with CI < 0 on a, b and c, both DEV years have the same sign, and no other cell, tail or path is > 0.5 % worse with CI > 0. DEV 2022-23, nothing fitted."""
from headroom import *
from eb_station_scale import fair
w = np.clip((2000 - H) / 1000, 0, 1)
CL = load("dev_cases.csv", "dev_truth.npz", "dev_clim.npz", 2023)[2]["T"]
for r_ in "abc":
    cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023); sd = cd.station.to_numpy(); n = len(cd); CL_ = np.where(np.isfinite(CL), CL, np.nan)
    ok = np.isfinite(CL_).all(1); q = np.where(ok[:, None], np.sort(CL_, 1), np.sort(X["T"], 1))
    us = np.unique(sd); la = np.array([cd.lat[sd == s].iloc[0] for s in us]); near = {s: us[np.argsort(np.abs(la - la[i]))[1]] for i, s in enumerate(us)}; mo = pd.to_datetime(cd.time_utc).dt.month.to_numpy(); p = q.copy()
    for i in range(n):
        k = np.flatnonzero(sd == near[sd[i]]); dm = np.abs(mo[k] - mo[i]); p[i] = q[k[np.minimum(dm, 12 - dm).argmin()]]
    rkx = rk(X["T"]); mk = lambda c, w0: {**X, "T": X["T"] + w0 * w * (np.take_along_axis(c, rkx, 1) - X["T"])}; A = dict(w3=mk(q, .3), w5=mk(q, .5), placebo=mk(p, .3))
    def sc(x):
        x = {v: x[v].astype(np.float32) for v in RE.V}; o = {}
        for s in range(0, n, 128):
            for k, z in RE.scores(x, Y, np.arange(s, min(n, s + 128))).items(): o.setdefault(k, []).append(z)
        o = {k: np.concatenate(z) for k, z in o.items() if "T" in k}; o.update({k: z for k, z in RE.tails(x, Y, np.arange(n), sd).items() if "T" in k}); f = fair(x["T"].astype(float), Y["T"])
        o.update({f"fair T {b}": np.nanmean(f[:, j], 1) for b, j in BD.items()}); lo = H <= 5000; o["p5/p0"] = cr(lay(x["T"].astype(float), 0, 5000), lay(Y["T"], 0, 5000)); return o
    S0 = sc(X); S_ = {k: sc(a) for k, a in A.items()}; g = lambda a, c: "%+.2f [%+.2f,%+.2f]" % tuple(100 / np.nanmean(c) * z for z in EG.boot(a - c, sd, np.random.default_rng(3)))
    for k in S0: print(f"{r_} {k:18s}", "  ".join(f"{a} {g(S_[a][k], S0[k]):22s}" for a in A), "w3 by year", ["%+.2f" % (100 * (np.nanmean(S_["w3"][k][cd.year == y]) / np.nanmean(S0[k][cd.year == y]) - 1)) for y in (2022, 2023)], flush=True)
