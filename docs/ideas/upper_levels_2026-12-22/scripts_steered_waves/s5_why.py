"""S5: why s4 fails. No pass rule; written after s4 was seen. usage: s5_why.py <gs dir> <sw dir> <factor.npz>
(1) best case: truth drawn from the own-column rule itself (k = 1, and k = 2), then scored with the own rule and with the fixed map. This is the most the rule could ever give on these rows.
(2) the same for a truth with the full regional size spread SABER shows (ceiling .33 of the .62^2 left after the base = log sd .36) known perfectly: the gain if every member's wave size were known.
(3) SABER rule against measured rocket energy: slope and correlation inside station x month; 1969-88 and by latitude. (4) log score of s4 by latitude."""
import os as _o, sys as _s; _s.path.insert(0, _o.path.abspath("../scripts_smooth_waves"))
import contextlib, io, sys; FA = sys.argv[3]
with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")): from s4_dev import *
fz = np.load(FA); own, oth = fz["own"], fz["oth"]; Wb = np.zeros((2 * K, 2 * K)); Wb[:K, :K] = Wb[K:, K:] = W_s2[:K, :K]; rs = np.random.default_rng(2); dn = lambda x: np.hypot(x[:, 1:K] - x[:, :K - 1], x[:, K + 1:] - x[:, K:-1]).max(1) / 2
def sc(V, y): L = np.linalg.cholesky(V); q = np.linalg.solve(L, y[..., None])[..., 0]; return -.5 * (q ** 2).sum(1) - np.log(np.einsum("nii->ni", L)).sum(1)
mu_ = np.concatenate([mean(r, i)[:, :K] for i in (1, 2)], 1); rep = np.tile(te, 4); big = .36 * rs.standard_normal(len(own))
for nm, d in (("own rule, k = 1", own), ("own rule, k = 2", 2 * own), ("size known perfectly, log sd .36", big)):
    G_, S0, S1, C2 = [], [], [], [[], []]
    for q in np.array_split(rep, 24):
        V0 = cov("sheet2", q, "A"); V1 = V0 + (np.exp(d[q]) - 1)[:, None, None] * Wb; y = np.einsum("nij,nj->ni", np.linalg.cholesky(V1), rs.standard_normal((len(q), 2 * K))); G_.append(sc(V1, y) - sc(V0, y)); S1.append(dn(y + mu_[q]))
        y0 = np.einsum("nij,nj->ni", np.linalg.cholesky(V0), rs.standard_normal((len(q), 2 * K))); S0.append(dn(y0 + mu_[q])); x = y[:, 1:K] - y[:, :K - 1]; j = np.arange(1, K)
        for a, V in enumerate((V0, V1)): C2[a].append(crps(x, np.sqrt(V[:, j, j] + V[:, j - 1, j - 1] - 2 * V[:, j, j - 1])))
    a, b = (np.percentile(np.concatenate(s), [50, 90, 99]).round(1).tolist() for s in (S0, S1)); print(f"best case, {nm}: log score gain {np.concatenate(G_).mean():+.3f}, 2 km CRPS (u) {100*(np.concatenate(C2[1]).mean()/np.concatenate(C2[0]).mean()-1):+.2f} %, largest shear 50/90/99 % {a} -> {b}")
P = np.load(SW + "/prof.npz")["P"][:, :2].astype(float); ix = np.arange(20, 41); D_ = P[..., ix - 3] - 2 * P[..., ix] + P[..., ix + 3]; D_[abs(D_) > 50] = np.nan; e2 = np.nanmean(D_ ** 2, -1); no = 6 * (1.5 * np.exp(.027 * 10)) ** 2; ly = np.log(np.maximum(e2 - no, .15 * e2)).mean(1); key = np.unique(np.char.add(np.char.add(st, "_"), r["month"].astype(int).astype(str)), return_inverse=True)[1]
for zn, m in (("|lat|>=15", al >= 15), ("15-40", (al >= 15) & (al < 40)), ("|lat|>=40", al >= 40), ("|lat|<15", al < 15)):
    m = m & np.isfinite(ly); c = lambda x: x - (np.bincount(key[m], x) / np.maximum(np.bincount(key[m]), 1))[key[m]]; a, b = c(own[m]), c(ly[m]); u, k = np.unique(clu[m], return_inverse=True); f = lambda x: np.bincount(k, x); A, B, C = f(a * a), f(a * b), f(b * b); w = rs.multinomial(len(u), np.full(len(u), 1 / len(u)), 1000)
    print(f"SABER rule against rocket energy, {zn}, n {m.sum()}: slope {B.sum()/A.sum():.2f} [{', '.join('%.2f' % v for v in np.percentile((w@B)/(w@A), [2.5, 97.5]))}], correlation {B.sum()/(A.sum()*C.sum())**.5:.3f} [{', '.join('%.3f' % v for v in np.percentile((w@B)/np.sqrt((w@A)*(w@C)), [2.5, 97.5]))}]")
def lg(ix, d): V = cov("sheet2", ix, "A") + (np.exp(d[ix]) - 1)[:, None, None] * Wb; return sc(V, np.concatenate([E[1][ix][:, :K], E[2][ix][:, :K]], 1))
L = {k: np.concatenate([lg(q, v) for q in np.array_split(te, 6)]) for k, v in (("fixed", own * 0), ("own", own), ("other", oth))}
for zn, m in (("15-40", al[te] < 40), ("|lat|>=40", al[te] >= 40)): print(f"log score 1979-88, {zn}, n {m.sum()}: own - fixed %+.3f [%+.3f, %+.3f] | own - other %+.3f [%+.3f, %+.3f]" % (*bm((L["own"] - L["fixed"])[m], clu[te][m]), *bm((L["own"] - L["other"])[m], clu[te][m])))
