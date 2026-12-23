"""I12 (info, 2026-12-11): heavier-tail check for the D5 ship-form mixture on HRES. Each arm's Gaussian (mu, sd) is swapped for a
variance-preserving Student-t (scale sd*sqrt((nu-2)/nu)); nu per var x height band is picked on 2021 by mean mixture log density
from NUS (inf = Gaussian); mixture weights are the 0lb weights (CRPS-fit 2021). Judged on DEV 2022. Read-only, CPU.
Rule (set before): HEAVIER TAIL HELPS if, on 2022, cov99 in [0.975, 0.995] in >= 60/64 lead x cells AND cov90 in [0.87, 0.93] in
>= 56/64 AND the mean log score is no worse than Gaussian in all 16 var x band cells; else keep Gaussian.
  python -u data/kit/info/i12_mix_t_hres.py <folder with dp10q_poolvb.py>
"""
import sys
import numpy as np
from scipy.stats import norm, t as tdist
sys.path[:0] = [".", "data/kit/info"]
import i10_mix_cov_hres as B   # reuses its arms, 2021 weights wp, year(), vb(); importing reruns I10 (prints its table)
NUS = [3, 4, 5, 6, 8, 10, 15, 30, np.inf]


def pdf_cdf(y, m, s, nu):
    if np.isinf(nu):
        zz = (y - m) / s
        return norm.pdf(zz) / s, norm.cdf(zz)
    sc = s * np.sqrt((nu - 2) / nu)
    zz = (y - m) / sc
    return tdist.pdf(zz, nu) / sc, tdist.cdf(zz, nu)


def mix(y, ar, cc, j, w, nu):
    P = F = 0
    for wi, (m, s) in zip(w, ar):
        p, f = pdf_cdf(y[j][:, cc], m[j][:, cc], s[j][:, cc], nu)
        P, F = P + wi * p, F + wi * f
    return np.log(np.maximum(P, 1e-300)), F


# self-check: variance-preserving t has unit variance and nu = inf matches the Gaussian
_x = np.random.default_rng(2).standard_t(5, 400000) * np.sqrt(3 / 5)
assert abs(_x.var() - 1) < 0.02 and np.allclose(pdf_cdf(0.3, 0, 1, np.inf)[1], norm.cdf(0.3))
r, y, ar = B.year(2021)
allj = np.ones(len(y), bool)
nu_b = {}
for v, b, cc in B.vb():
    ls = [mix(y, ar, cc, allj, B.wp[v, b], nu)[0].mean() for nu in NUS]
    nu_b[v, b] = NUS[int(np.argmax(ls))]
r, y, ar = B.year(2022)
allj = np.ones(len(y), bool)
c99 = lambda p: ((p >= 0.005) & (p <= 0.995)).mean()
c90 = lambda p: ((p >= 0.05) & (p <= 0.95)).mean()
k99 = k90 = 0
print(f"\nI12 Student-t mix on DEV 2022 (n {len(y):,}): cov99 t|gauss  cov90 t per lead x cell; nu fit 2021 by log score")
for L, (lo, hi) in B.D.LEADS.items():
    j = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
    row = []
    for v, b, cc in B.vb():
        _, Ft = mix(y, ar, cc, j, B.wp[v, b], nu_b[v, b])
        _, Fg = mix(y, ar, cc, j, B.wp[v, b], np.inf)
        a, g, n9 = c99(Ft), c99(Fg), c90(Ft)
        k99 += 0.975 <= a <= 0.995; k90 += 0.87 <= n9 <= 0.93
        row.append(f"{v}{b} {a:.3f}|{g:.3f} {n9:.3f}")
    print(f"{L:6s} " + "  ".join(row))
worse = 0
print("var x band: nu | mean log score t - gauss on 2022 (positive = t better)")
out = []
for v, b, cc in B.vb():
    lt = mix(y, ar, cc, allj, B.wp[v, b], nu_b[v, b])[0].mean()
    lg = mix(y, ar, cc, allj, B.wp[v, b], np.inf)[0].mean()
    worse += lt < lg - 1e-9
    out.append(f"{v}{b} nu {nu_b[v, b]} {lt - lg:+.4f}")
print("  ".join(out))
ok = k99 >= 60 and k90 >= 56 and worse == 0
print(f"cov99 in band {k99}/64, cov90 in band {k90}/64, log score worse in {worse}/16 -> " + ("HEAVIER TAIL HELPS" if ok else "KEEP GAUSSIAN"))
