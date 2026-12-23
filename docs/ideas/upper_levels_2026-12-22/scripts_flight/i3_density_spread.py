"""Air density 1-18 km: why is the recipe a little too narrow near 5 km, and what repairs it? No training; same surface pressure for all (the balloon's own).
d ln rho = d ln p - dT/T: near 5-8 km the two parts almost cancel, so the density spread hangs on the link between T at the height and the mean T of the layer below.
Shown per height: error / spread for T, ln p, ln rho (1 = right) and the T - ln p link of members and of real errors. Arms on DEV 2022-23: recipe, member snap (s1.191), both with T departures x k (triangle 3-7 km, peak 5 km = DN1b).
k is chosen on 2019-21 (b5 members before the late recipe steps) by the density CRPS mean over 3-7 km, grid 1 ... 1.3.
Rule set before the run (DEV, each of seeds a, b, c, recipe + chosen k): density 4-6 km outside 5-95 % at most .14 and CRPS better by .5 % with the range below 0; density at 1-3 and 8-18 km and T in every band not worse than .3 %."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
H = np.asarray(EG.heights(), float); G, RGAS = 9.80665, 287.05; dz = np.diff(H); R = "data/kit/rebuild/"; KM = np.arange(1, 19); ik = [int(np.argmin(abs(H - 1000 * k))) for k in KM]; tri = np.clip(1 - abs(H - 5000) / 2000, 0, 1)
def lnp(T): l = -G / RGAS * dz * .5 * (1 / T[..., 1:] + 1 / T[..., :-1]); return np.concatenate([-G / RGAS * 10 / T[..., :1], -G / RGAS * 10 / T[..., :1] + np.cumsum(l, -1)], -1)
def f(T): p = lnp(T); return {"T": T, "ln p": p, "ln rho": p - np.log(T)}                       # the shared surface pressure drops out of ln rho differences
def wide(T, k): m = T.mean(1, keepdims=True); return m + (T - m) * (1 + (k - 1) * tri)
def crps(x, t): M = x.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]; return abs(x - t[:, None]).mean(1) - (w * np.sort(x, 1)).sum(1) / (M * (M - 1))
def out(x, t): lo, hi = np.quantile(x, [.05, .95], 1); return (t < lo) | (t > hi)
def ss(x, t): M = x.shape[1]; return np.sqrt(((x.mean(1) - t) ** 2).mean(0) / (x.var(1, ddof=1).mean(0) * (1 + 1 / M)))
def link(a, b): return (a * b).mean((0, 1)) / np.sqrt((a * a).mean((0, 1)) * (b * b).mean((0, 1)))
def table(n, T, t):
    m, y = f(T), f(t); print(f"  {n}: error / spread at 1 ... 18 km")
    for q in m: print(f"    {q:7s}", " ".join(f"{v:5.2f}" for v in ss(m[q], y[q])[ik]))
    d = {q: m[q] - m[q].mean(1, keepdims=True) for q in m}; e = {q: (y[q] - m[q].mean(1))[:, None] for q in m}
    print("    link T - ln p, members", " ".join(f"{v:5.2f}" for v in link(d["T"], d["ln p"])[ik])); print("    link T - ln p, real   ", " ".join(f"{v:5.2f}" for v in link(e["T"], e["ln p"])[ik])); print("    density outside 5-95 %", " ".join(f"{v:5.2f}" for v in out(m["ln rho"], y["ln rho"]).mean(0)[ik]), flush=True)
c = pd.read_csv(R + "b5_cases.csv"); t = np.load(R + "b5_truth.npz")["T"].astype(float); T = np.load(R + "b5_lr4nf4k_msw3a.npz")["T"].astype(float); ok = np.isfinite(t).all(1) & np.isfinite(T).all((1, 2)); t, T = t[ok], T[ok]; print("2019-21 cases", ok.sum()); table("2019-21 members", T, t)
j = (H >= 3000) & (H <= 7000); K = np.arange(1, 1.31, .05); sc = [crps(f(wide(T, k))["ln rho"], f(t)["ln rho"])[:, j].mean() for k in K]; k = K[int(np.argmin(sc))]; print("k grid", K.round(2), "density CRPS change %", (100 * (np.array(sc) / sc[0] - 1)).round(2), "chosen", round(k, 2))
c, y, _, _ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()[dev]; t0 = y["T"][dev].astype(float); ok = np.isfinite(t0).all(1); B = [(10, 1000), (1001, 5000), (5001, 12000), (12001, 18000)]
for s in "abc":
    b = f"lr4nf4k_msw3{s}_lqm70s50_sshigh_uv_a16blrocap"; X = {n: np.load(R + q + ".npz")["T"][dev][ok].astype(float) for n, q in (("recipe", b), ("snap", b + "snap"))}; t = t0[ok]; s_ = st[ok]; us = np.unique(s_); bt = np.random.default_rng(0).integers(0, len(us), (2000, len(us)))
    X |= {f"recipe k {k:.2f}": wide(X["recipe"], k), f"snap k {k:.2f}": wide(X["snap"], k)}; print(f"== seed {s}, DEV cases {ok.sum()}"); base = None
    if s == "a": table("recipe", X["recipe"], t); table("snap", X["snap"], t)
    for n, T in X.items():
        m, yy = f(T), f(t); C = {q: crps(m[q], yy[q]) for q in ("T", "ln rho")}; base = base or C; o = out(m["ln rho"], yy["ln rho"]); r = []
        def ch(q, sel): A, Q = (np.array([z[q][s_ == u][:, sel].sum() for u in us]) for z in (C, base)); h = 100 * (A[bt].sum(1) / Q[bt].sum(1) - 1); return f"{100 * (A.sum() / Q.sum() - 1):+.2f} [{np.quantile(h, .025):+.2f},{np.quantile(h, .975):+.2f}]"
        mid = (H >= 4000) & (H <= 6000); print(f"  {n:14s} density 4-6 km: outside {o[:, mid].mean():.3f}, CRPS % {ch('ln rho', mid)}; 1-3 km {ch('ln rho', (H >= 1000) & (H <= 3000))}; 8-18 km {ch('ln rho', H >= 8000)}; T bands " + "; ".join(ch("T", (H >= a) & (H <= z)) for a, z in B), flush=True)
