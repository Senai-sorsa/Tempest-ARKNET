"""Does the fair CRPS over-credit members recentred on another mean (the 3-seed mean swap)? X' = X - mean(X) + m3: members are no longer independent, so
the 1/(M-1) pair term credits (1 - Var(noise m3) / Var(noise m)) / (2M) of the CRPS that a new draw would not have. Reports, for each seed as the base:
rho = member-noise correlation of the seeds (split halves), the swap gain as scored, the gain with that credit removed, and a split-sample cross-check
(shift from members 51-100 applied to 1-50, its extra noise removed). DEV 2022-23, diagnostic."""
import numpy as np, pandas as pd
from bench_decomp import get, fair, R, BAND, V
c = pd.read_csv(R + "dev_cases.csv"); sel = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()[sel]; us = np.unique(st); rng = np.random.default_rng(0)
ix = [np.flatnonzero(st == s) for s in us]; bt = [np.concatenate([ix[q] for q in rng.integers(0, len(us), len(us))]) for _ in range(300)]
g = rng.normal(size=(40000, 20, 1)); t = rng.normal(size=(40000, 1)); r = fair(g - g.mean(1, keepdims=True), t).mean() * np.pi ** .5
assert abs(r - (1 - 1 / 40)) < .012, r      # known truth: recentring on the exact mean scores 1 - 1/(2M) of the ideal instead of 1
rows = {}
for v in V:
    y = get("dev_truth", sel, v); X = [get(f"gxs_lr4nf4k_s{s}", sel, v) for s in (100, 200, 300)]
    y = np.where(np.isfinite(sum(x.mean(1) for x in X)), y, np.nan)
    m = [x.mean(1) for x in X]; h = [x[:, :50].mean(1) - x[:, 50:].mean(1) for x in X]; m3 = sum(m) / 3; h3 = sum(h) / 3
    F = [fair(x, y) for x in X]; W = [fair(x - (a - m3)[:, None], y) for x, a in zip(X, m)]
    m2 = [x[:, 50:].mean(1) for x in X]; m32 = sum(m2) / 3
    F1 = [fair(x[:, :50], y) for x in X]; P = [fair(x[:, :50] - (a - m32)[:, None], y) for x, a in zip(X, m2)]
    for bn, j in BAND.items():
        q = lambda a: np.nanmean(a[:, j], 1); o = {}
        cc = [np.nansum(h[a][:, j] * h[b][:, j]) / np.sqrt(np.nansum(h[a][:, j] ** 2) * np.nansum(h[b][:, j] ** 2)) for a, b in ((0, 1), (0, 2), (1, 2))]; o["rho"] = round(np.mean(cc), 2)
        for i, s in enumerate((100, 200, 300)):
            nr = np.nansum(h3[:, j] ** 2) / np.nansum(h[i][:, j] ** 2); credit = 100 * (1 - nr) / 200
            extra = 100 * np.nansum((h3 - h[i])[:, j] ** 2) / np.nansum(h[i][:, j] ** 2) / 100     # shift noise variance / (2 * member variance), %
            f, w = q(F[i]), q(W[i]); d = 100 * (np.nanmean(w) / np.nanmean(f) - 1); bs = [100 * (np.nanmean(w[k]) / np.nanmean(f[k]) - 1) for k in bt]; lo, hi = np.percentile(bs, [2.5, 97.5])
            o[f"s{s} scored"] = f"{d:+.2f} [{lo:+.2f},{hi:+.2f}]"; o[f"s{s} clean"] = f"{d + credit:+.2f} [{lo + credit:+.2f},{hi + credit:+.2f}]"
            o[f"s{s} split"] = round(100 * (np.nanmean(q(P[i])) / np.nanmean(q(F1[i])) - 1) - extra, 2)
        rows[f"{v} {bn}"] = o
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 50); print(pd.DataFrame(rows).T.to_string())
