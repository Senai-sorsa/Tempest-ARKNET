"""S5b check of s5: are the 18-34 km members really rougher than the air, or is it my emulation? usage: s5b_check.py <folder with s34_rows.npz>
Same 600-row recipe as s5 (balloon tops 1991-2021, stations never trained on, 15-70 deg). D2 as in s5, centres 22..32 km, 2 km steps. Members are drawn by the
served function StratExt.sample itself (20 seeds) and by my matrix form. Truth = the same balloons, rows with all levels.
RULE: emulation right if both member forms agree within 3 %; members too rough if their D2 sd is > 15 % above the balloons' on the same rows."""
import os, sys; os.environ["S34"] = os.path.abspath(sys.argv[1]); os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..")); sys.path.insert(0, "docs/ideas/upper_levels_2026-12-22/scripts_strat_18_34")
import numpy as np, lib as sl
rng = np.random.default_rng(5); M = sl.M; al = np.abs(M["lat"]); pool = np.flatnonzero((M["grp"] == 2) & (al >= 15) & (al < 70) & (M["elev"] < 500) & (M["yr"] <= 2021)); i0 = np.sort(rng.choice(pool, 6000, False)); X, Y = sl.xy(i0); ok = np.isfinite(X).all(1); i0, X, Y = i0[ok], X[ok], Y[ok]
E = sl.EXT_M; ne = len(E); lv = [int(np.flatnonzero(E == h)[0]) for h in range(20000, 35000, 2000)]; mu, sd = sl.EXT.predict(X); top = {v: sl.get(v, i0, sl.IC) for v in sl.VARS}
rb = lambda x: 1.4826 * np.median(np.abs(x - np.median(x, 0)), 0); D = lambda x: x[..., 2:] - 2 * x[..., 1:-1] + x[..., :-2]; f = lambda x: " ".join("%5.2f" % v for v in x)
S1 = [sl.EXT.sample(M["lat"][i0], M["lon"][i0], M["time"][i0], M["elev"][i0], top, M["qbo"][i0], seed=s) for s in range(20)]
S2 = [mu + sd * (rng.standard_normal(mu.shape) @ sl.EXT.L.T) for _ in range(20)]
print("rows", len(i0), "centres km 22 24 26 28 30 32")
for j, v in enumerate(sl.VARS):
    y = Y[:, j * ne:(j + 1) * ne][:, lv]; k = np.isfinite(y).all(1); print(v, "rows with all levels", int(k.sum()))
    a = np.concatenate([D(s[v][k][:, lv]) for s in S1]); b = np.concatenate([D(s[k][:, j * ne:(j + 1) * ne][:, lv]) for s in S2]); t = D(y[k])
    print("  balloons            ", f(rb(t))); print("  members, served code", f(rb(a))); print("  members, my form    ", f(rb(b))); print("  members' mean only  ", f(rb(D(mu[k][:, j * ne:(j + 1) * ne][:, lv])))); print("  ratio member/balloon", f(rb(a) / rb(t)))
    for lo, hi in ((15, 35), (35, 55), (55, 70)):
        q = k & (al[i0] >= lo) & (al[i0] < hi); print("    %d-%d deg n %4d ratio" % (lo, hi, q.sum()), f(rb(np.concatenate([D(s[v][q][:, lv]) for s in S1])) / rb(D(Y[q][:, j * ne:(j + 1) * ne][:, lv]))))
