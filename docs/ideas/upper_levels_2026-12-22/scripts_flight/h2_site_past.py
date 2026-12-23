"""Site memory: correct the V3 members at one site with that site's own past. Two inputs: (F) past balloons, all heights; (S) only the past SURFACE temperature (what any airport weather station has).
For each case: past mean P(z) of the site = weighted mean of its balloons before the case's cutoff, day-of-year kernel 20 d, same local time (+-1.5 h), last L years. Shift = a(z) (P - member mean), a fitted by least squares on the 2019-21 bench cases with the
site itself left out (a from the other stations) and P from years before 2019 only. S: shift of all heights = k(z) (P_T(surface) - member T at 10 m). Then scored once on DEV 2022-23 with P from years <= 2021. Spread untouched (F1) or also scaled by b(z) of the log ratio past sd / member sd (F2).
Pass rule, set before the DEV run: 0-1 km T, u, v all not worse and at least one of T 0-1, dT 1 km 0-1 at least 5 % better, station bootstrap CI below 0; no band of u, v, T worse with CI above 0."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, earthgram_global as EG
H = np.asarray(EG.heights(), float); K = "data/kit/rebuild/"; V = ("u", "v", "T"); S = sys.argv[1]
def past(cases, cut, L):
    n = len(cases); mu = np.full((n, 3, 44), np.nan); sd = mu.copy(); neff = np.zeros(n); t2 = np.full(n, np.nan); tc = pd.to_datetime(cases.time_utc).to_numpy()
    for s, ix in cases.groupby("station").indices.items():
        z = np.load(f"data/igra_heights/{s}.npz"); t = z["time"]; y = t.astype("M8[Y]").astype(int) + 1970; k = (y <= cut) & (y > cut - L); t = t[k]; assert np.allclose(z["heights"][:44], H)
        x = np.stack([z[v][k][:, :44].astype(float) for v in V], 1); x[x < -9000] = np.nan; x /= 10; sf = z["sfc"][k][:, 0].astype(float); doy = (t.astype("M8[D]") - t.astype("M8[Y]")).astype(int); hr = (t - t.astype("M8[D]")).astype("m8[h]").astype(int)
        for i in ix:
            d0 = pd.Timestamp(tc[i]); dd = (doy - d0.dayofyear + 1 + 182.6) % 365.25 - 182.6; dh = (hr - d0.hour + 12) % 24 - 12; w = np.exp(-.5 * (dd / 20) ** 2) * (abs(dh) <= 1.5) * (abs(dd) < 50)
            j = w > 0; 
            if j.sum() < 30: continue
            W = w[j][:, None, None] * np.isfinite(x[j]); X = np.nan_to_num(x[j]); m = W.sum(0); m[m < 15] = np.nan; mu[i] = (W * X).sum(0) / m; sd[i] = np.sqrt((W * (X - np.nan_to_num(mu[i])) ** 2).sum(0) / m); neff[i] = j.sum()
            q = np.isfinite(sf[j]); t2[i] = np.average(sf[j][q], weights=w[j][q]) if q.sum() > 15 else np.nan
    return mu, sd, neff, t2
def members(f, idx=None):
    z = np.load(K + f + ".npz"); x = np.stack([z[v].astype(np.float32) for v in V], 1); return x if idx is None else x[idx]
def crps(x, t): x = np.sort(x, 1); N = x.shape[1]; r = (2 * np.arange(1, N + 1) - N - 1)[None, :, None]; return abs(x - t[:, None]).mean(1) - (x * r).sum(1) / (N * (N - 1))
b = pd.read_csv(K + "b5_cases.csv"); d = pd.read_csv(K + "dev_cases.csv"); keep = d.year.isin([2022, 2023]).to_numpy(); d = d[keep].reset_index(drop=True)
zt = np.load(K + "b5_truth.npz"); Yb = np.stack([zt[v] for v in V], 1).astype(float); zt = np.load(K + "dev_truth.npz"); Yd = np.stack([zt[v][keep] for v in V], 1).astype(float)
Mb = members("b5_lr4nf4k_msw3a"); Md = members("lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap", keep); mb, sb, md, sdv = Mb.mean(2), Mb.std(2), Md.mean(2), Md.std(2); us = np.unique(d.station); rng = np.random.default_rng(0); bt = rng.integers(0, len(us), (1000, len(us)))
B = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]; bn = ["0-1", "1-5", "5-12", "12-18"]; k1 = np.array([int(np.argmin(abs(H - h - 1000))) for h in H]); okk = abs(H[k1] - H - 1000) < 110
def sm(a):  # light smoothing in height
    k = np.exp(-.5 * ((np.arange(44)[:, None] - np.arange(44)) / 1.5) ** 2); return a @ (k / k.sum(1, keepdims=True)).T
def fit(x, y, st):   # least squares slope per var, height, with each station left out
    x, y = np.where(np.isfinite(x * y), x, 0), np.where(np.isfinite(x * y), y, 0); N, D = (x * y).sum(0), (x * x).sum(0); return {s: sm((N - (x * y)[st == s].sum(0)) / (D - (x * x)[st == s].sum(0))) for s in np.unique(st)}
def score(x): return np.concatenate([np.stack([crps(x[:, v], Yd[:, v]) for v in range(3)], 1), crps(np.where(okk, x[:, 2][..., k1] - x[:, 2], np.nan), np.where(okk, Yd[:, 2][:, k1] - Yd[:, 2], np.nan))[:, None]], 1)
base = score(Md); stb, std = b.station.to_numpy(), d.station.to_numpy(); rows = {}
def rep(name, x):
    s = score(x); out = []
    for v, n in enumerate(["u", "v", "T", "dT"]):
        for i, (lo, hi) in enumerate(B):
            c = (H >= lo) & (H <= hi); p, q = s[:, v][:, c], base[:, v][:, c]; f = np.isfinite(p * q); A = np.array([np.where(f, p, 0)[std == k].sum() for k in us]); Q = np.array([np.where(f, q, 0)[std == k].sum() for k in us]); h = 100 * (A[bt].sum(1) / Q[bt].sum(1) - 1); out.append(f"{n} {bn[i]}: {100 * (A.sum() / Q.sum() - 1):+.1f} [{np.quantile(h, .025):+.1f},{np.quantile(h, .975):+.1f}]")
    print(name); [print("   ", " | ".join(out[i:i + 4])) for i in range(0, 16, 4)]; sys.stdout.flush()
for L in (10, 30):
    Pb, Sb, nb, tb = past(b, 2018, L); Pd, Sd, nd, td = past(d, 2021, L); print(f"L={L} y: cases with a past {np.mean(nb > 0):.2f} {np.mean(nd > 0):.2f}, median count {np.median(nd[nd > 0]):.0f}")
    print("  mean |past - members| T by height 10 m, 1, 5, 10, 16 km:", [round(float(np.nanmean(abs(Pd - md)[:, 2, int(np.argmin(abs(H - h)))])), 2) for h in (10, 1000, 5000, 10000, 16000)])
    a = fit(Pb - mb, Yb - mb, stb); amean = np.mean(list(a.values()), 0); print("  weight a at 10 m, 200 m, 1, 3, 10, 16 km:", {V[v]: np.round(amean[v][[int(np.argmin(abs(H - h))) for h in (10, 200, 1000, 3000, 10000, 16000)]], 2).tolist() for v in range(3)})
    sh = np.nan_to_num(np.stack([np.clip(a[s], 0, 1) for s in std]) * (Pd - md)); rep(f"F1 past balloons, mean, L={L}", Md + sh[:, :, None])
    lr = fit(np.log(Sb / sb), np.log(np.maximum(abs(Yb - mb - np.stack([np.clip(a[s], 0, 1) for s in stb]) * np.nan_to_num(Pb - mb)), .05) / sb) + .635, stb); f = np.exp(np.nan_to_num(np.stack([np.clip(lr[s], 0, 1) for s in std]) * np.log(Sd / sdv))); rep(f"F2 also spread, L={L}", md[:, :, None] + sh[:, :, None] + (Md - md[:, :, None]) * f[:, :, None])
    e0b, e0d = Pb[:, 2, 0] - mb[:, 2, 0], Pd[:, 2, 0] - md[:, 2, 0]; ks = fit(np.repeat(e0b[:, None, None], 44, 2) * np.array([0, 0, 1])[None, :, None] + 1e-9, Yb - mb, stb); sh = np.stack([ks[s] for s in std]) * np.nan_to_num(e0d)[:, None, None]; sh[:, :2] = 0; print("  k of the surface shift on T:", np.round(np.mean([ks[s][2] for s in ks], 0)[[0, 4, 8, 10, 13, 17]], 2)); rep(f"S past surface T only, L={L}", Md + sh[:, :, None])
np.savez(S + "/h2.npz", Pd=Pd, Sd=Sd, a=amean)
