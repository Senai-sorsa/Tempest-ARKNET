"""Diagnostic: regression of (truth - station clim mean) on (model mean - station clim mean), split into the part that is fixed per station x season
and the rest (year, indices, month inside the season, hour). Slope 1 = the model's departures from climatology are right on average, 0 = noise.
b5 = 2019-21 (inside the fine-tune years), dev = 2022-23 (independent). Station-bootstrap 95 % intervals; DEV pool gains with intervals too."""
import numpy as np, pandas as pd
from bench_decomp import get, fair, R, BAND, V, EG

c = pd.read_csv(R + "dev_cases.csv"); b = pd.read_csv(R + "b5_cases.csv")
SETS = {"b5": (b, (b.year <= 2021).to_numpy(), "b5_truth", "b5_lr4nf4k_msw3a", "b5_clim"),
        "dev": (c, c.year.isin([2022, 2023]).to_numpy(), "dev_truth", "lr4nf4k_msw3a_lqm70s50_sshigh_uv", "dev_clim")}
rows = {}
for sn, (cc, sel, ft, fm, fc) in SETS.items():
    cc = cc[sel]; mon = pd.to_datetime(cc.time_utc).dt.month.to_numpy()
    st = cc.station.to_numpy(); key = pd.factorize(pd.Series(st) + "_" + pd.Series((mon % 12) // 3).astype(str))[0]
    us = np.unique(st); ix = [np.flatnonzero(st == s) for s in us]; rng = np.random.default_rng(0)
    bt = [np.concatenate([ix[q] for q in rng.integers(0, len(us), len(us))]) for _ in range(300)]
    for v in V:
        y, xm, xc = get(ft, sel, v), get(fm, sel, v), get(fc, sel, v); m, k = np.nanmean(xm, 1), np.nanmean(xc, 1)
        q, a = m - k, y - k; ok = np.isfinite(q + a); q, a = np.where(ok, q, np.nan), np.where(ok, a, np.nan)
        nc = np.isfinite(xc).sum(1); vm, vc = np.nanvar(xm, 1) / xm.shape[1], np.nanvar(xc, 1) / np.maximum(nc, 1)   # noise of the two sample means
        for bn, j in BAND.items():   # fair slope: the clim-mean noise sits in both a and q, the member noise only in q
            o = ok[:, j]; n_, d_ = np.where(o, q[:, j] * a[:, j] - vc[:, j], 0).sum(1), np.where(o, q[:, j] ** 2 - vc[:, j] - vm[:, j], 0).sum(1)
            bs = [n_[i].sum() / d_[i].sum() for i in bt]; rows.setdefault(f"{v} {bn}", {})[f"{sn}_fair"] = f"{n_.sum() / d_.sum():.2f} [{np.percentile(bs, 2.5):.2f},{np.percentile(bs, 97.5):.2f}]"
        qs = np.empty_like(q)
        for g in np.unique(key):
            i = key == g; qs[i] = np.nanmean(q[i], 0)
        qt = q - qs
        if sn == "dev":
            yy = np.where(ok, y, np.nan); f0 = fair(xm, yy); f1 = fair(np.concatenate([xm[:, :50], xc[:, :50]], 1), yy)
        for bn, j in BAND.items():
            r = rows.setdefault(f"{v} {bn}", {})
            for nm, z in (("static", qs), ("time", qt)):
                num, den = np.nansum(z[:, j] * a[:, j], 1), np.nansum(z[:, j] ** 2, 1); bs = [num[i].sum() / den[i].sum() for i in bt]
                r[f"{sn}_{nm}"] = f"{num.sum() / den.sum():.2f} [{np.percentile(bs, 2.5):.2f},{np.percentile(bs, 97.5):.2f}]"
                r[f"{sn}_{nm}_var%"] = round(100 * den.sum() / np.nansum(a[:, j] ** 2), 1)
            if sn == "dev":
                p0, p1 = np.nanmean(f0[:, j], 1), np.nanmean(f1[:, j], 1); bs = [100 * (np.nanmean(p1[i]) / np.nanmean(p0[i]) - 1) for i in bt]
                r["pool50%"] = f"{100 * (np.nanmean(p1) / np.nanmean(p0) - 1):+.2f} [{np.percentile(bs, 2.5):+.2f},{np.percentile(bs, 97.5):+.2f}]"
pd.set_option("display.width", 280); pd.set_option("display.max_columns", 50)
print(pd.DataFrame(rows).T.to_string())
