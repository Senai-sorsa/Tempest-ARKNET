"""I19 (info, 2026-12-11): conditional (spread-dependent) calibration of the D5 ship-form HRES mix (one P/S/Q simplex per var x height band, pooled over
leads, fit 2021 = I10's weights) on DEV 2022: central-90 % coverage per tercile of the mix's own predicted sd (terciles per height column, all leads pooled)
x var x band. A mix calibrated overall can still be too narrow when it is confident and too wide when it is not. Read-only, CPU.
Rule (set before): SPREAD-CALIBRATED if cov90 in [0.86, 0.94] in >= 43/48 tercile x cells and none outside [0.82, 0.97];
else the spread needs a sd-dependent recal (note which tercile).
  python -u data/kit/info/i19_mix_cov_spread.py <folder with dp10q_poolvb.py>
"""
import sys
import numpy as np
import torch
from scipy.stats import norm
sys.path[:0] = [".", "scripts/global", sys.argv[1]]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
from tempest.geo import clim_global as cg
from dp10q_poolvb import terms, crps_w, bands, H, SIMPLEX
CLIM = cg.load("models/global/clim_1deg_le2020.npz"); mg._clim_years_ok(CLIM)
z = np.load("data/train/mfg_rows_p100.npz"); yr = z["year"]
ck = {n: torch.load(f"results/MF_global/{f}.pt", weights_only=False) for n, f in (("P", "ref_p100"), ("S", "ref_s1_p100"), ("Q", "t49_clim_p100"))}
assert not ck["P"].get("clim") and not ck["S"].get("clim") and ck["Q"].get("clim")


def year(yv):
    assert yv in (2021, 2022)   # fit year and DEV year only
    k = yr == yv
    r = {n: z[n][k] for n in ("fc", "obs", "lead_h", "valid", "lat", "lon", "oro")}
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


r, y, ar = year(2021)
wp = {}
for v, b, cc in vb():
    tot = 0
    for lo, hi in D.LEADS.values():
        j = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
        a, bb = terms([(m[j][:, cc], s[j][:, cc]) for m, s in ar], y[j][:, cc])
        sc = np.array([crps_w(a, bb, w).mean() for w in SIMPLEX])
        tot = tot + sc / sc[np.flatnonzero(SIMPLEX[:, 0] == 1)[0]]
    wp[v, b] = SIMPLEX[int(np.argmin(tot))]
r, y, ar = year(2022)
cov = lambda p: ((p >= 0.05) & (p <= 0.95)).mean()
assert abs(cov(norm.cdf(np.random.default_rng(1).normal(size=200000))) - 0.9) < 0.005
ok = bad = 0
lines = {t: [] for t in ("low", "mid", "high")}
for v, b, cc in vb():
    w = wp[v, b]
    m_ = [m[:, cc] for m, _ in ar]; s2 = [s_[:, cc] ** 2 for _, s_ in ar]
    mu = sum(wi * mi for wi, mi in zip(w, m_))
    sd = np.sqrt(sum(wi * (si + mi ** 2) for wi, si, mi in zip(w, s2, m_)) - mu ** 2)
    F = sum(wi * norm.cdf((y[:, cc] - mi) / np.sqrt(si)) for wi, mi, si in zip(w, m_, s2))
    q1, q2 = np.quantile(sd, [1 / 3, 2 / 3], axis=0)   # per height column
    for t, k in (("low", sd < q1), ("mid", (sd >= q1) & (sd < q2)), ("high", sd >= q2)):
        c = ((F >= 0.05) & (F <= 0.95))[k].mean()
        ok += 0.86 <= c <= 0.94; bad += not (0.82 <= c <= 0.97)
        lines[t].append(f"{v}{b} {c:.3f}")
print(f"I19 HRES mix cov90 by predicted-sd tercile on DEV 2022 (n {len(y):,}), leads pooled; weights fit 2021")
for t, l in lines.items():
    print(f"{t:5s} " + "  ".join(l))
print(f"tercile x cells in [0.86, 0.94]: {ok}/48, outside [0.82, 0.97]: {bad} -> " + ("SPREAD-CALIBRATED" if ok >= 43 and bad == 0 else "SPREAD-DEPENDENT MISCALIBRATION: see terciles"))
