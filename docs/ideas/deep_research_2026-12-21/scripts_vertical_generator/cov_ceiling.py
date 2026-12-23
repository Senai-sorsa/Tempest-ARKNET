"""Vertical-generator diagnostic (CPU, 2019-21 B5 bench only, prints only).
1. member vs observed-residual dependence between levels (roughness, conditional-on-neighbours variance, step build-up, rank);
2. ceiling of a condition-free change of the member covariance: leave-one-year-out linear maps of member anomalies.
Usage: PYTHONPATH=. python cov_ceiling.py <b5 arm> [seed]"""
import sys
import numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE

arm = sys.argv[1]
rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
B = "data/kit/rebuild/"
V, H = RE.V, RE.H
nh = len(H)
c = pd.read_csv(B + "b5_cases.csv")
assert c.year.between(2019, 2021).all()
zt, zm = np.load(B + "b5_truth.npz"), np.load(B + f"b5_{arm}.npz")
assert list(zt["case"]) == c.case.tolist() == list(zm["case"])
y = np.concatenate([zt[v] for v in V], -1).astype(np.float32)
x = np.concatenate([zm[v] for v in V], -1).astype(np.float32)
n, M, D = x.shape
mu, sd = x.mean(1), x.std(1, ddof=1)
e = (x - mu[:, None]) / sd[:, None]
r = (y - mu) / sd / np.sqrt(1 + 1 / M)
yr, st = c.year.to_numpy(), c.station.to_numpy()


def pair_cov(q):
    ok = np.isfinite(q)
    z = np.where(ok, q, 0).astype(np.float64)
    k = ok.T.astype(float) @ ok
    return z.T @ z / np.maximum(k, 1)


def mem_cov(q):
    q = q[:, ::4].reshape(-1, D).astype(np.float64)
    return q.T @ q / len(q)


def psd(S, lo=1e-5):
    w, Q = np.linalg.eigh((S + S.T) / 2)
    return (Q * np.clip(w, lo, None)) @ Q.T


def root(S, p):
    w, Q = np.linalg.eigh(S)
    return (Q * np.clip(w, 1e-8, None) ** p) @ Q.T


def ot(S0, S1):
    """symmetric map A with A S0 A = S1"""
    h, hi = root(S0, .5), root(S0, -.5)
    return hi @ root(psd(h @ S1 @ h, 1e-10), .5) @ hi


def corr(S):
    d = np.sqrt(np.diag(S))
    return S / d / d[:, None]


print(f"arm {arm}, n {n}, M {M}, D {D}; share finite truth {np.isfinite(y).mean():.3f}")
w = np.linalg.svd(e[::15], compute_uv=False) ** 2
cw = np.cumsum(w / w.sum(1, keepdims=True), 1)
print("PCs per case for 90/95/99/99.9 % of standardised member variance (99 max):", [int(np.median((cw < q).sum(1) + 1)) for q in (.9, .95, .99, .999)])
one = x[np.arange(n), rng.integers(0, M, n)]          # one member per case: same sampling as the truth
one = np.where(np.isfinite(y), one, np.nan)
w1 = (H[2:] - H[1:-1]) / (H[2:] - H[:-2])
d2 = lambda q: q[:, 1:-1] - w1 * q[:, :-2] - (1 - w1) * q[:, 2:]
for i, v in enumerate(V):
    s = slice(i * nh, (i + 1) * nh)
    a, b = np.nanvar(d2(y[:, s]), 0), np.nanvar(d2(one[:, s]), 0)
    print(f"{v} 2nd-difference sd ratio member/truth:", {k: round(float(np.sqrt(b[j[1:-1]].mean() / a[j[1:-1]].mean())), 2) for k, j in RE.BAND.items()})
for i, v in enumerate(V):
    s = slice(i * nh, (i + 1) * nh)
    ok = np.isfinite(r[:, s]).all(1)
    rr, ee = r[ok][:, s].astype(float), e[ok, 0][:, s].astype(float)
    f = lambda q: 1 / np.diag(np.linalg.inv(np.cov(q.T) + 1e-5 * np.eye(nh))) / q.var(0)
    a, b = f(rr), f(ee)
    print(f"{v} n {ok.sum()} variance share not explained by the other levels, truth | member:", {k: (round(float(a[j].mean()), 4), round(float(b[j].mean()), 4)) for k, j in RE.BAND.items()})
Cr, Ce = corr(pair_cov(r)), corr(mem_cov(e))
phys_r, phys_e = y - mu, np.where(np.isfinite(y), x[:, 0] - mu, np.nan)
P = [("0-1 km", "1-5 km"), ("0-1 km", "5-12 km"), ("0-1 km", "12-18 km"), ("1-5 km", "5-12 km"), ("1-5 km", "12-18 km"), ("5-12 km", "12-18 km")]
for i, v in enumerate(V):
    o = i * nh
    g = lambda C, a, b: float(C[np.ix_(o + np.flatnonzero(RE.BAND[a]), o + np.flatnonzero(RE.BAND[b]))].mean())
    print(f"{v} level corr truth residual | member:", {f"{a[:-3]}/{b[:-3]}": (round(g(Cr, a, b), 2), round(g(Ce, a, b), 2)) for a, b in P})
    for nm, q in (("truth", phys_r), ("member", phys_e)):
        q = q[:, o:o + nh]
        vi = np.cumsum(np.nanvar(np.diff(q, axis=1), 0))
        lv = np.nanvar(q - q[:, :1], 0)[1:]
        print(f"   {nm}: Var(x_z - x_10m) / sum of step variances at 1, 5, 12, 18 km:", [round(float(lv[k] / vi[k]), 2) for k in (int(np.argmin(abs(H[1:] - t))) for t in (1000, 5000, 12000, 18000))])
print("sd ratio residual/member:", {f"{v} {k}": round(float(np.sqrt(np.nanmean(r[:, i * nh:(i + 1) * nh][:, j] ** 2))), 2) for i, v in enumerate(V) for k, j in RE.BAND.items()})

arms = {k: np.empty_like(x) for k in ("infl", "corr", "corr_block", "both", "nugget")}
for q in np.unique(yr):
    tr, te = yr != q, yr == q
    C0 = psd(corr(mem_cov(e[tr])))
    Sr = pair_cov(r[tr])
    k = np.sqrt(np.diag(Sr)).astype(np.float32)
    C1 = psd(corr(psd(.85 * corr(Sr) + .15 * C0)))
    blk = np.kron(np.eye(3), np.ones((nh, nh)))
    Cb = psd(corr(psd(C1 * blk + C0 * (1 - blk))))
    A, Ab = ot(C0, C1).astype(np.float32), ot(C0, Cb).astype(np.float32)
    ng = np.clip(1 / np.diag(np.linalg.inv(C1)) - 1 / np.diag(np.linalg.inv(C0)), 0, .5).astype(np.float32)
    S, m0, ee = sd[te][:, None], mu[te][:, None], e[te]
    arms["infl"][te] = m0 + S * ee * k
    arms["corr"][te] = m0 + S * (ee @ A)
    arms["corr_block"][te] = m0 + S * (ee @ Ab)
    arms["both"][te] = m0 + S * (ee @ A) * k
    arms["nugget"][te] = m0 + S * (np.sqrt(1 - ng) * ee + np.sqrt(ng) * rng.standard_normal(ee.shape, np.float32))
print("nugget share by var (mean over levels):", [round(float(ng[i * nh:(i + 1) * nh].mean()), 4) for i in range(3)])
dct = lambda a: {v: a[..., i * nh:(i + 1) * nh] for i, v in enumerate(V)}
Y = dct(y)
cm_, cs_, fin = np.nanmean(y, 0), np.nanstd(y, 0), np.isfinite(y)


def allscores(a):
    X, out = dct(a), {}
    for s0 in range(0, n, 128):
        for k_, q_ in RE.scores(X, Y, np.arange(s0, min(n, s0 + 128))).items():
            out.setdefault(k_, []).append(q_)
    out = {k_: np.concatenate(q_) for k_, q_ in out.items()}
    out.update(RE.tails(X, Y, np.arange(n), st))
    z = np.where(fin, (y - cm_) / cs_, 0)
    q = np.where(fin[:, None], (a - cm_) / cs_, 0).astype(np.float32)
    out["energy uvT"] = np.sqrt(((q - z[:, None]) ** 2).sum(-1)).mean(1) - .5 * np.sqrt(((q[:, :50] - q[:, 50:]) ** 2).sum(-1)).mean(1)
    return out


base = allscores(x)
us, gi = np.unique(st, return_inverse=True)
W = np.stack([np.bincount(rng.integers(0, len(us), len(us)), minlength=len(us)) for _ in range(1000)])[:, gi].astype(float)
res = {k: allscores(a) for k, a in arms.items()}
print("\n% change vs raw model (station bootstrap 95 % CI), leave-one-year-out fit\n" + f"{'cell':22s}" + "".join(f"{k:>24s}" for k in arms))
for met, b in base.items():
    s = f"{met:22s}"
    for k in arms:
        d = res[k][met]
        g = np.isfinite(d) & np.isfinite(b)
        t = lambda w: 100 * ((w[..., g] @ d[g]) / (w[..., g] @ b[g]) - 1)
        lo, hi = np.percentile(t(W), [2.5, 97.5])
        s += f"{t(np.ones(n)):+8.2f} [{lo:+5.2f},{hi:+5.2f}]"
    print(s)
