"""Can a year trend (T) or QBO phase (u) correct strat_ext above 18 km? CPU, about a minute, no training of the net, no gate.
Ridge on the residual (obs - extension mean, balloon's own top) at TRAINING stations, per height and latitude band.
Select: fit 1996-2018, judge 2019-21 at the comparison stations. Look: fit 1996-2021, DEV 2022-23 at the comparison stations.
Score: Gaussian CRPS with the extension's own sd, % change vs no correction, station bootstrap; and the bias.
    PYTHONPATH=. python -W ignore <this file>   (from the repo root)"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = os.getcwd()
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import strat_ext as SE  # noqa: E402
from earthgram_global import boot  # noqa: E402
from tempest.output.strat_ext import EXT_M, VARS, StratExt, features  # noqa: E402

PER_YEAR = 3000
LAM = 30.0
d = SE.load_rows()
tab = SE.qbo_table()
ext = StratExt(os.path.join(ROOT, "models/global/strat_v2_fit2021"))
yr = d["time"].astype("datetime64[Y]").astype(int) + 1970
fin = np.all([np.isfinite(d[v + "_c"]).all(1) for v in VARS], 0)
tst = SE.test_station_mask(d)[d["st"]]
rng = np.random.default_rng(0)
pick = []
for y in range(1996, 2024):
    for m in ((~tst,) if y < 2019 else (~tst, tst) if y < 2022 else (tst,)):
        i = np.flatnonzero(fin & m & (yr == y))
        pick.append(rng.choice(i, min(PER_YEAR, len(i)), replace=False))
idx = np.sort(np.concatenate(pick))
q = SE.qbo_at(tab, d["time"][idx])
X = features(d["lat"][idx], d["lon"][idx], d["time"][idx], d["elev"][idx], {v: d[v + "_c"][idx] for v in VARS}, q)
mu, sd = (np.asarray(a).reshape(len(idx), 3, -1) for a in ext.predict(X))
res = {v: d[v + "_e"][idx] - d[v + "_c"][idx][:, -1:] - mu[:, i] for i, v in enumerate(VARS)}
sd = {v: sd[:, i] for i, v in enumerate(VARS)}
t, y_, st, la, te = pd.DatetimeIndex(d["time"][idx]), yr[idx], d["st"][idx], np.abs(d["lat"][idx]), tst[idx]


def lag(m):
    """QBO 30 / 50 hPa m months BEFORE launch (past values only)."""
    return SE.qbo_at(tab, (t - pd.DateOffset(months=m)).to_numpy())


year = ((y_ + (t.dayofyear.to_numpy() - 1) / 365.25 - 2008) / 10)[:, None]
one = np.ones((len(idx), 1))
qq = np.concatenate([q, lag(3), lag(6), lag(9)], 1) / 15
sets = {"offset": one, "trend": np.concatenate([one, year], 1), "qbo phase": np.concatenate([one, qq], 1),
        "trend+qbo": np.concatenate([one, year, qq], 1)}
bands = [(0, 20), (20, 50), (50, 91)]


def gcrps(r, s):
    z = r / s
    return s * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))


print(f"rows {len(idx)}")
for title, fit_end, judge in (("SELECT fit <= 2018, judge 2019-21", 2018, (2019, 2021)), ("LOOK fit <= 2021, DEV 2022-23", 2021, (2022, 2023))):
    tr, ev = ~te & (y_ <= fit_end), te & (y_ >= judge[0]) & (y_ <= judge[1])
    print(f"\n{title}: train rows {tr.sum()}, judge rows {ev.sum()}, stations {len(np.unique(st[ev]))}")
    for nm, F in sets.items():
        for v in ("u", "T"):
            cor = np.zeros_like(res[v])
            slope = []
            for a, z in bands:
                w = (la >= a) & (la < z)
                for h in range(len(EXT_M)):
                    k = tr & w & np.isfinite(res[v][:, h])
                    R = LAM * np.eye(F.shape[1])
                    R[0, 0] = 0
                    beta = np.linalg.solve(F[k].T @ F[k] + R, F[k].T @ res[v][k, h])
                    cor[w, h] = F[w] @ beta
                    slope.append(beta[1] if F.shape[1] > 1 else np.nan)
            out = f"{nm:10s} {v} "
            for bd, (z0, z1) in SE.BANDS.items():
                kk = (EXT_M >= z0) & (EXT_M <= z1)
                r0, s0, c0 = res[v][ev][:, kk], sd[v][ev][:, kk], cor[ev][:, kk]
                ok = np.isfinite(r0).any(1)
                base = np.nanmean(gcrps(r0, s0)[ok], 1)
                new = np.nanmean(gcrps(r0 - c0, s0)[ok], 1)
                m, lo, hi = (100 * x / base.mean() for x in boot(new - base, st[ev][ok], np.random.default_rng(2), 500))
                out += f"| {bd} {m:+.1f}% [{lo:+.1f},{hi:+.1f}] bias {-np.nanmean(r0):+.2f}>{-np.nanmean(r0 - c0):+.2f} "
            print(out, flush=True)
            if nm == "trend" and v == "T":
                s = np.array(slope).reshape(3, -1)
                print("   T residual trend K/decade at 20, 25, 30, 34 km by |lat| band:",
                      [[round(float(s[b, int(np.flatnonzero(EXT_M == h)[0])]), 2) for h in (20000, 25000, 30000, 34000)] for b in range(3)])
