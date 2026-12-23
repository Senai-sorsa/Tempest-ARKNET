"""T2. Gauss-Markov: the best unbiased mix of the current run and the runs 24, 48, 72 h older, all valid at the same time, all after the net.
Closed before: ONE older run as a net input (three variants, -0.7 to -1.6 % at best). New here: up to three older runs, weights from the error covariance.
(Same test as t2_older_runs.py, which was never run; this one reads month by month.)
KILL RULE (before the run): fit 2021, score 2022. Go on only if CRPS is >= 2 % better than the dull arm (served net with a constant shift
and scale per variable x band x lead) in at least 8 of 16 cells averaged over days 4-6, CI < 0. Second arm J: the scale also depends on the size of the
jump between the last two runs (sd^2 = a sd^2 + b jump^2, jump = band rms), same rule."""
from common import *
BANDS = {"0-1": (0, 1000), "1-5": (1001, 5000), "5-12": (5001, 12000), "12-18": (12001, 18000)}
CE = [(v, b, np.flatnonzero((np.repeat(list(VAR), 44) == v) & (np.tile(H, 4) >= lo) & (np.tile(H, 4) <= hi))) for v in VAR for b, (lo, hi) in BANDS.items()]
par = {}; GR = np.exp(np.linspace(-.5, .5, 41)); tally = {}
def stream(yr, var):                                       # one variable at a time, month by month: under 200 MB, no memory lock
    r, sd, ok = [], [], []
    for mo in range(1, 13):
        d = resid(yr, [mo]); r.append(d["r"][..., VAR[var]].copy()); sd.append(d["sd"][..., VAR[var]].copy()); ok.append(d["ok"].all(1)); d = None
    return dict(r=np.concatenate(r), sd=np.concatenate(sd)), np.concatenate(ok)


for yr, var in [(y, v) for v in VAR for y in (2021, 2022)]:
    d, ok = stream(yr, var)
    for l in range(9):
        K = min(3, 9 - l)
        for v, bn, m in CE:
            if v != var: continue
            m = m - VAR[v].start
            x = d["r"][:, l:l + K + 1][..., m].transpose(0, 2, 3, 1)[ok].astype(float); sd = d["sd"][:, l][..., m][ok]     # rows, heights, runs
            t = np.broadcast_to(np.arange(ok.shape[0])[:, None], ok.shape)[ok]
            if yr == 2021:
                sh = x.mean((0, 1)); y = x - sh; S = np.einsum("nhi,nhj->ij", y / sd[..., None], y / sd[..., None]) / y[..., 0].size
                w = np.linalg.solve(S, np.ones(K + 1)); w /= w.sum()
                best = lambda e: GR[np.argmin([crps(e[::3], sd[::3] * g).mean() for g in GR])]
                e0, e1 = y[..., 0], y @ w; jp = np.sqrt((((y[..., 0] - y[..., 1]) / sd) ** 2).mean(-1, keepdims=True))
                cand = [(a, b) for a in np.arange(.3, 1.21, .1) for b in (0, .05, .1, .2, .3, .4, .6)]
                ab = min(cand, key=lambda c: crps(e1[::3], sd[::3] * np.sqrt(c[0] + c[1] * jp[::3] ** 2)).mean())
                par[l, v, bn] = sh, w, best(e0), best(e1), ab
            else:
                sh, w, g0, g1, ab = par[l, v, bn]; y = x - sh; jp = np.sqrt((((y[..., 0] - y[..., 1]) / sd) ** 2).mean(-1, keepdims=True))
                A = dict(raw=crps(x[..., 0], sd), dull=crps(y[..., 0], sd * g0), mix=crps(y @ w, sd * g1), J=crps(y @ w, sd * np.sqrt(ab[0] + ab[1] * jp ** 2)))
                tally[l, v, bn] = {k: np.bincount(t, a.sum(1), len(ok)) for k, a in A.items()}
                print(f"day {l+1} {v:2s} {bn:5s} weights {np.round(w, 2)} scale {g0:.2f}/{g1:.2f} a,b {ab[0]:.1f},{ab[1]:.2f} | dull vs served {100*A['dull'].mean()/A['raw'].mean()-100:+.2f} | mix vs dull {100*A['mix'].mean()/A['dull'].mean()-100:+.2f} | mix+jump vs dull {100*A['J'].mean()/A['dull'].mean()-100:+.2f}")
    d = x = y = sd = None
print("\nRULE: days 4-6 together, change in % against the dull arm")
for k in ("mix", "J"):
    n = 0
    for v, bn, _ in CE:
        a, b = (sum(tally[l, v, bn][q] for l in (3, 4, 5)) for q in (k, "dull")); g = 100 * np.array(boot(a[:, None], b[:, None])) - 100; n += (g[0] <= -2) & (g[2] < 0)
        print(k, v, bn, "%+.2f [%+.2f, %+.2f]" % tuple(g))
    print(k, "cells that pass:", n, "of 16")
