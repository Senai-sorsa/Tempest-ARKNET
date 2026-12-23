"""Idea from weather data assimilation ("balance operator" / control variable transform): wind and temperature errors are tied by thermal wind and warm advection. A generator scored height by height can miss that tie.
Step 1, gap: correlation between 4-band means of u, v (poleward) and T: truth residuals (truth - mean) / sd against members, on the full post stack (T re-order included), by |lat| zone.
Step 2, repair: linear optimal transport map on the 12 band means (u, v, T x 4) from the members' covariance to the balloons' correlations, |lat| kernel 10 deg, station left out, target from b5 cases <= 2021;
then every variable and height is re-ranked by its mapped value, so each height keeps exactly the same members and level CRPS cannot change.
Score: for each of the 48 cross pairs (u-T, v-T, u-v; 4 x 4 bands) CRPS of the sum and the difference of the two band means, each divided by the DEV sd of the truth.
RULE set first: PASS if the mean over the 48 pairs improves >= 1.0 % with CI < 0 on a, b and c, AND no scored cell, tail or path (RE.scores, RE.tails, p18/p1) is > 0.5 % worse with CI > 0.
Gap rule: if every zone's mean |truth - member correlation| over the 48 pairs is < 0.05 there is nothing to repair. Control: same map with the truth residuals shuffled between variables must not gain.
Usage (repo root): python balance.py a|b|c . DEV 2022-23, CPU."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_main"))
from full_post_stack import *
print("---- balance", r_, flush=True); BN = list(RE.BAND); sg = lambda c: np.sign(c.lat.to_numpy(float)); G3 = np.kron(np.eye(3), G); NL = len(H)
pol = lambda x, s: np.concatenate([x["u"], x["v"] * s.reshape((-1,) + (1,) * (x["v"].ndim - 1)), x["T"]], -1)
Em = pol({v: std(x4[v]) for v in RE.V}, sg(cd)); Rf = pol({v: (yf[v] - xf[v].mean(1)) / xf[v].std(1, ddof=1) for v in RE.V}, sg(cf))
Rd = pol({v: (Y[v] - x4[v].mean(1)) / x4[v].std(1, ddof=1) for v in RE.V}, sg(cd))
def ccor(M, w=None):
    ok = np.isfinite(M).all(1); C = np.cov(M[ok].T, aweights=None if w is None else w[ok]); s = np.sqrt(np.diag(C)); return C / s / s[:, None]
blk = lambda C: np.r_[C[0:4, 8:12].ravel(), C[4:8, 8:12].ravel(), C[0:4, 4:8].ravel()]
gm = Em @ G3; gf, gd = Rf @ G3, Rd @ G3
for z0, z1 in ((0, 25), (25, 55), (55, 91)):
    a, b = (la >= z0) & (la < z1), (ld >= z0) & (ld < z1); t, m, dv = blk(ccor(gf[a])), blk(ccor(gm[b].reshape(-1, 12))), blk(ccor(gd[b]))
    print(f"{r_} |lat| {z0}-{z1}: mean |truth - members| corr, 48 pairs: b5 {np.abs(t - m).mean():.3f}, DEV {np.abs(dv - m).mean():.3f}; b5-DEV agreement of the gap r = {np.corrcoef(t - m, dv - m)[0, 1]:.2f}; usable cases b5 {np.isfinite(gf[a]).all(1).sum()} DEV {np.isfinite(gd[b]).all(1).sum()}")
    for n, k in (("u-T", 0), ("v-T", 16), ("u-v", 32)):
        i = k + np.argsort(-np.abs((t - m)[k:k + 16]))[:3]; print("   ", n, [f"{BN[(q - k) // 4]} x {BN[(q - k) % 4]}: b5 {t[q]:+.2f} DEV {dv[q]:+.2f} members {m[q]:+.2f}" for q in i], flush=True)
def remap(gf):
    d = np.zeros_like(Em); M = Em.shape[1]
    for s in np.unique(sd):
        m = sd == s; wf = np.exp(-.5 * ((la - ld[m][0]) / 10) ** 2) * (sf != s); wd = np.exp(-.5 * ((ld - ld[m][0]) / 10) ** 2); k = wd > 1e-2
        gg, ee, wm = gm[k].reshape(-1, 12), Em[k].reshape(-1, 3 * NL), np.repeat(wd[k], M); S0 = np.cov(gg.T, aweights=wm); q = np.sqrt(np.diag(S0)); S1 = ccor(gf, wf) * q * q[:, None]
        h, hi = root(S0, .5), root(S0, -.5); A = hi @ root(h @ S1 @ h, .5) @ hi; L_ = np.linalg.solve(S0, (gg * wm[:, None]).T @ ee / wm.sum()); d[m] = Em[m] @ (G3 @ (A - np.eye(12)) @ L_)
    s = sg(cd)[:, None, None]; return {v: apply(x4[v], d[..., i * NL:(i + 1) * NL] * (s if v == "v" else 1)) for i, v in enumerate(RE.V)}
def cross(x):
    F = pol(x, sg(cd)) @ G3; T_ = pol(Y, sg(cd)) @ G3; q = np.nanstd(T_, 0); F, T_ = F / q, T_ / q; o = []
    for i, j in [(a, 8 + b) for a in range(4) for b in range(4)] + [(4 + a, 8 + b) for a in range(4) for b in range(4)] + [(a, 4 + b) for a in range(4) for b in range(4)]:
        o.append(sum(cr((F[..., i] + e * F[..., j])[..., None], (T_[:, i] + e * T_[:, j])[:, None])[:, 0] for e in (1, -1)))
    return np.stack(o, 1)
mix = gf.copy(); g_ = np.random.default_rng(0); mix[:, 4:8] = gf[g_.permutation(len(gf)), 4:8]; mix[:, 8:] = gf[g_.permutation(len(gf)), 8:]
import warnings; warnings.filterwarnings("ignore", message="Mean of empty slice")
c0 = cross(x4); arms = dict(repair=remap(gf), control=remap(mix))
for n, x in arms.items():
    c1 = cross(x); print(r_, n, {k: f(g(np.nanmean(c1[:, i:j], 1), np.nanmean(c0[:, i:j], 1))) for k, i, j in (("all 48", 0, 48), ("u-T", 0, 16), ("v-T", 16, 32), ("u-v", 32, 48))}, flush=True)
Sx, bad = sc(arms["repair"]), []
for k in Sx:
    q = g(Sx[k], S["full"][k]); print(f"{r_} {k:24s} repair vs full {f(q)}"); bad += [k] if q[0] > .5 and q[1] > 0 else []
q = g(np.nanmean(cross(arms["repair"]), 1), np.nanmean(c0, 1)); print(r_, "RULE cross", f(q), "worse:", bad, "=>", "PASS" if q[0] <= -1 and q[2] < 0 and not bad else "FAIL")
# ADDED AFTER the first look at seed a (diagnostic only, the rule above is unchanged): did the repair move the ties, what does the control do to p18/p1, and how much could this score move at all?
for n, x in dict(before=x4, **arms).items():
    e = pol({v: std(x[v]) for v in RE.V}, sg(cd)) @ G3; o = []
    for z0, z1 in ((0, 25), (25, 55), (55, 91)):
        b = (ld >= z0) & (ld < z1); o.append("%.3f" % np.abs(blk(ccor(gd[b])) - blk(ccor(e[b].reshape(-1, 12)))).mean())
    print(r_, "after-look", n, "mean |DEV truth - members| corr by zone", o, "p18/p1 vs full", f(g(cr(lay(x["T"], 1000, 18000), lay(Y["T"], 1000, 18000)), S["full"]["p18/p1"])))
law = lambda s: 100 * (np.sqrt(2 + 2 * s ** 2) - s - 1)   # % CRPS lost when a Gaussian forecast has s times the right sd
for r0, r1 in ((.06, .30), (.05, .15)): print(r_, f"after-look: Gaussian CRPS loss from member correlation {r0} when the truth has {r1}: sum {law(np.sqrt((1 + r0) / (1 + r1))):.2f} %, difference {law(np.sqrt((1 - r0) / (1 - r1))):.2f} %")
