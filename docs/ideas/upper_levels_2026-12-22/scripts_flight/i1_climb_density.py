"""Climb density 0-18 km on the DEV balloons (2022-23, look only), recipe against Earth-GRAM 2016 / 2026. The bench holds T and wind only, so every arm gets the SAME surface pressure (the balloon's own): this judges the temperature and wind part, not the pressure part.
rho(z) = p/(R T), p by the hydrostatic rule from the arm's own T (dry, constant gravity, same for the balloon). Vehicle speed V = sqrt(2 a z), a = 12 m/s2 net (slow climb) and 40 m/s2 (sounding rocket), launch towards the east.
Measures: density at 2, 5, 10, 15 km; drag sum int rho V^2 dz; the same against the air (V - u); peak dynamic pressure and its height; side load index max rho |wind| V. Fair CRPS as ratio to the recipe, station bootstrap; balloon outside the runs' 5-95 %. Earth-GRAM only as a ratio.
Weak = Earth-GRAM ties or beats the recipe, or the balloon is outside the 5-95 % range in more than 15 % of cases."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
import numpy as np, rebuild_bench as RB, earthgram_global as EG
c, y, _, _ = RB.load(); H = np.asarray(EG.heights(), float); dev = c.year.isin([2022, 2023]).to_numpy(); c = c[dev].reset_index(drop=True); Y = {v: y[v][dev].astype(float) for v in "uvT"}
st = c.station.to_numpy(); us = np.unique(st); rng = np.random.default_rng(0); bt = rng.integers(0, len(us), (2000, len(us))); G = 9.80665; RGAS = 287.05; dz = np.diff(H)
sp = np.full(len(c), np.nan)
for s, ix in c.groupby("station").indices.items():
    z = np.load(f"data/igra_heights/{s}.npz"); t = z["time"]; tc = c.time_utc.to_numpy()[ix].astype("M8[h]"); j = np.clip(np.searchsorted(t, tc), 0, len(t) - 1); g = t[j] == tc; sp[ix[g]] = z["sfc"][j[g], 1]
print("cases", len(c), "with surface pressure", np.isfinite(sp).sum())
def rho(T, p0):
    lp = np.log(p0)[..., None] - G / RGAS * 10 / T[..., :1]; l = -G / RGAS * dz * .5 * (1 / T[..., 1:] + 1 / T[..., :-1])
    return np.exp(np.concatenate([lp, lp + np.cumsum(l, -1)], -1)) / (RGAS * T)
fine = np.arange(50, 18001, 50.); w = np.array([np.interp(fine, H, e) for e in np.eye(44)]).T
def meas(u, v, T, p0):
    r = np.exp(np.log(rho(T, p0)) @ w.T); u, v = u @ w.T, v @ w.T; o = {f"density {k} km": r[..., int(k * 20) - 1] for k in (2, 5, 10, 15)}
    for a, n in ((12, "slow"), (40, "fast")):
        V = np.sqrt(2 * a * fine); q = .5 * r * V ** 2; qa = .5 * r * ((V - u) ** 2 + v ** 2)
        o.update({f"drag sum, {n}": q.sum(-1), f"drag sum with wind, {n}": qa.sum(-1), f"peak pressure, {n}": q.max(-1), f"peak pressure with wind, {n}": qa.max(-1), f"height of peak, {n}": fine[qa.argmax(-1)] / 1e3, f"side load, {n}": (r * np.hypot(u, v) * V).max(-1)})
    return o
def crps(x, t): M = x.shape[1]; return abs(x - t[:, None]).mean(1) - (np.sort(x, 1) * (2 * np.arange(1, M + 1) - M - 1)).sum(1) / (M * (M - 1))
arms = {"recipe": "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap", "default 0-18 km net": "dev_model", "Earth-GRAM 2016": "dev_gram", "Earth-GRAM 2026": "dev_gram26m"}; X = {}
ok = np.isfinite(sp) & np.isfinite(np.stack(list(Y.values()))).all((0, 2))
for a, f in arms.items(): z = np.load(f"data/kit/rebuild/{f}.npz"); X[a] = [z[v][dev].astype(float) for v in "uvT"]; ok &= np.isfinite(np.stack([q.sum(1) for q in X[a]])).all((0, 2))
print("common cases", ok.sum()); s_ = st[ok]; t = meas(*[Y[v][ok] for v in "uvT"], sp[ok]); base = None
for a, x in X.items():
    m = meas(*[q[ok] for q in x], np.repeat(sp[ok][:, None], x[0].shape[1], 1)); S = {k: crps(m[k], t[k]) for k in t}; base = base or S; print("==", a)
    for k in t:
        lo, hi = np.quantile(m[k], [.05, .95], 1); A, B = (np.array([q[k][s_ == s].sum() for s in us]) for q in (S, base)); h = 100 * (A[bt].sum(1) / np.maximum(B[bt].sum(1), 1e-9) - 1)
        print(f"  {k:32s} score vs recipe {100 * (A.sum() / B.sum() - 1):+6.1f} % [{np.quantile(h, .025):+.1f},{np.quantile(h, .975):+.1f}]" + ("" if "GRAM" in a else f"  outside: low {np.mean(t[k] < lo):.3f} high {np.mean(t[k] > hi):.3f}") + (f"  bias / balloon sd {(m[k].mean(1) - t[k]).mean() / t[k].std():+.3f}" if a == "recipe" else ""))
