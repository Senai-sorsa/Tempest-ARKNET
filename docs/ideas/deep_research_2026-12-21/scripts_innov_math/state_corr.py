"""Does one noise correlation serve all weather in the MAIN net too (the dr.28 fault)? State = the net's own spread, a = mean log member sd over u, v, T at 1-18 km. To keep latitude out, a second state is a minus its
kernel mean over |lat| (10 deg). Terciles from b5 <= 2021, used on DEV. Per tercile: correlation of standardised residuals between heights 2 / 5 / 8 km apart (1-18 km), truth against members.
GAP = (truth high - low) - (members high - low), station bootstrap. FAULT if |GAP| >= 0.10 with CI off 0.
Then the repair: rank re-order maps (common.fit, 4 bands) fitted on b5 per tercile, station left out, against the same map fitted on all cases; marginals stay exact. RULE set first: worth building if tercile beats pooled by
>= 1 % on the variogram score or a layer score with CI < 0 on a and b, and is not worse than the untouched stack anywhere with CI > 0."""
from headroom import *
DZ = 2000, 5000, 8000; hi = np.flatnonzero(H >= 1000)
def pairs(dz): i, j = np.meshgrid(hi, hi, indexing="ij"); k = np.abs(H[j] - H[i] - dz) <= 300; return i[k], j[k]
def state(x): return np.mean([np.log(x[v].std(1, ddof=1)[:, hi]).mean(1) for v in RE.V], 0)
for r_ in "ab":
    cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021); cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023)
    sf, sd = cf.station.to_numpy(), cd.station.to_numpy(); lf, ld = cf.lat.abs().to_numpy(), cd.lat.abs().to_numpy(); af, ad = state(xf), state(X)
    kl = lambda l: (lambda w: w @ af / w.sum(1))(np.exp(-.5 * ((l[:, None] - lf[None]) / 10) ** 2))
    us, gi = np.unique(sd, return_inverse=True); wb = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 500).astype(float); wb = np.r_[np.ones((1, len(us))), wb]
    for sn, (pf, pd_) in dict(spread=(af, ad), spread_given_lat=(af - kl(lf), ad - kl(ld))).items():
        ed = np.quantile(pf, [1 / 3, 2 / 3]); tf, td = np.digitize(pf, ed), np.digitize(pd_, ed); print(r_, sn, "DEV cases per tercile", np.bincount(td))
        for v in RE.V:
            E, r = std(X[v]), (Y[v] - X[v].mean(1)) / X[v].std(1, ddof=1)
            for dz in DZ:
                i, j = pairs(dz); C = []
                for A in (r[:, None], E):
                    t = np.zeros((3, 501)); a, b = A[..., i], A[..., j]; ok = np.isfinite(a) & np.isfinite(b); a, b = np.where(ok, a, 0), np.where(ok, b, 0); q = [(k).sum((1, 2)) for k in (a * b, a * a, b * b)]
                    for g in range(3): t[g] = (lambda s: s[0] / np.sqrt(s[1] * s[2]))([wb @ np.bincount(gi[td == g], k[td == g], len(us)) for k in q])
                    C.append(t)
                gap = (C[0][2] - C[0][0]) - (C[1][2] - C[1][0]); lo, h2 = np.nanpercentile(gap[1:], [2.5, 97.5])
                print(f"{r_} {sn:16s} {v} {dz/1000:.0f} km truth", np.round(C[0][:, 0], 2), "members", np.round(C[1][:, 0], 2), "GAP %+.2f [%+.2f,%+.2f]" % (gap[0], lo, h2), "FAULT" if abs(gap[0]) >= .1 and lo * h2 > 0 else "", flush=True)
        ter, pool = {}, {}
        for v in RE.V:
            ef, rf, E = std(xf[v]), (yf[v] - xf[v].mean(1)) / xf[v].std(1, ddof=1), std(X[v]); d1, d0 = np.zeros_like(E), np.zeros_like(E)
            for s in us:
                m = sd == s; d0[m] = E[m] @ fit(ef, rf, (sf != s).astype(float))
                for g in range(3):
                    k = m & (td == g)
                    if k.any(): d1[k] = E[k] @ fit(ef, rf, ((sf != s) & (tf == g)).astype(float))
            ter[v], pool[v] = apply(X[v], d1), apply(X[v], d0)
        def sc(x):
            x = {v: x[v].astype(np.float32) for v in RE.V}; o = {}
            for s in range(0, len(cd), 128):
                for k, q in RE.scores(x, Y, np.arange(s, min(len(cd), s + 128))).items(): o.setdefault(k, []).append(q)
            o = {k: np.concatenate(q) for k, q in o.items() if not k.startswith("crps")}; o["p18/p1"] = cr(lay(x["T"].astype(float), 1000, 18000), lay(Y["T"], 1000, 18000)); return o
        S0, SP, ST = sc(X), sc(pool), sc(ter); f = lambda a, c: "%+.2f [%+.2f,%+.2f]" % tuple(100 / np.nanmean(c) * q for q in EG.boot(a - c, sd, np.random.default_rng(3)))
        for k in S0: print(f"{r_} {sn:16s} {k:20s} tercile vs pooled {f(ST[k], SP[k]):24s} tercile vs stack {f(ST[k], S0[k]):24s} pooled vs stack {f(SP[k], S0[k])}", flush=True)
