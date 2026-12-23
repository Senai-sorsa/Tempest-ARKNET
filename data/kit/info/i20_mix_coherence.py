"""I20 (info, 2026-12-11): vertical coherence of the D5 mix sampler. modeF_global.mix_draw picks the arm and draws the Gaussian
independently per height column, so its profiles carry no vertical correlation; the shipped single-arm path draws with a Gaussian
copula (residual correlation C per lead bin, train years). Here, on 10k DEV 2022 rows (HRES, I10 arms and 2021 weights), m = 50:
  A  mix_draw as shipped (independent per column)
  B  coupled mix: one uniform per member picks the arm in every column (comonotone, same per-column marginals) + copula normals
  P  P alone with the copula (the shipped single-arm form), for reference
Copula C = results/MF_global/eval_ref_p100_2021/copula.npz (fit on ref_p100's train years 2016-20). Read-only, CPU.
Scores: CRPS of layer differences (0-1 km: 1000 m - 10 m, 1-5 km: 5000 m - 1000 m) for u, v, T, and the marginal CRPS (all columns).
Rule (set before): COUPLING NEEDED if B's shear CRPS beats A's by > 1 % in >= 4/6 var x layer cells and B's marginal CRPS is within
+-0.3 % of A's; then an opt-in coupled draw for mix_draw is worth adding. Else the independent draw is fine.
  python -u data/kit/info/i20_mix_coherence.py <folder with dp10q_poolvb.py>
"""
import sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global", sys.argv[1]]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
from tempest.forecast import modeF_global_eval as E
from tempest.geo import clim_global as cg
from dp10q_poolvb import bands, H, SIMPLEX, terms, crps_w
CLIM = cg.load("models/global/clim_1deg_le2020.npz"); mg._clim_years_ok(CLIM)
z = np.load("data/train/mfg_rows_p100.npz"); yr = z["year"]
ck = {n: torch.load(f"results/MF_global/{f}.pt", weights_only=False) for n, f in (("P", "ref_p100"), ("S", "ref_s1_p100"), ("Q", "t49_clim_p100"))}
C = np.load("results/MF_global/eval_ref_p100_2021/copula.npz")["C"]
NH, DD = D.NH, len(D.PROFILE) * D.NH


def arms(yv, rows=None):
    assert yv in (2021, 2022)   # fit year and DEV year only
    k = np.flatnonzero(yr == yv)
    if rows is not None:
        k = k[rows]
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
            yield v, b, vi * NH + np.where((H >= zl) & (H < zh))[0]


# the 2021 weights, as I10 (per var x band, pooled over leads)
r, y, ar = arms(2021)
W = np.zeros((3, DD))
for v, b, cc in vb():
    tot = 0
    for lo, hi in D.LEADS.values():
        j = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
        a, bb = terms([(m[j][:, cc], s[j][:, cc]) for m, s in ar], y[j][:, cc])
        sc = np.array([crps_w(a, bb, w).mean() for w in SIMPLEX])
        tot = tot + sc / sc[np.flatnonzero(SIMPLEX[:, 0] == 1)[0]]
    W[:, cc] = SIMPLEX[int(np.argmin(tot))][:, None]
n22 = int((yr == 2022).sum())
rows = np.sort(np.random.default_rng(0).choice(n22, 10000, replace=False))
r, y, ar = arms(2022, rows)
M = 50
rng = np.random.default_rng(5)
lb = E.lead_bin_index(np.round(r["lead_h"] / 24.0).astype(int))
mu = np.stack([a[0] for a in ar]); sd = np.stack([a[1] for a in ar])   # (3, n, D)
xA = mg.mix_draw(ar, W, M, seed=1).astype(np.float64)
u = rng.random((len(y), M, 1))
k = (u[None] > np.cumsum(W, 0)[:, None, None, :]).sum(0).clip(0, 2)   # same uniform in every column
zc = E.correlated_normals(C, lb, M, rng).astype(np.float64)
i, j = np.arange(len(y))[:, None, None], np.arange(DD)
xB = mu.transpose(1, 0, 2)[i, k, j] + sd.transpose(1, 0, 2)[i, k, j] * zc
xP = ar[0][0][:, None] + ar[0][1][:, None] * E.correlated_normals(C, lb, M, rng)
# self-check: B keeps each column's arm frequencies = the weights (marginals unchanged)
f0 = (k == 0).mean((0, 1))
assert np.abs(f0 - W[0]).max() < 0.02, "coupled arm choice changed the marginal weights"
h = list(np.asarray(D.HEIGHTS, float))
pairs = {"0-1km": (h.index(10.0), h.index(1000.0)), "1-5km": (h.index(1000.0), h.index(5000.0))}
S = {"A": xA, "B": xB, "P": xP}
print(f"I20 D5 HRES mix coherence on DEV 2022 sample (n {len(y):,}, m {M}): CRPS, gap % = B / A - 1")
hits = 0
for L, (a_, b_) in pairs.items():
    for v in ("u", "v", "T"):
        ia, ib = D.PROFILE.index(v) * NH + a_, D.PROFILE.index(v) * NH + b_
        tr = (y[:, ib] - y[:, ia])[:, None]
        c = {n: E.crps_ens(x[:, :, ib:ib + 1] - x[:, :, ia:ia + 1], tr, fair=True).mean() for n, x in S.items()}
        g = 100 * (c["B"] / c["A"] - 1); hits += g < -1
        print(f"  shear {L} {v}: A {c['A']:.4f}  B {c['B']:.4f}  P {c['P']:.4f}  B vs A {g:+.2f} %")
cm = {n: E.crps_ens(x, y, fair=True).mean() for n, x in S.items()}
gm = 100 * (cm["B"] / cm["A"] - 1)
print(f"  marginal (all columns): A {cm['A']:.4f}  B {cm['B']:.4f}  P {cm['P']:.4f}  B vs A {gm:+.3f} %")
print(f"shear cells with B better by > 1 %: {hits}/6, marginal gap {gm:+.3f} % -> "
      + ("COUPLING NEEDED: add an opt-in coupled mix draw" if hits >= 4 and abs(gm) <= 0.3 else "INDEPENDENT DRAW FINE" if hits < 4 else "MIXED: marginal moved"))
