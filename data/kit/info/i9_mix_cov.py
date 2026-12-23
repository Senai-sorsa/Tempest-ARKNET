"""I9 (info, 2026-12-11): calibration of the D5 ship-form mixture (pooled P/S/Q simplex per var x height band, fit 2018) on
GEFS 2019: central-90 % coverage (PIT in [0.05, 0.95]) per lead x var x band, vs P alone and Q alone. fc = GEFS. Read-only.
Rule (set before): MIX CALIBRATED if cov90 in [0.87, 0.93] in >= 56/64 lead x cells; else list the cells outside (a sd
widening or the D3 recal stays needed on the mix).
"""
import sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global", sys.argv[1]]   # argv[1] = folder holding dp10q_poolvb.py
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
from tempest.geo import clim_global as cg
from dp10q_poolvb import terms, crps_w, bands, H, SIMPLEX
CLIM = cg.load("results/MF_global/clim_1deg_le2015.npz")
z = np.load("data/train/dp6_gefs_rows.npz"); yr = z["year"]
assert yr.max() <= 2019
ck = {n: torch.load(f"results/MF_global/{f}.pt", weights_only=False) for n, f in (("P", "dp6_G"), ("S", "dp6_G_s1"), ("Q", "dp6_G_clim"))}
LAT = [(0, 30), (30, 60), (60, 91)]


def year(yv):
    k = yr == yv
    r = {n: z[n][k] for n in ("fc", "fc_lag", "obs", "lead_h", "valid", "lat", "lon", "oro", "has_lag")}
    r["fc"] = r["fc_lag"]
    y = r["obs"].astype(np.float64) - r["fc"]
    ar = []
    for nm in "PSQ":
        mu, sd = mg.predict(ck[nm], mg.lag_inputs(r, False, CLIM if ck[nm].get("clim") else None))
        ar.append((mu.astype(np.float64), sd.astype(np.float64)))
    return r, y, ar


def vb():
    for vi, v in enumerate(D.PROFILE):
        for b, (zl, zh) in bands.items():
            yield v, b, vi * D.NH + np.where((H >= zl) & (H < zh))[0]


def score(r, y, ar, j, cc):
    a, bb = terms([(m[j][:, cc], s[j][:, cc]) for m, s in ar], y[j][:, cc])
    return a, bb


r, y, ar = year(2018)
wp, wl = {}, {}
for v, b, cc in vb():
    tot = 0
    for g, (lo, hi) in enumerate(D.LEADS.values()):
        j = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
        a, bb = score(r, y, ar, j, cc)
        sc = np.array([crps_w(a, bb, w).mean() for w in SIMPLEX])
        wl[v, b, g] = SIMPLEX[int(np.argmin(sc))]
        tot = tot + sc / sc[np.flatnonzero(SIMPLEX[:, 0] == 1)[0]]   # D5 pooling: per-lead scores relative to P alone
    wp[v, b] = SIMPLEX[int(np.argmin(tot))]
from scipy.stats import norm
r, y, ar = year(2019)
ok = 0
print(f"I9 cov90 on 2019 (n {len(y):,}): mix | P | Q per lead x cell")
for L, (lo, hi) in D.LEADS.items():
    row = []
    j = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
    for v, b, cc in vb():
        yy = y[j][:, cc]
        F = [norm.cdf((yy - m[j][:, cc]) / s_[j][:, cc]) for m, s_ in ar]
        w = wp[v, b]
        pm = sum(wi * f for wi, f in zip(w, F))
        cov = lambda p: ((p >= 0.05) & (p <= 0.95)).mean()
        c = cov(pm); ok += 0.87 <= c <= 0.93
        row.append(f"{v}{b} {c:.3f}|{cov(F[0]):.3f}|{cov(F[2]):.3f}")
    print(f"{L:6s} " + "  ".join(row))
assert abs(((norm.cdf(np.random.default_rng(1).normal(size=200000)) >= .05) & (norm.cdf(np.random.default_rng(1).normal(size=200000)) <= .95)).mean() - .9) < .005
print(f"cells with mix cov90 in [0.87, 0.93]: {ok}/64 -> " + ("MIX CALIBRATED" if ok >= 56 else "MIX NEEDS WIDENING / RECAL IN SOME CELLS"))
