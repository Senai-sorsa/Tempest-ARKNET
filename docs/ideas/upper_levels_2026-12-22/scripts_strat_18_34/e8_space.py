"""Experiment: noise tied over distance. Today two sites get either independent noise (different seeds) or identical noise (same seed).
kernel: corr of the standardised noise between two sites = c * exp(-d / L), c and L per variable and height, fitted on same-hour pairs of training stations (grp 0) up to 2020; judged on 2021 pairs (grp 1 and 2, unseen year). Shipped net strat_v2_fit2021, its mean and spread are not touched.
RULE: CRPS of the difference and of the average of two sites 0-1500 km apart (19-30 km, u v T) better than BOTH independent and identical noise with the 95 % CI (14-day blocks) clear of 0, and cov90 of both within 0.85-0.95. Breakthrough = 5 % or more against the better of the two."""
from lib import *
from scipy.optimize import curve_fit
HS = [1, 4, 7, 9, 11]; C = [v * E + h for v in range(3) for h in HS]; R = np.random.default_rng(0)
def pairs(q, nt):
    t = M["time"][q].astype("datetime64[h]").astype(int); o = np.argsort(t, kind="stable"); q, t = q[o], t[o]; u, s, n = np.unique(t, return_index=True, return_counts=True); k = np.flatnonzero(n > 1); k = R.permutation(k)[:nt]; A, B = [], []
    for j in k: a, b = np.triu_indices(min(n[j], 90), 1); w = np.arange(s[j], s[j] + n[j]) if n[j] <= 90 else R.permutation(np.arange(s[j], s[j] + n[j]))[:90]; A.append(q[w[a]]); B.append(q[w[b]])
    a, b = np.concatenate(A), np.concatenate(B); f = lambda i: np.stack([np.cos(np.radians(M["lat"][i])) * np.cos(np.radians(M["lon"][i])), np.cos(np.radians(M["lat"][i])) * np.sin(np.radians(M["lon"][i])), np.sin(np.radians(M["lat"][i]))])
    d = 6371 * np.arccos(np.clip((f(a) * f(b)).sum(0), -1, 1)); m = (d > 20) & (d < 4000); return a[m], b[m], d[m]
def z_(i): u, k = np.unique(i, return_inverse=True); X, Y = xy(u); mu, sd = EXT.predict(X); return k, Y[:, C], mu[:, C], sd[:, C]
def load(q, nt):
    a, b, d = pairs(q, nt); s = R.permutation(len(a))[:150000]; a, b, d = a[s], b[s], d[s]; k, Y, m, sd = z_(np.r_[a, b]); n = len(a); return a, d, k[:n], k[n:], Y, m, sd
a, d, ka, kb, Y, m, s = load(np.flatnonzero((M["grp"] == 0) & (M["yr"] <= 2020)), 6000); z = np.clip((Y - m) / s, -4, 4); print("fit pairs", len(a), "within 1500 km", (d < 1500).sum())
ed = np.r_[0, 300, 600, 900, 1200, 1600, 2000, 2500, 3000, 4000]; K = np.zeros((len(C), 2)); f = lambda x, c, L: c * np.exp(-x / L)
for j in range(len(C)):
    xx, rr, w = [], [], []
    for lo, hi in zip(ed[:-1], ed[1:]):
        q = (d >= lo) & (d < hi) & np.isfinite(z[ka, j] + z[kb, j])
        if q.sum() > 50: xx.append(d[q].mean()); rr.append(np.corrcoef(z[ka[q], j], z[kb[q], j])[0, 1]); w.append(1 / np.sqrt(q.sum()))
    K[j] = curve_fit(f, xx, rr, (.8, 1000), sigma=w, bounds=([0, 100], [.98, 6000]))[0]
for v in range(3): print("  ", VARS[v], "c, L km at", [int(EXT_M[h] / 1000) for h in HS], [f"{c:.2f} {L:.0f}" for c, L in K[v * 5:v * 5 + 5]])
a, d, ka, kb, Y, m, s = load(np.flatnonzero((M["grp"] >= 1) & (M["yr"] == 2021)), 500); g = M["time"][a].astype("datetime64[D]").astype(int) // 14; top = np.stack([get(v, np.unique(np.r_[a]), [IC[2]])[:, 0] for v in VARS]) if False else None
rho = f(d[:, None], K[:, 0], K[:, 1]); q0 = d < 1500; print("judge pairs", len(a), "within 1500", q0.sum())
for nm, sg in (("difference", -1), ("average", 1)):
    e = (Y[ka] + sg * Y[kb]) - (m[ka] + sg * m[kb]); sa, sb = s[ka], s[kb]; O = {}
    for n, r in (("independent", 0.0), ("identical", 1.0), ("kernel", rho)): v = np.sqrt(np.maximum(sa**2 + sb**2 + 2 * sg * r * sa * sb, 1e-2)); O[n] = (crps_g(e, 0, v), np.where(np.isfinite(e), np.abs(e) < 1.645 * v, np.nan))
    for v in range(3):
        c = slice(v * 5, v * 5 + 5)
        for lo, hi in ((0, 1500), (0, 300), (300, 700), (700, 1500), (1500, 3000)):
            q = (d >= lo) & (d < hi); t = []
            for n in ("independent", "identical"): x = (O["kernel"][0] - O[n][0])[q][:, c]; t.append("vs %s %+.1f %% [%+.1f,%+.1f]" % ((n,) + boot(np.nanmean(x, 1), g[q], np.nanmean(O[n][0][q][:, c], 1))))
            print(f"  {nm:10s} {VARS[v]} {lo}-{hi} km: ", "  ".join(t), "| cov90 " + " ".join(f"{n} {np.nanmean(O[n][1][q][:, c]):.2f}" for n in O))
