"""REPAIR of fade.py (the one allowed): keep F1a day-to-day departures (w = 0.5), move its MEAN to the balance wind with height. Usage: fade2.py <rocket_served2.npz>
Served: w = 0.5 at all heights. Arm: served minus r(h) x station-month mean of (F1a - balance), r = 0 up to 60 km, straight line to 0.5 at 68 km and above; model-only mean, no rocket winds; r = 0.5 from 36 km shown for reading (picked from the seasonal mean errors of ALL years, so not blind; the by-height shape is not tuned).
Blind arm: w per height by least squares on 1969-78, judged on 1979-88.
RULE (before the run), fixed arm: u CRPS 60-76 km on rockets, |lat| 15-45 (poleward the top of the rocket winds is suspect), at least 3 % better, station bootstrap 95 % range below 0, >= 2/3 of stations better
in EACH of 1969-78 and 1979-88; |lat| < 15 and 45-80 reported and not worse by more than 2 %. No blind arm here. Same spread rule for all arms (rms of own errors by zone and half-year, leave-one-station-out)."""
import sys, numpy as np, warnings; warnings.simplefilter("ignore")
from scipy.special import erf
d = np.load(sys.argv[1]); H = np.arange(36, 77, 2.); y = d["Y"][:, 0].astype(float); a, f = d["u"][0].astype(float), d["u"][1].astype(float); la, mo, yr, st = d["lat"], d["month"].astype(int) + 1, d["year"], d["st"]; us, si = np.unique(st, return_inverse=True)
cr = lambda e, s: s * (e / s * erf(e / s / 2 ** .5) + 2 * np.exp(-(e / s) ** 2 / 2) / (2 * np.pi) ** .5 - np.pi ** -.5); zn = np.digitize(abs(la), [15, 45]); hf = np.isin((mo - 1 + 6 * (la < 0)) % 12, [10, 11, 0, 1, 2, 3]).astype(int); g = zn * 2 + hf; rng = np.random.default_rng(0)
def score(w):
    e = y - a - w * (f - a); s = np.full(e.shape, np.nan); q = np.where(np.isfinite(e), e ** 2, 0); n = np.isfinite(e).astype(float)
    for k in range(6):
        i = g == k; Q, N = q[i].sum(0), n[i].sum(0)
        for j in np.unique(si[i]): m = i & (si == j); s[m] = np.sqrt((Q - q[m].sum(0) + 1e-9) / np.maximum(N - n[m].sum(0), 1))
    s[s < 3] = np.nan; return cr(e, s), e
old, tr, te = yr <= 1978, yr <= 1978, yr >= 1979; half = np.full(21, .5); fx = np.interp(H, [60, 68], [.5, 0]); ok = np.isfinite(y + a + f); mid = zn == 1
def ls(i): x, t = np.where(ok, f - a, 0)[i], np.where(ok, y - a, 0)[i]; return np.clip((x * t).sum(0) / (x * x).sum(0), 0, 1)
bl = ls(tr & mid); print("km      ", H[8:].astype(int)); print("blind w ", bl[8:].round(2), "\nw 79-88 ", ls(te & mid)[8:].round(2)); c0, e0 = score(half)
def rep(nm, c, i, k):
    o = np.isfinite(c0 + c)[:, k] & i[:, None]; p, q = (np.bincount(si, np.where(o, x[:, k], 0).sum(1), len(us)) for x in (c, c0)); j = rng.integers(0, len(us), (4000, len(us))); b = 100 * (p[j].sum(1) / q[j].sum(1) - 1); n = np.bincount(si, o.sum(1), len(us)); m = n >= 100
    print(f"  {nm:34s} {100*(p.sum()/q.sum()-1):+.1f} [{np.nanpercentile(b, 2.5):+.1f}, {np.nanpercentile(b, 97.5):+.1f}] stations better {(p[m] < q[m]).sum()}/{m.sum()} n {o.sum()}")
sm = si * 12 + mo - 1; N = np.bincount(sm, minlength=len(us) * 12)[:, None]; MD = (np.stack([np.bincount(sm, (f - a)[:, k], len(us) * 12) for k in range(21)], 1) / np.maximum(N, 1))[sm]; a0, r0 = a, .5 - fx
def shifted(r):
    global a, f
    a, f = d["u"][0] - r * MD, d["u"][1] - r * MD; o = score(half); a, f = d["u"][0].astype(float), d["u"][1].astype(float); return o
for nm, w in (("mean from balance above 60", r0), ("half of that", r0 / 2), ("mean from balance everywhere", half)):
    c, e = shifted(w); print(nm)
    for zz, zl in ((1, "15-45"), (0, "<15"), (2, "45-80")):
        for yl, i in (("1969-78", tr), ("1979-88", te)): rep(f"|lat| {zl} {yl} 60-76 km", c, i & (zn == zz), H >= 60)
    for lo, hi in ((36, 50), (50, 60), (60, 68), (68, 77)): rep(f"15-45 all years {lo}-{hi} km", c, mid, (H >= lo) & (H < hi))
    for h in (0, 1): rep(f"15-45 {'winter' if h else 'summer'} 60-76 km", c, mid & (hf == h), H >= 60)
