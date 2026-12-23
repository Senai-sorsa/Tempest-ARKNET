"""Correlation of anomalies between a low band mean and a 12-18 km band mean, DEV 2022-23: members (dev from the case mean, sd-standardised) against truth (truth - case mean, same sd). Includes cross-variable pairs. Diagnostic only, no rule."""
import sys, os; sys.path[:0] = [".", "scripts/global", os.path.dirname(os.path.abspath(__file__))]
from sounding_update import *
c = pd.read_csv(B + "dev_cases.csv"); k = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()[k]; y = bench("dev_truth", k); us, g = np.unique(st, return_inverse=True); R = np.random.default_rng(0).integers(0, len(us), (1000, len(us)))
lo = [("T", "0-1"), ("T", "1-5"), ("T", "5-12"), ("u", "1-5"), ("v", "1-5"), ("v", "5-12")]; hi = [("u", "12-18"), ("v", "12-18"), ("T", "12-18")]
def cor(a, b):
    s = [np.bincount(g, q, len(us)) for q in (a * b, a * a, b * b)]; f = lambda i: s[0][i].sum(-1) / np.sqrt(s[1][i].sum(-1) * s[2][i].sum(-1))
    return f(np.arange(len(us))), np.percentile(f(R), [2.5, 97.5])
for f in ["lr4nf4k_msw3a", "lr4nf4k_msw3a_lqm70s50_sshigh_uv"]:
    x = bench(f, k); m, d = x.mean(1), x.std(1, ddof=1) + 1e-3; e = (x - m[:, None]) / d[:, None]; t = (y - m) / d; print(f)
    for a in lo:
        for b in hi:
            p, q = np.nan_to_num(np.nanmean(t[:, J[a]], 1)), np.nan_to_num(np.nanmean(t[:, J[b]], 1)); r, ci = cor(p, q)
            ea, eb = e[:, :, J[a]].mean(2), e[:, :, J[b]].mean(2); cm = (ea * eb).sum() / np.sqrt((ea ** 2).sum() * (eb ** 2).sum())
            print(f"  {a[0]}{a[1]:5s} -> {b[0]}{b[1]}  balloons {r:+.2f} [{ci[0]:+.2f},{ci[1]:+.2f}]  members {cm:+.2f}" + ("  OUTSIDE" if not ci[0] <= cm <= ci[1] else ""))
