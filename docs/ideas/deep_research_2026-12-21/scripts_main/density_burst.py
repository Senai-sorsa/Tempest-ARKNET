"""Does the mix of sparse and dense soundings in the training pool create the profile-wide burstiness of members (lit_noise_design.md F3, F4)?
Steps standardised per station-month-hour cell; correlation of |step| between heights and excess kurtosis of vertical modes 16-37, for all matched rows and
for rows from dense / sparse station-years, and by the row's OWN straight share (circular for kurtosis, shown as a bound). CPU, prints only."""
src = open("docs/ideas/deep_research_2026-12-21/scripts_main/density_match.py", encoding="utf-8").read()
exec(src[:src.index('print("rows"')])
from scipy.fft import dct
m2 = np.stack([[np.bincount(cell[use], d[use, v, z].astype(float)) for z in range(43)] for v in range(2)]); s2 = np.stack([[np.bincount(cell[use], d[use, v, z].astype(float) ** 2) for z in range(43)] for v in range(2)])
nn = np.maximum(np.bincount(cell[use]), 1); mu = np.moveaxis(m2 / nn, -1, 0); sd = np.sqrt(np.clip(np.moveaxis(s2 / nn, -1, 0) - mu ** 2, 1e-6, None))
z = np.clip((d[use] - mu[cell[use]]) / sd[cell[use]], -4, 4); own = q[use]; h = np.quantile(own, [.25, .75])
G = {"all": np.ones(len(z), bool), "dense years": lo[use], "sparse years": hi[use], "own q lowest 1/4": own <= h[0], "own q highest 1/4": own >= h[1]}
for k, g in G.items():
    x = z[g] / z[g].std(0); o = []
    for v in range(2):
        ab = np.abs(x[:, v]); cc = np.corrcoef(ab.T); f = dct(x[:, v, 8:], norm="ortho", axis=-1)[:, 16:]; f = f / f.std(0)
        o += [np.mean([cc[i, i + l] for i in range(8, 43 - l)]) for l in (4, 16)] + [(f ** 4).mean() - 3]
    e = np.log((x[:, :, 8:] ** 2).mean(-1)); print(f"{k:18s} n {g.sum():6d}  u: |step| corr lag4 {o[0]:.3f} lag16 {o[1]:.3f} kurt hi modes {o[2]:.2f} | v: {o[3]:.3f} {o[4]:.3f} {o[5]:.2f} | sd of log roughness u {e[:,0].std():.2f} v {e[:,1].std():.2f}, u-v corr {np.corrcoef(e.T)[0,1]:.2f}")
# members and truth on the same scale of step variance: DEV, raw 3-seed pool and full stack, member / truth
K = "data/kit/rebuild/"; Y = np.load(K + "dev_truth.npz")
for f in ("i5e_base", "gxs_lr4nf4k_s100", "lr4nf4k_msw3a_lqm70s50_sshigh_uv"):
    X = np.load(K + f + ".npz"); print(f"{f:34s} member/truth step variance about the case mean profile:", end=" ")
    for v in "uv":
        a_ = np.diff(X[v][:, ::5].astype(float)); b_ = np.diff(Y[v].astype(float)); c_ = a_.mean(1); g = np.isfinite(b_); w = np.where(g, 1, np.nan)
        print(v, *("%s %.2f" % (b, np.nanmean((a_ ** 2).mean(1)[:, j:k] * w[:, j:k]) / np.nanmean(b_[:, j:k] ** 2)) for b, (j, k) in B.items()), end="; ")
    print()
