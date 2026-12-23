"""I8 (info, 2026-12-11): are the D5 ship-form mix weights (one P/S/Q simplex per var x height band, pooled over leads) enough,
or do lead-aware weights (one simplex per var x band x lead band 0-2, 2-5, 5-8, 8-10 d) pay? GEFS arms
P = dp6_G, S = dp6_G_s1, Q = dp6_G_clim, fc = GEFS. Fit 2018, judged 2019 (rows are 2016-19 only). Read-only.
Rule (set before): LEAD-AWARE PAYS if it beats pooled by > 0.3 % with day-block CI < 0 in >= 4/16 var x band cells at 8-10 d
and no lead x cell is > 0.3 % worse with CI > 0; else pooled weights are enough.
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
r, y, ar = year(2019)
day = r["valid"].astype("datetime64[D]").astype(np.int64); ud, inv = np.unique(day, return_inverse=True)
B = np.random.default_rng(0).integers(0, len(ud), (1000, len(ud)))
win = bad = 0
print(f"I8 lead-aware vs pooled M3 weights, GEFS, fit 2018, judged 2019, n {len(y):,}; % [95 % CI]; weights P/S/Q pooled | 0-2 | 2-5 | 5-8 | 8-10 d")
for L, (lo, hi) in D.LEADS.items():
    row = []
    for v, b, cc in vb():
        j = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
        a, bb = score(r, y, ar, j, cc)
        cp = crps_w(a, bb, wp[v, b]).mean(1)
        cl = crps_w(a, bb, wl[v, b, list(D.LEADS).index(L)]).mean(1)
        sa, sb = np.bincount(inv[j], cl, len(ud)), np.bincount(inv[j], cp, len(ud))
        bs = 100 * (sa[B].sum(1) / sb[B].sum(1) - 1); l_, h_ = np.percentile(bs, [2.5, 97.5])
        e = 100 * (cl.sum() / cp.sum() - 1)
        win += L == "8-10 d" and e < -0.3 and h_ < 0
        bad += e > 0.3 and l_ > 0
        row.append(f"{v}{b} {e:+.2f}[{l_:+.2f},{h_:+.2f}]")
    print(f"{L:6s} " + "  ".join(row))
for v, b, _ in vb():
    f = lambda w: "/".join(f"{x:.1f}" for x in w)
    print(f"  w {v}{b}: {f(wp[v, b])} | " + " | ".join(f(wl[v, b, k]) for k in range(4)))
print(f"8-10 d cells better > 0.3 % with CI < 0: {win}/16; lead x cells > 0.3 % worse CI > 0: {bad} -> " + ("LEAD-AWARE PAYS" if win >= 4 and bad == 0 else "POOLED ENOUGH"))
