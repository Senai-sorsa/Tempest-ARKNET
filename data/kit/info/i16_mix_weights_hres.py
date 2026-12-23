"""I16 (info, 2026-12-11): do the D5 HRES mix weights need fitting? On DEV 2022, compare the CRPS of the ship-form mix (one P/S/Q simplex
per var x height band, pooled over leads, fit 2021 = I10's weights) with simpler weights: equal 1/3 each, and one simplex pooled over
every cell (fit 2021). An oracle fit on 2022 itself shows the most a better fit could give (not a candidate: it sees the DEV year).
P = ref_p100, S = ref_s1_p100, Q = t49_clim_p100 (clim <= 2020). Rows data/train/mfg_rows_p100.npz (2021 and 2022 only). Read-only, CPU.
Rule (set before), per lead x var x band (64 cells), gap = CRPS(simpler) / CRPS(fitted) - 1:
  S1 SIMPLER OK: equal weights within +0.3 % in >= 60/64 cells and no cell > +1 % -> per-cell weights are not needed.
  S2 FIT NEEDED: equal weights > +0.3 % in >= 8/64 cells.  else marginal.  (The pooled-simplex row is reported, not judged.)
  python -u data/kit/info/i16_mix_weights_hres.py <folder with dp10q_poolvb.py>
"""
import sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global", sys.argv[1]]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
from tempest.geo import clim_global as cg
from dp10q_poolvb import terms, crps_w, bands, H, SIMPLEX
CLIM = cg.load("models/global/clim_1deg_le2020.npz"); mg._clim_years_ok(CLIM)
z = np.load("data/train/mfg_rows_p100.npz"); yr = z["year"]
ck = {n: torch.load(f"results/MF_global/{f}.pt", weights_only=False) for n, f in (("P", "ref_p100"), ("S", "ref_s1_p100"), ("Q", "t49_clim_p100"))}
assert not ck["P"].get("clim") and not ck["S"].get("clim") and ck["Q"].get("clim")
EQ = np.flatnonzero(np.all(np.abs(SIMPLEX - np.array([0.3, 0.3, 0.4])) < 1e-9, axis=1))[0]   # the grid's nearest to 1/3 each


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


def grid(r, y, ar):
    """CRPS of every simplex weight, per (lead, var, band): {(L, v, b): array over SIMPLEX}."""
    out = {}
    for L, (lo, hi) in D.LEADS.items():
        j = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
        for v, b, cc in vb():
            a, bb = terms([(m[j][:, cc], s[j][:, cc]) for m, s in ar], y[j][:, cc])
            out[L, v, b] = np.array([crps_w(a, bb, w).mean() for w in SIMPLEX])
    return out


g21 = grid(*year(2021))
g22 = grid(*year(2022))
assert len(g22) == 64
norm_ = lambda g, k: g[k] / g[k][np.flatnonzero(SIMPLEX[:, 0] == 1)[0]]
fit = {(v, b): int(np.argmin(sum(norm_(g21, k) for k in g21 if k[1:] == (v, b)))) for v, b, _ in vb()}   # I10's per var x band fit
pool = int(np.argmin(sum(norm_(g21, k) for k in g21)))
print(f"I16 HRES mix weights on DEV 2022: gap % vs the fitted per var x band weights; equal = {SIMPLEX[EQ]}, pooled fit 2021 = {SIMPLEX[pool]}")
n_eq = n_big = n_bad = 0
gaps = {"equal": [], "pooled": [], "oracle": []}
for L in D.LEADS:
    row = []
    for v, b, _ in vb():
        c = g22[L, v, b]; f = c[fit[v, b]]
        ge, gp, go = (100 * (c[i] / f - 1) for i in (EQ, pool, int(np.argmin(c))))
        gaps["equal"].append(ge); gaps["pooled"].append(gp); gaps["oracle"].append(go)
        n_eq += ge <= 0.3; n_bad += ge > 0.3; n_big += ge > 1.0
        row.append(f"{v}{b} {ge:+.2f}|{gp:+.2f}|{go:+.2f}")
    print(f"{L:6s} " + "  ".join(row))
for k, a in gaps.items():
    print(f"  {k:7s} gap %: mean {np.mean(a):+.3f}  min {np.min(a):+.3f}  max {np.max(a):+.3f}")
print(f"equal within +0.3 %: {n_eq}/64, > +0.3 %: {n_bad}, > +1 %: {n_big} -> "
      + ("S1 SIMPLER OK" if n_eq >= 60 and n_big == 0 else "S2 FIT NEEDED" if n_bad >= 8 else "MARGINAL"))
