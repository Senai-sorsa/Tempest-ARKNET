"""Sensitivity checks: the adopted lr4nf step, h assumption, critical value, mean-swap CI width, pooled lever effect. Run from the repo root."""
import numpy as np, simulate as M
from varcomp import *
from simulate import S_e, S_l, B_e, B_l, G, T, C, R, Lc
ti = CELLS.index("crps T 12-18 km")
for r in L:
    if r["base"] in ("gxs_stkC_s100", "gxs_stkC_s200") and r["variant"] in ("gxs_lr4nf_s100", "gxs_lr4nf_s200", "gxs_gx24b_s100", "gxs_gx24b_s200"):
        print(r["variant"], r["base"], r["gate"] and r["gate"]["verdict"], [(c, [round(100 * x, 2) for x in r["cells"][c][:3]]) for c in ("crps T 12-18 km", "crps T 5-12 km", "tw T>q90 12-18 km", "vario v")])
rng = np.random.default_rng(1); z = rng.standard_normal((200000, C)) @ Lc.T
print("max-T 5% one-sided critical value: gated", np.quantile(z[:, G].max(1), .95).round(2), "targets", np.quantile(z[:, T].max(1), .95).round(2))
print("mean-swap rows with CIs:")
for r in L:
    if r["kind"] == "multi" and r["base"].startswith("gxs_"): 
        b = arr(r)[1]; print("  ", r["variant"], "vs", r["base"], "median gated bse", np.nanmedian(b[G]).round(3))
print("per-seed median gated bse late", np.median(B_l[G]).round(3), "early", np.median(B_e[G]).round(3))
aware0 = M.aware
def aware_h(h):   # b is only used as h = b/2 inside aware
    return lambda d, b, S, final=3: aware0(d, 2 * h * b, S, final)
for h in (.25, .5, 1.):
    f = aware_h(h); print("h =", h, "* bse")
    for nm, S, b in (("early", S_e, B_e), ("late", S_l, B_l)):
        o = []
        for k, e in (("no effect", 0), ("one crps cell better", .3), ("one crps cell better", .5), ("one tail cell worse", 1)):
            a, u = f(M.draw(M.scen(k, e), S, 3), b, S); o.append(f"{k} {e}: {100*(a==-1).mean():.1f}/{100*(a==1).mean():.1f}")
        print("  ", nm, "; ".join(o))
    x = np.array([arr(r)[0] for _, r in sorted(train["gxs_lr4nf", "gxs_stkC"].items())]); bb = np.mean([arr(r)[1] for r in train["gxs_lr4nf", "gxs_stkC"].values()], 0)
    print("   lr4nf vs stkC ->", f(x[None], bb, S_e, 2)[0], "; sign-consistent T 12-18:", x[:, ti].round(2))
# no per-seed veto: same current rule on the seed mean only
for nm, S, b in (("early", S_e, B_e), ("late", S_l, B_l)):
    for n in (2, 3):
        g = M.gate(M.draw(np.zeros(C), S, n).mean(1), b * np.sqrt((1 + 1 / n) / 2)); print("no veto, null", nm, n, "seeds FAIL/PASS", (100 * (g == -1).mean()).round(1), (100 * (g == 1).mean()).round(1))
