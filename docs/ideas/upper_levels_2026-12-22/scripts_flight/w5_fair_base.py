"""Fair repeat of w2 on 2019-21: first the recipe's own T steps (a16, bl, ro with the case's station left out, cap) are applied to the 2019-21 members, then the re-deal arms of w2 are compared on that base. DEV is not read.
Usage: <bank> <work.npz> <arms>. Rule set before the run: an arm is worth a new DEV judgement only if ln p 10-18 km improves by 1 % or more, the mean |1 - z| at least halves, and no other line is worse by > .1 % with range above 0; else the line is closed."""
import sys, os; F_ = os.path.dirname(os.path.abspath(__file__)); bank, work, arms = sys.argv[1:4]; sys.path[:0] = [".", "scripts/global", F_]
import numpy as np, pandas as pd, v3_post_stack as P
if not os.path.exists(work):
    from v3_base_blend import blend
    h = P._H(); case, x0 = P._members("b5_lr4nf4k_msw3a"); cf = pd.read_csv(P.B + "b5_cases.csv"); t = np.load(P.B + "b5_truth.npz"); assert list(case) == cf.case.astype(str).tolist() == list(t["case"])
    x = P.aloft16(x0, x0, P._members("b5_lr4nf4kb16_msw3a", case)[1], h); b = P._members("b5_i5e_base", case)[1]; x = {v: blend(x[v], b[v], h) for v in x}; k = np.isfinite(t["T"]).all(1)
    la, st = cf.lat.to_numpy(), cf.station.to_numpy(); T = P.reorder_T(x["T"], la, st, x0["T"][k], t["T"][k].astype(float), la[k], st[k], h, P._G()); x["T"] = P.cap_T(T, h); np.savez(work, case=case, **{v: x[v].astype(np.float32) for v in x}); print("built 2019-21 recipe base", flush=True)
src = open(os.path.join(F_, "w2_layer_links.py"), encoding="utf8").read(); old = 'np.load(R + "b5_lr4nf4k_msw3a.npz")'; assert old in src
sys.argv = [sys.argv[0], "b5", bank, arms]; exec(src.replace(old, "np.load(work)"))
