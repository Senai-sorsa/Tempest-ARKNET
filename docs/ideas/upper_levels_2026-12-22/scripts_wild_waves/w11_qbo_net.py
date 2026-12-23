"""T6, the one repair: in w10 the shipped net had already seen 2015-20, so a correction fitted on 1991-2014 could not win fairly. Here a CPU copy of the net (same size, loss and inputs,
scripts_strat_18_34/nets.py) is trained on 1991-2014 only and judged on 2015-21 (years unseen by every arm). Not comparison stations.
Arms: q2 same month (as shipped), q2 previous month, q7 previous month (10, 15, 20, 30, 40, 50, 70 hPa). Seeds 0 and 1, scores averaged.
PASS RULE (before the first run): tropics (|lat| <= 20), u, 19-34 km: q7 previous month at least 5 % below BOTH q2 arms, interval over months below 0, both seeds the same sign,
and no other zone or variable more than 1 % worse. KILL: under 2 %."""
import os, sys, time, numpy as np
sys.path.insert(0, "docs/ideas/upper_levels_2026-12-22/scripts_strat_18_34")
from lib import *
from nets import fit
import torch
torch.set_num_threads(4)
y, g = M["yr"], M["grp"]; tr = np.flatnonzero((g == 0) & (y <= 2014)); te = np.flatnonzero((g <= 1) & (y >= 2015) & (y <= 2021)); trop = abs(M["lat"][te]) <= 20
te = np.sort(np.r_[te[trop], np.random.default_rng(0).choice(te[~trop], 60000, replace=False)]); q = np.load("data/kit/v3/indices/qbo_f107_to2023.npz"); mon = M["time"].astype("datetime64[M]").astype(int); i0 = mon + 23640 - int(q["ym"][0])
LV = (10, 15, 20, 40, 70, 30, 50); Q = lambda i, ls, k: np.column_stack([q[f"u{l}"][i0[i] - k] for l in ls]).astype("f4")
X, Y = xy(tr); X2, Y2 = xy(te); ARM = {"q2 same": lambda X, i: X, "q2 prev": lambda X, i: np.c_[X[:, :-2], Q(i, (30, 50), 1)], "q7 prev": lambda X, i: np.c_[X[:, :-2], Q(i, LV, 1)]}
assert all(np.isfinite(Q(i, LV, 1)).all() for i in (tr, te)); print("fit", len(tr), "judge", len(te), "tropics", (abs(M["lat"][te]) <= 20).sum(), flush=True); C = {}
for s in (0, 1):
    for a, f in ARM.items(): t0 = time.time(); mu, sd = fit(f(X, tr), Y, seed=s)(f(X2, te)); C[a, s] = crps_g(Y2, mu, sd); print(a, s, f"{time.time()-t0:.0f}s", flush=True)
R = np.random.default_rng(0); al = abs(M["lat"][te]); yy = y[te]; H34 = np.arange(E)
for per, pm in (("2015-21", yy >= 2015), ("2021", yy == 2021)):
    for zn, zm in (("tropics", al <= 20), ("20-55", (al > 20) & (al <= 55)), ("above 55", al > 55)):
        m = pm & zm; u, k = np.unique(mon[te][m], return_inverse=True); w = R.integers(0, len(u), (1000, len(u)))
        for v in VARS:
            for b in ("19-34", *BAND):
                if v != "u" and b != "19-34" or zn != "tropics" and b != "19-34": continue
                c = VARS.index(v) * E + H34 if b == "19-34" else cols(v, b); S = {a: np.bincount(k, np.nansum(x[m][:, c], 1)) for a, x in C.items()}; n = np.isfinite(Y2[m][:, c]).sum(); line = f"{per} {zn:9s}{v} {b:6s} q2 same {(S['q2 same',0]+S['q2 same',1]).sum()/2/n:.2f}"
                for r in ("q2 same", "q2 prev"):
                    A, B = S["q7 prev", 0] + S["q7 prev", 1], S[r, 0] + S[r, 1]; bs = np.percentile(100 * (A[w].sum(1) / B[w].sum(1) - 1), [2.5, 97.5]); line += f" | q7 prev vs {r} {100*(A.sum()/B.sum()-1):+5.1f} [{bs[0]:+.1f}, {bs[1]:+.1f}] seeds " + " ".join(f"{100*(S['q7 prev',s].sum()/S[r,s].sum()-1):+.1f}" for s in (0, 1))
                print(line)
