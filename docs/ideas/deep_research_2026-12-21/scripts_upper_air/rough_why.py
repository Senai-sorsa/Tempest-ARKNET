"""Why are members rougher than balloons above 24 km? 2021 non-comparison rows, errors of strat_v2_fit2021 given the balloon top (no sampling).
For each 2 km step: r = error step sd / model step sd (from the shipped sds and correlation), and its parts: sd(z) at both heights, correlation of z, and both again by tercile of the model sd. Rows = both heights present."""
from ua import *
z = np.load(os.path.join(CACHE, "rows_2021.npz")); d = {k: z[k] for k in z.files}; E = len(EXT_M); i = np.random.default_rng(1).permutation(len(d["st"]))[:80000]
X = SE.features(d["lat"][i], d["lon"][i], d["time"][i], d["elev"][i], {v: d[v][i, :3] for v in VARS}, SE.qbo_at(TAB, d["time"][i])); mu, sd = EXT.predict(X)
Y = np.concatenate([d[v][i, 3:] - d[v][i, 2:3] for v in VARS], 1); er = Y - mu; C = EXT.L @ EXT.L.T; hi = np.isfinite(d["u"][i][:, -1])
print("sd(z) by height 19..34 (1 = the model sd is right)")
for a, v in enumerate(VARS): print(" ", v, np.nanstd(er[:, a * E:(a + 1) * E] / sd[:, a * E:(a + 1) * E], axis=0).round(2))
ik = lambda q: int(np.flatnonzero(EXT_M == q * 1000)[0])
print("var step   n      r(step) | sd(z) lo hi | corr z real / shipped | r by tercile of model sd (low mid high) | corr by tercile | mu share")
for a, v in enumerate(VARS):
    for p, q in ((19, 21), (24, 26), (26, 28), (28, 30), (30, 32), (32, 34)):
        j, k = a * E + ik(p), a * E + ik(q); m = np.isfinite(er[:, j]) & np.isfinite(er[:, k]); ej, ek, sj, sk = er[m, j], er[m, k], sd[m, j], sd[m, k]
        mv = sj ** 2 + sk ** 2 - 2 * C[j, k] * sj * sk; t = np.digitize(sj + sk, np.percentile(sj + sk, [33, 67])); r = lambda s: np.sqrt(np.mean((ek - ej)[s] ** 2) / mv[s].mean()); al = np.ones(m.sum(), bool); co = lambda s: np.corrcoef(ej[s] / sj[s], ek[s] / sk[s])[0, 1]
        print(f"{v} {p}-{q} {m.sum():6d}  {r(al):.2f} | {np.std(ej/sj):.2f} {np.std(ek/sk):.2f} | {co(al):.2f} / {C[j,k]:.2f} | {r(t==0):.2f} {r(t==1):.2f} {r(t==2):.2f} | {co(t==0):.2f} {co(t==1):.2f} {co(t==2):.2f} | share of real step variance from mu {np.var((mu[m,k]-mu[m,j]))/np.var((Y[m,k]-Y[m,j])):.2f}, cov(mu step, error step)/var {np.cov(mu[m,k]-mu[m,j], ek-ej)[0,1]/np.var(Y[m,k]-Y[m,j]):+.2f}")
