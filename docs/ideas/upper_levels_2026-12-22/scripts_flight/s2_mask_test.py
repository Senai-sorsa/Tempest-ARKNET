"""Does leaving out the straight-line rows at 50-200 m help a model on later balloons? A small quantile net (2 x 128) on the training pairs: fit on years up to 2015 (120,000 rows), test on 2018-21 (30,000 rows), same settings, two arms:
all rows / only rows whose winds at 10-300 m do not lie on one line. Target: wind gain 10 -> 100 m; inputs: the ERA5 column's speeds and T at 10-1000 m, hour, season. Score: mean pinball loss over 9 quantiles (about CRPS / 2).
Rule, set before the run: masked arm at least 3 % better on ALL test rows and on the measured test rows, station-bootstrap range below 0 on both; 95 % limit exceeded .03-.07 on measured rows."""
import sys; import numpy as np, pandas as pd
import torch; torch.set_num_threads(8)
q = np.load("data/train/balloon_pairs.npz", allow_pickle=True); t = pd.DatetimeIndex(q["time"]); pt = q["point"]; o = q["obs"]; print("obs", o.shape, "era", q["era"].shape, "point", pt.shape)
h = t.hour.values; dy = t.dayofyear.values; Hh = np.array([10, 50, 100, 150, 200, 300.]); ou, ov = o[:, 0, :6].astype("f4"), o[:, 1, :6].astype("f4"); o = None; e = q["era"]; K = [0, 2, 5, 9]
f = (Hh - 10) / 290; ln = lambda a: abs(a - (a[:, :1] + (a[:, -1:] - a[:, :1]) * f)).max(1); s0, s1 = np.hypot(ou[:, 0], ov[:, 0]), np.hypot(ou[:, 2], ov[:, 2]); y = s1 - s0
sp = np.hypot(e[:, 0, K], e[:, 1, K]); X = np.c_[sp, e[:, 2, K], np.sin(h * np.pi / 12), np.cos(h * np.pi / 12), np.sin(dy * .0172), np.cos(dy * .0172)]; e = None
ok = np.isfinite(X).all(1) & np.isfinite(ou + ov).all(1) & (s0 < 40) & ~((s0 > 25) & (s0 > 2.5 * s1)); straight = np.maximum(ln(ou), ln(ov)) < .16;
g = pt; yr = t.year.values; rng = np.random.default_rng(0); print("rows", ok.sum(), "straight share up to 2015 %.2f, 2018-21 %.2f" % (straight[ok & (yr <= 2015)].mean(), straight[ok & (yr >= 2018)].mean()))
te = rng.choice(np.where(ok & (yr >= 2018))[0], 30000, False); Q = np.array([.05, .15, .25, .35, .5, .65, .75, .85, .95]); L = {}; P = {}
def fit(x, t):
    torch.manual_seed(0); m, sd = x.mean(0), x.std(0) + 1e-6; x, v = (torch.tensor((a - m) / sd, dtype=torch.float32) for a in (x, X[te])); t = torch.tensor(t, dtype=torch.float32)[:, None]; w = torch.tensor(Q, dtype=torch.float32)
    net = torch.nn.Sequential(torch.nn.Linear(x.shape[1], 128), torch.nn.SiLU(), torch.nn.Linear(128, 128), torch.nn.SiLU(), torch.nn.Linear(128, len(Q))); op = torch.optim.AdamW(net.parameters(), 2e-3); n = 6000; sc = torch.optim.lr_scheduler.CosineAnnealingLR(op, n)
    for _ in range(n): j = torch.randint(0, len(x), (1024,)); d = t[j] - net(x[j]); l = torch.maximum(w * d, (w - 1) * d).mean(); op.zero_grad(); l.backward(); op.step(); sc.step()
    with torch.no_grad(): return np.sort(net(v).numpy(), 1)
for a, m in (("all", ok & (yr <= 2015)), ("masked", ok & (yr <= 2015) & ~straight)):
    i = rng.choice(np.where(m)[0], 120000, False); P[a] = fit(X[i], y[i]); d = y[te][:, None] - P[a]; L[a] = np.maximum(Q * d, (Q - 1) * d).mean(1)
u, gi = np.unique(g[te], return_inverse=True)
for nm, k in (("all test rows", np.ones(len(te), bool)), ("measured rows", ~straight[te]), ("straight rows", straight[te])):
    A, B = (np.bincount(gi[k], L[a][k], len(u)) for a in ("all", "masked")); r = rng.integers(0, len(u), (1000, len(u))); b = 100 * (B[r].sum(1) / A[r].sum(1) - 1)
    print(f"{nm:14s} n {k.sum():5d} score masked against all {100 * (B.sum() / A.sum() - 1):+.1f} % [{np.quantile(b, .025):+.1f},{np.quantile(b, .975):+.1f}] | real mean {y[te][k].mean():.2f}, middle of the fit: all {P['all'][k, 4].mean():.2f}, masked {P['masked'][k, 4].mean():.2f} | above 95 %: {np.mean(y[te][k] > P['all'][k, 8]):.3f}, {np.mean(y[te][k] > P['masked'][k, 8]):.3f} | below 5 %: {np.mean(y[te][k] < P['all'][k, 0]):.3f}, {np.mean(y[te][k] < P['masked'][k, 0]):.3f}", flush=True)
