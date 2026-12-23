"""Does the lagged-flow shift (dr.33) keep its gain on top of all kept post steps (full_post_stack.py: dr.26, 01, 02, 11)? The shift goes in before the lapse cap; strengths and maps unchanged.
RULE set before the run, on each of a, b, c, against the full post stack: PASS if u 5-12, u 12-18 and T 12-18 are better with CI < 0, no scored cell, tail or path is > 0.5 % worse with CI > 0,
and no share of too steep layers rises by more than 0.2 points. DEV 2022-23, CPU. Usage (repo root): python flow_on_stack.py a|b|c <folder with sums.npz>"""
import sys, warnings; warnings.filterwarnings("ignore")
D = "docs/ideas/deep_research_2026-12-21/scripts_main/"; r0_, sc_ = sys.argv[1:3]; rd = lambda f: open(D + f, encoding="utf-8").read()
sys.argv = ["x", sc_]; F = {"__name__": "flow"}; exec(rd("flow_shift_check.py").split("def crps")[0], F)
sys.argv = ["x", r0_]; __file__ = D + "full_post_stack.py"; s_ = rd("full_post_stack.py"); exec(s_.split("S = {k: sc(x)")[0])
assert list(cd.case.astype(str)) == list(F["ck"].case.astype(str)); assert np.array_equal(F["H"], H); y = {}
for vi, v in enumerate("uvT"):
    q = np.zeros(len(H))
    for (bn, hh), a in zip(F["BD"].items(), F["ST"][v]): q[hh] = a
    y[v] = x3[v] + (q * F["SH"]["full"][:, vi])[:, None]
x5 = {**x3, **y}; x5["T"] = cap(x5["T"]); S = {"full": sc(x4), "flow": sc(x5), "stack": sc(X)}
exec("def g(" + s_.split("def g(")[1].split("print(r_, \"cases\"")[0]); V = {}
print(r_, "cases", len(cd), "years", cd.year.min(), cd.year.max())
for k in S["full"]: V[k] = g(S["flow"][k], S["full"][k]); print(f"{r_} {k:24s} flow vs full stack {f(V[k]):26s} flow + full vs today's stack {f(g(S['flow'][k], S['stack'][k]))}")
sh = {n: [share(T, *q) for q in ((500, 1000, 10.5), (1000, 5000, 9.8), (5000, 12000, 9.8))] for n, T in dict(balloons=Y["T"], full=x4["T"], flow=x5["T"]).items()}
print(r_, "share above limit 500-1000/1-5/5-12:", {n: ["%.2f" % q for q in v] for n, v in sh.items()})
bad = [k for k, v in V.items() if v[0] > .5 and v[1] > 0]; ok = {k: bool(V[k][2] < 0) for k in ("crps u 5-12 km", "crps u 12-18 km", "crps T 12-18 km")}; st_ = all(a <= b + .2 for a, b in zip(sh["flow"], sh["full"]))
print(r_, "RULE worse:", bad, "| better:", ok, "| steep layers ok:", st_, "=>", "PASS" if not bad and all(ok.values()) and st_ else "FAIL")
