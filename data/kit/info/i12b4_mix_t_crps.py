"""I12b4 = I12b with a 4x finer CRPS grid (k 3201); rule and self-check unchanged. I12b (info, 2026-12-11): CRPS of the Student-t D5 mixture (0lg, nu per var x band from the I12 log, fit 2021) vs the Gaussian
mixture, HRES arms and 0lb weights, on a fixed 10,000-row sample of DEV 2022. CRPS = integral (F(x) - 1{x >= y})^2 dx on a grid.
Self-check: the numeric Gaussian-mix CRPS matches dp10q's closed form within 0.2 %. Read-only, CPU.
Rule (set before): T-MIX OK if its CRPS is not worse than the Gaussian mix by > 0.1 % in any of 16 var x band cells (pooled over
leads); else Student-t only for the 99 % envelope (sampling), not for the scored mean / spread.
  python -u data/kit/info/i12b_mix_t_crps.py <folder with dp10q_poolvb.py>
"""
import re, sys
import numpy as np
from scipy.stats import norm, t as tdist
sys.path[:0] = [".", "data/kit/info"]
import i10_mix_cov_hres as B   # arms, 2021 weights wp, year(), vb(); importing reruns I10 (prints its table)

line = [l for l in open("data/kit/info/i12_mix_t_hres.log", encoding="utf-8") if l.startswith("u0-1 nu ")][0]
NU = {k: float(n) for k, n in re.findall(r"(\w+-\d+) nu (\S+)", line)}
assert len(NU) == 16


def cdf(x, m, s, nu):
    if np.isinf(nu):
        return norm.cdf((x - m) / s)
    sc = s * np.sqrt((nu - 2) / nu)
    return tdist.cdf((x - m) / sc, nu)


def crps_num(y, ms, ss, w, nu, k=3201):  # i12b4: 801 failed the 0.2 % self-check (T5-12 0.24 %, i12b3 log)
    """y (n,), ms/ss lists of (n,), numeric CRPS (n,) on a per-row grid of +-14 max sd around y."""
    h = 14 * np.max(ss, 0)
    g = np.linspace(-1, 1, k)[None, :] * h[:, None] + y[:, None]
    F = sum(wi * cdf(g, m[:, None], s[:, None], nu) for wi, m, s in zip(w, ms, ss))
    ind = (g >= y[:, None]).astype(float)
    return np.trapezoid((F - ind) ** 2, g, axis=1)


r, y, ar = B.year(2022)
rows = np.sort(np.random.default_rng(0).choice(len(y), 10000, replace=False))
y = y[rows]; ar = [(m[rows], s[rows]) for m, s in ar]
worst, out = -9.0, []
for v, b, cc in B.vb():
    tg = tt = ref = 0.0
    for c in cc:
        ms, ss = [m[:, c] for m, _ in ar], [s[:, c] for _, s in ar]
        tg += crps_num(y[:, c], ms, ss, B.wp[v, b], np.inf).mean()
        tt += crps_num(y[:, c], ms, ss, B.wp[v, b], NU[f"{v}{b}"]).mean()
        a, bb = B.terms([(m[:, [c]], s[:, [c]]) for m, s in ar], y[:, [c]])
        ref += B.crps_w(a, bb, B.wp[v, b]).mean()
    assert abs(tg / ref - 1) < 0.002, f"{v}{b}: numeric {tg} vs closed form {ref}"
    d = 100 * (tt / tg - 1); worst = max(worst, d)
    out.append(f"{v}{b} nu {NU[f'{v}{b}']:g} {d:+.3f} %")
print("\nI12b CRPS t-mix vs gauss-mix, DEV 2022 sample 10k rows (negative = t better):")
print("  ".join(out))
print(f"worst cell {worst:+.3f} % -> " + ("T-MIX OK" if worst <= 0.1 else "T ONLY FOR THE 99 % ENVELOPE"))
