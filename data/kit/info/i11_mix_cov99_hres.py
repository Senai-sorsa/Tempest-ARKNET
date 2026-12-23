"""I11 (info, 2026-12-11; copy of I10 for the tails): central-99 % calibration of the D5 ship-form mixture on HRES (DP10q form: one P/S/Q simplex per var x height
band, pooled over leads, fit 2021) judged on DEV 2022: central-99 % coverage per lead x var x band vs P and Q alone.
P = ref_p100, S = ref_s1_p100, Q = t49_clim_p100 (clim <= 2020). Rows data/train/mfg_rows_p100.npz. Read-only, CPU.
Rule (set before): MIX TAILS OK if cov99 in [0.975, 0.995] in >= 56/64 lead x cells; else the mix keeps a widening / D3 recal.
  python -u data/kit/info/i11_mix_cov99_hres.py <folder with dp10q_poolvb.py>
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
cov = lambda p: ((p >= 0.005) & (p <= 0.995)).mean()
assert abs(cov(norm.cdf(np.random.default_rng(1).normal(size=200000))) - 0.99) < 0.002
ok = 0
print(f"I11 HRES cov99 on DEV 2022 (n {len(y):,}): mix | P | Q per lead x cell; weights fit 2021")
for L, (lo, hi) in D.LEADS.items():
    row = []
    j = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
    for v, b, cc in vb():
        F = [norm.cdf((y[j][:, cc] - m[j][:, cc]) / s_[j][:, cc]) for m, s_ in ar]
        c = cov(sum(wi * f for wi, f in zip(wp[v, b], F))); ok += 0.975 <= c <= 0.995
        row.append(f"{v}{b} {c:.3f}|{cov(F[0]):.3f}|{cov(F[2]):.3f}")
    print(f"{L:6s} " + "  ".join(row))
print("weights P/S/Q: " + "  ".join(f"{v}{b} {w[0]:.1f}/{w[1]:.1f}/{w[2]:.1f}" for (v, b), w in wp.items()))
print(f"cells with mix cov99 in [0.975, 0.995]: {ok}/64 -> " + ("MIX TAILS OK" if ok >= 56 else "MIX TAILS OFF IN SOME CELLS"))
