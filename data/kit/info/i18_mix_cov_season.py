"""I18 (info, 2026-12-11): seasonal calibration of the D5 ship-form HRES mix (one P/S/Q simplex per var x height band, pooled over
leads, fit 2021 = I10's weights) on DEV 2022: central-90 % coverage per season x var x band, pooled over leads and zones. I10 pooled the whole year.
Seasons by valid month: DJF, MAM, JJA, SON (calendar, both hemispheres together). Read-only, CPU.
Rule (set before): SEASONALLY CALIBRATED if cov90 in [0.86, 0.94] in >= 58/64 season x cells and none outside [0.82, 0.97];
else note the seasons that need a seasonal widening.
  python -u data/kit/info/i18_mix_cov_season.py <folder with dp10q_poolvb.py>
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
mo = r["valid"].astype("datetime64[M]").astype(int) % 12 + 1
ZONES = {"DJF": np.isin(mo, (12, 1, 2)), "MAM": np.isin(mo, (3, 4, 5)), "JJA": np.isin(mo, (6, 7, 8)), "SON": np.isin(mo, (9, 10, 11))}
assert sum(m.sum() for m in ZONES.values()) == len(y) and all(m.any() for m in ZONES.values())
ok = bad = 0
print(f"I18 HRES mix cov90 by season on DEV 2022 (n {len(y):,}), leads pooled: mix | P | Q; weights fit 2021")
for zn, j in ZONES.items():
    row = []
    for v, b, cc in vb():
        F = [norm.cdf((y[j][:, cc] - m[j][:, cc]) / s_[j][:, cc]) for m, s_ in ar]
        c = cov(sum(wi * f for wi, f in zip(wp[v, b], F)))
        ok += 0.86 <= c <= 0.94; bad += not (0.82 <= c <= 0.97)
        row.append(f"{v}{b} {c:.3f}|{cov(F[0]):.3f}|{cov(F[2]):.3f}")
    print(f"{zn:5s} (n {j.sum():,}) " + "  ".join(row))
print(f"season x cells in [0.86, 0.94]: {ok}/64, outside [0.82, 0.97]: {bad} -> " + ("SEASONALLY CALIBRATED" if ok >= 58 and bad == 0 else "SEASONAL MISCALIBRATION: see seasons"))
