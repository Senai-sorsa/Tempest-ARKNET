"""19-34 km sampler: does training on recent records help (t2: 1 km wind steps in the 1990s records are 25-30 % smaller)? Three small refits with the trainer of s1.110 (same net, same number of steps, fit <= 2020, links from 2021), CPU:
A all years 1991-2020; B 2009-2020 only; C all years with the record year as an extra input, served at 2020. Tested on balloons 2022-23, stations not used in training and all others apart.
Rule, set before the run: an arm goes to the plan if on 2022-23 the mean CRPS over u, v (all heights) and the 1 km wind-step CRPS are both below A with station ranges below 0, T no more than .3 % worse, and the gain on one of them is >= 1 %. Seed 0; the best arm is repeated with seed 1."""
import sys, numpy as np, torch; sys.path[:0] = [".", "scripts/global"]; torch.set_num_threads(4)
import strat_ext as S
from tempest.output.strat_ext import EXT_M
arm, seed = sys.argv[1], int(sys.argv[2]); d = S.load_rows(); yr = d["time"].astype("datetime64[Y]").astype(int) + 1970; keep = yr <= 2023; d = {k: (v if k == "station" else v[keep]) for k, v in d.items()}; yr = yr[keep]
ok = np.all([np.isfinite(d[v + "_c"]).all(1) for v in "uvT"], 0); far = ~S.test_station_mask(d)[d["st"]]; rng = np.random.default_rng(seed); tab = S.qbo_table(); tr = np.flatnonzero(ok & far & (yr <= 2020) & (yr >= (2009 if arm == "B" else 1991))); tr = rng.permutation(tr)
o = tr[np.argsort(d["st"][tr], kind="stable")]; _, i, c = np.unique(d["st"][o], return_index=True, return_counts=True); rank = np.arange(len(o)) - np.repeat(i, c); tr = np.sort(rng.choice(o[rank < 8000], 1000000, False))
def xy(k, y=None): X, Y = S.xy(d, k, tab); return (np.c_[X, ((yr[k] if y is None else np.full(len(k), y)) - 2006) / 10].astype("f4") if arm == "C" else X), Y
va = np.flatnonzero(ok & far & (yr == 2021)); va = np.sort(rng.choice(va, min(len(va), 120000), False)); te = np.flatnonzero(ok & (yr >= 2022)); te = np.sort(np.random.default_rng(9).choice(te, 150000, False))
w, vl = S.fit(*xy(tr), *xy(va, 2020), epochs=8, seed=seed); m = S._Loaded(w, True); Xv, Yv = xy(va, 2020); L = S.copula(m, Xv, Yv); C = L @ L.T; X, Y = xy(te, 2020); mu, sd = m.predict(X); n = len(EXT_M)
from scipy.stats import norm
cr = lambda mu, s, y: s * ((y - mu) / s * (2 * norm.cdf((y - mu) / s) - 1) + 2 * norm.pdf((y - mu) / s) - 1 / np.sqrt(np.pi)); a = cr(mu, sd, Y); Z = (Y - mu) / sd
j = np.concatenate([np.arange(v * n, v * n + 11) for v in range(3)]); s = np.sqrt(sd[:, j] ** 2 + sd[:, j + 1] ** 2 - 2 * C[j, j + 1] * sd[:, j] * sd[:, j + 1]); b = cr(mu[:, j + 1] - mu[:, j], s, Y[:, j + 1] - Y[:, j]); zs = (Y[:, j + 1] - Y[:, j] - mu[:, j + 1] + mu[:, j]) / s
np.savez(f"{sys.argv[3]}/t3_{arm}{seed}.npz", a=a.astype("f4"), b=b.astype("f4"), st=d["st"][te], far=far[te], lat=d["lat"][te], z=Z.astype("f4"), zs=zs.astype("f4"))
print(arm, seed, "rows", len(tr), "val %.4f" % vl, "spread check (rms z) u v T levels:", *("%.3f" % np.sqrt(np.nanmean(Z[:, v * n:v * n + n] ** 2)) for v in range(3)), "| steps:", *("%.3f" % np.sqrt(np.nanmean(zs[:, v * 11:v * 11 + 11] ** 2)) for v in range(3)))
