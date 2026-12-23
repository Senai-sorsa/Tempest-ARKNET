"""T4. Few members, better placed. No weather data needed: the served Gaussian (typical sd per height, served copula C) is the truth to integrate.
Object: users fly 10-50 simulated ascents through the members. How far is an n-member answer from the endless-member answer?
KILL RULE (before the run): a scheme passes if at n = 10 its RMS error of mean, sd and 90 % quantile of the outcomes is <= the plain
draw at n = 40 (work / 4) for at least 3 of 4 outcomes, and the per-height CRPS surplus at n = 10 is <= 1/3 of the plain one (which is 1/n).
Schemes: iid; anti (z, -z); lhs = plain draw with each column replaced by evenly spaced normal quantiles in the same rank order
(Latin hypercube with dependence); lat = shifted rank-1 lattice (Korobov) on the 6 leading eigenvectors, plain draw on the rest;
latlhs = lat, then the rank step. Outcomes: drift distance of an ascent 0-12 km (nonlinear), max wind speed, max 1-km shear, mean T 0-5 km."""
from common import *
from scipy.stats import norm
rng = np.random.default_rng(0); b = 2
C = CS[b]; ev, V = np.linalg.eigh(C); ev, V = ev[::-1], V[:, ::-1]; A = V * np.sqrt(np.clip(ev, 0, None))
print("variance share of the leading 6 / 10 / 20 patterns", (np.cumsum(ev) / ev.sum())[[5, 9, 19]].round(3))
mean = np.zeros(D); mean[VAR["u"]] = 5 + 20 * np.exp(-((H - 11000) / 5000) ** 2); sd = T["ys"].astype(float) * .8
g = np.gradient(H); lo = H <= 12000; KK = [np.argmin(abs(H - h)) for h in range(1000, 18001, 1000)]


def out(x):
    u, v, t = x[..., VAR["u"]], x[..., VAR["v"]], x[..., VAR["T"]]
    w = g * lo / 5000.                                        # 5 m/s ascent -> km of drift
    dr = np.hypot((u * w).sum(-1), (v * w).sum(-1)); mx = np.hypot(u, v).max(-1)
    sh = np.hypot(np.diff(u[..., KK], axis=-1), np.diff(v[..., KK], axis=-1)).max(-1)
    return np.stack([dr, mx, sh, (t * (H <= 5000) * g).sum(-1) / g[H <= 5000].sum()], -1)


def rankstep(z):
    n = z.shape[-2]; return norm.ppf((z.argsort(-2).argsort(-2) + .5) / n)


def korobov(n, d, reps):
    best = None
    for a in range(1, n):
        if np.gcd(a, n) > 1: continue
        x = (np.outer(np.arange(n), [pow(a, j, n) for j in range(d)]) % n) / n
        p2 = np.prod(1 + 2 * np.pi ** 2 * (x * x - x + 1 / 6) * np.array([.9, .6, .4, .3, .2, .2])[:d], 1).mean()
        if best is None or p2 < best[0]: best = p2, x
    return (best[1][None] + rng.random((reps, 1, d))) % 1


def draw(k, n, reps):
    e = rng.standard_normal((reps, n, D))
    if k == "anti": e[:, n // 2:] = -e[:, :n - n // 2]
    if k.startswith("lat"): e[:, :, :6] = norm.ppf(np.clip(korobov(n, 6, reps), 1e-6, 1 - 1e-6))
    z = e @ A.T
    return rankstep(z) if k.endswith("lhs") else z


def stats(o): return np.stack([o.mean(1), o.std(1, ddof=1), np.quantile(o, .9, axis=1, method="median_unbiased")], 1)


ref = np.concatenate([out(mean + sd * (rng.standard_normal((20000, D)) @ A.T)) for _ in range(10)])
R = stats(ref[None])[0]; sc = ref.std(0)
names = ["drift", "maxwind", "maxshear", "meanT"]; res = {}; gx = np.linspace(-6, 6, 1201); P = norm.cdf(gx)
for n in (10, 20, 40, 80):
    for k in ("iid", "anti", "lhs", "lat", "latlhs"):
        B, cs = [], []
        for _ in range(8):
            z = draw(k, n, 150); B.append((stats(out(mean + sd * z)) - R) / sc)
            F = (z[:20, :, ::8, None] <= gx).mean(1); cs.append(((F - P) ** 2).sum(-1).mean() * (gx[1] - gx[0]))
        B = np.concatenate(B); q = np.sqrt((B ** 2).mean(0)); bi = B.mean(0); res[k, n] = q, np.mean(cs)
        print(n, f"{k:7s}", "CRPS surplus / perfect CRPS %.4f |" % (np.mean(cs) * np.sqrt(np.pi)), " ".join(f"{names[j]} m{q[0, j]:.3f} s{q[1, j]:.3f} q{q[2, j]:.3f} (bias s{bi[1, j]:+.3f} q{bi[2, j]:+.3f})" for j in range(4)))
print("\nRULE: rms over mean, sd, q90, per outcome: scheme at n = 10 against iid at n = 40")
t = lambda k, n: np.sqrt((res[k, n][0] ** 2).mean(0))
for k in ("anti", "lhs", "lat", "latlhs"):
    print(k, " ".join(f"{names[j]} {t(k, 10)[j]:.3f} vs {t('iid', 40)[j]:.3f} (iid10 {t('iid', 10)[j]:.3f})" for j in range(4)), "wins", (t(k, 10) <= t("iid", 40)).sum(), "CRPS surplus ratio %.2f" % (res[k, 10][1] / res["iid", 10][1]))
