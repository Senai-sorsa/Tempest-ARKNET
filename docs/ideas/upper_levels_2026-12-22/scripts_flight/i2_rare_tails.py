"""Rare cases 0-18 km (what safety limits use): how often does a real balloon fall outside ALL members, and how good is the 1 % / 99 % limit? DEV 2022-23, look only; recipe seeds a, b, c, default net, Earth-GRAM as ratio only.
Honest members (n) leave a balloon above the largest one with chance 1/(n+1). Limit quality = quantile score at .99 (or .01) of the members' own 99 % value, ratio to recipe seed a, station bootstrap.
Fault = beyond-all rate more than 2 times the honest one with a station bootstrap lower end above 1.3 times. Values: speed, T high/low by band (max over the band), top wind, top 1 km shear, side load index."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
import numpy as np, rebuild_bench as RB, earthgram_global as EG
c, y, _, _ = RB.load(); H = np.asarray(EG.heights(), float); dev = c.year.isin([2022, 2023]).to_numpy(); c = c[dev].reset_index(drop=True); st = c.station.to_numpy(); us = np.unique(st); bt = np.random.default_rng(0).integers(0, len(us), (1000, len(us)))
Y = [y[v][dev].astype(float) for v in "uvT"]; B = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]; bn = ["0-1", "1-5", "5-12", "12-18"]; k1 = np.array([int(np.argmin(abs(H - h - 1000))) for h in H]); okk = np.flatnonzero(abs(H[k1] - H - 1000) < 110); W = H * np.exp(-H / 8000)
def F(u, v, T):
    s = np.hypot(u, v); o = {}
    for (a, b), n in zip(B, bn): k = (H >= a) & (H < b); o[f"top speed {n}"] = s[..., k].max(-1); o[f"warmest {n}"] = (T[..., k] - TM[k]).max(-1); o[f"coldest {n}"] = -(T[..., k] - TM[k]).min(-1); q = okk[k[okk]]; o[f"top 1 km shear {n}"] = np.hypot(u[..., k1[q]] - u[..., q], v[..., k1[q]] - v[..., q]).max(-1); 
    o["side load index"] = (W * s).max(-1) / W.max(); o["top wind 0-18"] = s.max(-1); return o
TM = np.nanmean(Y[2], 0); r = "lr4nf4k_msw3%s_lqm70s50_sshigh_uv_a16blrocap"; arms = {"recipe a": r % "a", "recipe b": r % "b", "recipe c": r % "c", "default net": "dev_model", "Earth-GRAM 2016": "dev_gram", "Earth-GRAM 2026": "dev_gram26m"}; X = {}; ok = np.isfinite(np.stack(Y)).all((0, 2))
for a, f in arms.items():
    if not os.path.exists(f"data/kit/rebuild/{f}.npz"): print("missing", a); continue
    z = np.load(f"data/kit/rebuild/{f}.npz"); X[a] = [z[v][dev].astype(float) for v in "uvT"]; ok &= np.isfinite(np.stack([q.sum(1) for q in X[a]])).all((0, 2))
s_ = st[ok]; t = F(*[q[ok] for q in Y]); N = np.array([(s_ == s).sum() for s in us]); print("cases", ok.sum()); base = None; R0 = []; ps = lambda q, t, p: np.where(t > q, p * (t - q), (1 - p) * (q - t))
for a, x in X.items():
    m = F(*[q[ok] for q in x]); n = x[0].shape[1]; S = {k: ps(np.quantile(m[k], .99, 1), t[k], .99) for k in t}; base = base or S; FF = []; G = "GRAM" in a; print(f"== {a}, members {n}, honest rate {1 / (n + 1):.4f}")
    for k in t:
        e = t[k] > m[k].max(1); E = np.array([e[s_ == s].sum() for s in us]); hr = (E[bt].sum(1) / N[bt].sum(1)) * (n + 1); A, Q = (np.array([z[k][s_ == s].sum() for s in us]) for z in (S, base)); h = 100 * (A[bt].sum(1) / Q[bt].sum(1) - 1); f = e.mean() * (n + 1); lo = np.quantile(hr, .025); FF.append(f); w = "" if G else f"beyond all members {f:5.1f} x honest [{lo:.1f},{np.quantile(hr, .975):.1f}]"
        print(f"  {k:24s} {w}{'  <-- FAULT' if f > 2 and lo > 1.3 else ''}   99 % limit vs recipe a {100 * (A.sum() / Q.sum() - 1):+.0f} % [{np.quantile(h, .025):+.0f},{np.quantile(h, .975):+.0f}]")
    if "recipe" in a: R0.append(np.mean(FF))
    print(f"  mean over the {len(FF)} measures: balloon beyond all members {np.mean(FF) / np.mean(R0):.1f} times as often as with the recipe")
