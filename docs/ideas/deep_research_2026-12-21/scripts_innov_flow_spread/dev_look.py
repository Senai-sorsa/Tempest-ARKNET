"""One look at DEV 2022-23 with the predicted spread factor. Everything is frozen from fit_era5.log (years <= 2021): arm "both" (20 lagged patterns + lagged local values), linear target, penalty and strength per cell as chosen on ERA5 2019-21.
Base = today's stack + mean shift (flow_shift_check.py, strengths unchanged). Member anomalies x factor, mean kept, factor averages 1 over the cases of each cell.
PASS RULE, written before DEV was opened: at least one of the 9 cells has CRPS <= -0.3 % with the station-block interval below 0 on each of draws a, b, c, no cell is > 0.2 % worse with interval above 0 on any draw,
and in the winning cell the real predictors beat all five placebos (predictors of the same date 1 to 5 years earlier). Expected from ERA5: -0.02 to -0.09 %, so a FAIL is expected.
Also printed: slope of balloon log(error^2 / member variance) on the predicted log variance (1 = prediction right, 0 = no information). Balloons of 2019-21 are printed first; nothing is chosen on them.
Usage (repo root): python dev_look.py <scratch>"""
import os, sys, warnings; warnings.filterwarnings("ignore")
D = os.path.dirname(os.path.abspath(__file__)); S_ = sys.argv[1]; sys.path[:0] = [os.path.join(D, "..", "scripts_flow_review")]
import flow as Q, numpy as np, pandas as pd
sys.argv = ["x", S_ + "/env"]; F = {"__name__": "flow_shift"}; exec(open(os.path.join(D, "..", "scripts_main", "flow_shift_check.py"), encoding="utf-8").read().split("def crps")[0], F)
P = np.load(S_ + "/spread/pred.npz", allow_pickle=False); M = np.load(S_ + "/spread/maps_lin.npz"); ch = dict(zip(P["choice_keys"].tolist(), P["choice"])); P5, L5, zone = P["P5"], P["L5"], P["zone"]; Bb, o5 = M["Bb"], M["o5"]
CE = [(v, b) for v in "uvT" for b in Q.BD]; SEA = Q.SEA
def dvar(r, s, back=0):          # predicted relative change of variance (case, cell), strength included; back = years moved, same calendar day
    rb = r if not back else np.array([(d - pd.DateOffset(years=back) - Q.DAY[0]).days for d in Q.DAY[r]]); o = np.zeros((len(r), 9))
    xp = (P5[rb][:, :, None] * SEA[r][:, None]).reshape(len(r), -1); xl = (L5[rb, s][:, :, None] * SEA[r][:, None]).reshape(len(r), -1); B = Bb.reshape(*Bb.shape[:2], 9, Q.NP)
    for i in range(9): k, g, _ = ch[f"spread lin|both|{i}"]; o[:, i] = g * ((xp * B[int(k)][:, i, s].T).sum(1) + (xl * o5[zone[s], :, i]).sum(1))
    return o
def shift(r, s): return np.einsum("nc,cfn->nf", (F["sc"][r][:, :, None] * F["sea"][r][:, None]).reshape(len(r), -1), F["best"][:, :, s]).reshape(len(r), 3, F["nl"]) @ F["W"].T
fac = lambda p: (lambda f: f / f.mean(0))(np.sqrt(np.clip(1 + p, .25, 4)))
for tag, name in (("b5", "b5_lr4nf4k_msw3%s"), ("dev", "lr4nf4k_msw3%s_lqm70s50_sshigh_uv")):
    c, k, ck, r, s = Q.cases(tag); assert ck.year.max() <= 2023 and (F["T"][r] == Q.DAY[r]).all(); y = Q.truth(tag, k); sf = np.array([F["st"].index(q) for q in ck.station]); sh = shift(r, sf); bt = Q.Boot(ck.station)
    f = {"flow": fac(dvar(r, s))} | {f"-{j}y": fac(dvar(r, s, j)) for j in range(1, 6)}; tot = {}
    print(f"\n== {tag}: {len(ck)} cases, years {ck.year.min()}-{ck.year.max()}, {ck.station.nunique()} stations | sd of log factor", ["%.3f" % q for q in np.log(f["flow"]).std(0)], flush=True)
    for d in "abc":
        x = Q.bench(name % d, c, k)
        for i, (v, b) in enumerate(CE):
            h = Q.BD[b]; vi = "uvT".index(v); m = x[v][:, :, h] + (F["ST"][v][list(F["BD"]).index(b)] * sh[:, vi][:, h]).astype(np.float32)[:, None]; mu = m.mean(1, keepdims=True); t = y[v][:, h]
            z0 = np.nanmean(Q.fair(m, t), 1); tot[d, i, "0"] = z0
            for a, g in f.items(): tot[d, i, a] = np.nanmean(Q.fair(mu + g[:, i].astype(np.float32)[:, None, None] * (m - mu), t), 1)
            if d == "a": tot["ls", i] = np.log(np.nanmean((t - mu[:, 0]) ** 2 / m.var(1, ddof=1), 1) + 1e-4)
    R = bt.R
    for i, (v, b) in enumerate(CE):
        q = np.isfinite(tot["ls", i]); xx, yy = 2 * np.log(f["flow"][q, i]), tot["ls", i][q]; g = bt.g[q]; A = np.stack([np.bincount(g, w_, len(bt.u)) for w_ in (np.ones(q.sum()), xx, yy, xx * yy, xx * xx)]); f_ = lambda n, a, b_, ab, aa: (ab - a * b_ / n) / (aa - a * a / n)
        print(f"{v} {b:5s} CRPS % " + " | ".join(bt(tot[d, i, "flow"], tot[d, i, "0"]) for d in "abc") + "  placebo -1..-5 y (mean of draws) " + " ".join("%+.2f" % np.mean([bt(tot[d, i, f"-{j}y"], tot[d, i, "0"], False)[0] for d in "abc"]) for j in range(1, 6)) + "  slope %.2f [%.2f,%.2f]" % (f_(*A.sum(1)), *np.percentile(f_(*A[:, R].sum(2)), [2.5, 97.5])), flush=True)
    V = {(d, i): bt(tot[d, i, "flow"], tot[d, i, "0"], False) for d in "abc" for i in range(9)}; win = [CE[i] for i in range(9) if all(V[d, i][0] <= -.3 and V[d, i][2] < 0 for d in "abc") and all(np.mean([V[d, i][0] for d in "abc"]) < np.mean([bt(tot[d, i, f"-{j}y"], tot[d, i, "0"], False)[0] for d in "abc"]) for j in range(1, 6))]
    bad = [(d, CE[i]) for (d, i), q in V.items() if q[0] > .2 and q[1] > 0]; print(tag, "RULE better:", win, "worse:", bad, "=>", "PASS" if win and not bad else "FAIL", "" if tag == "dev" else "(description only, inside the nets' training years)")
