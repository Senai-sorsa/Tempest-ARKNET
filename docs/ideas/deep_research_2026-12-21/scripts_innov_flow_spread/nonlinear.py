"""Is the small linear signal in the spread only a matter of the linear form? 1500 random ReLU features of all predictors (20 lagged scores, 13 lagged local values, |lat|, season, season x hemisphere),
closed-form ridge pooled over 544 places on band-mean z^2 - 1 (place x season mean removed), fitted on every 3rd day <= 2018, scored on ERA5 2019-21. Penalty and strength are the best of a grid per cell, for the placebo too.
Placebo = predictors of 2 years earlier. Compare with the rows of "spread lin" in fit_era5.log. (First version used boosted trees; scikit-learn is not installed: nonlinear_nosklearn.log.) Usage (repo root): python nonlinear.py <scratch>"""
import os, sys
D = os.path.dirname(os.path.abspath(__file__)); a_, b_ = open(os.path.join(D, "fit_era5.py"), encoding="utf-8").read().split("for kind in (\"spread log\""); exec(a_.replace("_, L0 = local(False)", "L0 = None"))
K = 1500; rg = np.random.default_rng(5); sl = np.sign(la) * np.minimum(np.abs(la) / 23.5, 1)
def feat(d, P, L):
    n = len(d); s = Q.SEA[d, 1:].repeat(NP, 0); t = lambda q: np.tile(q, n)[:, None]
    return np.concatenate([s, s * t(sl), t(np.abs(la) / 45 - 1), P[d].repeat(NP, 0), L[d].reshape(n * NP, -1)], 1).astype(np.float32)
nin = feat(sel[:1], P5, L5).shape[1]; W1 = rg.normal(size=(nin, K)); W1 *= (rg.random((nin, K)) < 6 / nin) + 1e-9; W1 = (W1 / np.linalg.norm(W1, axis=0)).astype(np.float32); b1 = rg.uniform(-1.5, 1.5, K).astype(np.float32)
phi = lambda x: np.concatenate([np.ones((len(x), 1), np.float32), x, np.maximum(x @ W1 + b1, 0)], 1)
tg = MK["spread lin"](); tr = fit[60::3]; G = h = 0
for c in np.array_split(tr, 60): x = phi(feat(c, P5, L5)); G = G + (x.T @ x).astype(float); h = h + (x.T @ tg[c].reshape(len(c), 9, NP).transpose(0, 2, 1).reshape(-1, 9)).astype(float)
say("rows", len(tr) * NP, "features", len(G)); LN = (1e3, 1e4, 1e5, 1e6); B = [np.linalg.solve(G + l * np.eye(len(G)), h).astype(np.float32) for l in LN]
def pred(P, L):
    o = [[] for _ in B]
    for c in np.array_split(sel, 20):
        x = phi(feat(c, P, L))
        for k, q in enumerate(B): o[k].append((x @ q).reshape(len(c), NP, 9).transpose(0, 2, 1))
    return [np.concatenate(q) for q in o]
print("CRPS change %, 2019-21 | sd of log factor | [penalty no, strength]")
for name, ps in (("random features, real", pred(P5, L5)), ("random features, placebo", pred(back(P5), back(L5)))):
    res = [(gain(p - p.mean(0), "spread lin", s), k, s) for k, p in enumerate(ps) for s in (.1,) + STG]; print(name)
    for i, ce in enumerate(CE): g0, k, s = min(((q[0][i], q[1], q[2]) for q in res), key=lambda q: q[0][0].sum()); print("   %s %s %s sd %.3f [%d, %.2f]" % (*ce, ci(g0[0], base[i]), g0[1], k, s), flush=True)
say("done")
