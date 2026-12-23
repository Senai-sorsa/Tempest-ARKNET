"""Vertical-generator diagnostic (CPU, 2019-21 B5 bench only, prints only): gentler member rearrangements than cov_ceiling.py.
band_all / band_T : low-rank map that moves only the correlations between band-mean anomalies (12 numbers / T's 4), leave one year out
shuf_small        : small-scale part (level minus 5-level running mean) taken from another member of the same case, per variable and height block
shuf_all          : control, whole variables shuffled across members (destroys u-v-T coupling only)
Marginal sd per level is restored after each map. Usage: PYTHONPATH=. python band_maps.py <b5 arm> [seed]"""
import sys
import numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE

arm = sys.argv[1]; rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
B = "data/kit/rebuild/"; V, H = RE.V, RE.H; nh = len(H)
c = pd.read_csv(B + "b5_cases.csv"); assert c.year.between(2019, 2021).all()
zt, zm = np.load(B + "b5_truth.npz"), np.load(B + f"b5_{arm}.npz")
assert list(zt["case"]) == c.case.tolist() == list(zm["case"])
y, x = (np.concatenate([z[v] for v in V], -1).astype(np.float32) for z in (zt, zm))
n, M, D = x.shape; mu, sd = x.mean(1, keepdims=True), x.std(1, ddof=1, keepdims=True)
e = (x - mu) / sd; r = (y - mu[:, 0]) / sd[:, 0]
yr, st = c.year.to_numpy(), c.station.to_numpy(); full = np.isfinite(r).all(1)
G = np.stack([np.where(np.arange(D) // nh == i, np.tile(j, 3), 0) / j.sum() for i in range(3) for j in RE.BAND.values()], 1).astype(np.float32)
root = lambda S, p: (lambda w, Q: (Q * np.clip(w, 1e-8, None) ** p) @ Q.T)(*np.linalg.eigh(S))
restore = lambda q: q / q.std(1, ddof=1, keepdims=True)
arms = {}
for name, use in (("band_all", np.arange(12)), ("band_T", np.arange(8, 12))):
    out = np.empty_like(x)
    for q in np.unique(yr):
        tr, te = yr != q, yr == q
        g = e[tr] @ G[:, use]; g = g.reshape(-1, len(use)).astype(float); gr = (r[tr & full] @ G[:, use]).astype(float)
        S0, S1 = np.cov(g.T), np.corrcoef(gr.T); d = np.sqrt(np.diag(S0)); S1 = S1 * d * d[:, None]     # same band variances, observed correlations
        h, hi = root(S0, .5), root(S0, -.5); A = hi @ root(h @ S1 @ h, .5) @ hi
        lift = np.linalg.solve(S0, g.T @ e[tr].reshape(-1, D) / len(g)).astype(np.float32)               # regression of each level on the band means
        ge = e[te] @ G[:, use]; out[te] = restore(e[te] + (ge @ (A - np.eye(len(use))).astype(np.float32)) @ lift)
        if q == 2021:
            print(name, "member band corr\n", np.corrcoef(g.T).round(2)[-4:, -4:], "\nresidual band corr\n", np.corrcoef(gr.T).round(2)[-4:, -4:], "n", len(gr))
    arms[name] = mu + sd * out
K = np.array([[1.0 if abs(i - j) <= 2 else 0 for j in range(nh)] for i in range(nh)]); K = (K / K.sum(1, keepdims=True)).astype(np.float32)
sm = np.concatenate([e[..., i * nh:(i + 1) * nh] @ K.T for i in range(3)], -1); small = e - sm; mixed = small.copy()
for i in range(3):
    for hs in np.array_split(np.arange(nh), 8):
        p = np.argsort(rng.random((n, M)), 1); mixed[..., i * nh + hs] = np.take_along_axis(small[..., i * nh + hs], p[..., None], 1)
arms["shuf_small"] = mu + sd * restore(sm + mixed)
sh = e.copy()
for i in range(3):
    p = np.argsort(rng.random((n, M)), 1); sh[..., i * nh:(i + 1) * nh] = np.take_along_axis(e[..., i * nh:(i + 1) * nh], p[..., None], 1)
arms["shuf_all"] = mu + sd * sh
dct = lambda a: {v: a[..., i * nh:(i + 1) * nh] for i, v in enumerate(V)}
Y = dct(y); cm_, cs_, fin = np.nanmean(y, 0), np.nanstd(y, 0), np.isfinite(y)


def allscores(a):
    X, out = dct(a), {}
    for s0 in range(0, n, 128):
        for k_, q_ in RE.scores(X, Y, np.arange(s0, min(n, s0 + 128))).items():
            out.setdefault(k_, []).append(q_)
    out = {k_: np.concatenate(q_) for k_, q_ in out.items()}
    z, q = np.where(fin, (y - cm_) / cs_, 0), np.where(fin[:, None], (a - cm_) / cs_, 0).astype(np.float32)
    out["energy uvT"] = np.sqrt(((q - z[:, None]) ** 2).sum(-1)).mean(1) - .5 * np.sqrt(((q[:, :50] - q[:, 50:]) ** 2).sum(-1)).mean(1)
    hz = RE.JET.nonzero()[0]; hz = hz[H[hz] >= 0]                                      # layer thickness proxy: difference of band means, T upper minus lower
    for nm, a_, b_ in (("T 1-5 minus 12-18", "1-5 km", "12-18 km"), ("T 5-12 minus 12-18", "5-12 km", "12-18 km")):
        f = lambda t: t[..., RE.BAND[a_]].mean(-1) - t[..., RE.BAND[b_]].mean(-1)
        out[f"dT {nm}"] = RE.EG.crps(f(X["T"])[..., None], f(Y["T"])[:, None])[:, 0]
        out[f"sumT {nm}"] = RE.EG.crps((X["T"][..., RE.BAND[a_]].mean(-1) + X["T"][..., RE.BAND[b_]].mean(-1))[..., None], (Y["T"][:, RE.BAND[a_]].mean(-1) + Y["T"][:, RE.BAND[b_]].mean(-1))[:, None])[:, 0]
    return out


base = allscores(x); us, gi = np.unique(st, return_inverse=True)
W = np.stack([np.bincount(rng.integers(0, len(us), len(us)), minlength=len(us)) for _ in range(1000)])[:, gi].astype(float)
res = {k: allscores(a) for k, a in arms.items()}
print(f"{arm}: % change vs raw [95 % CI, station bootstrap]\n{'cell':24s}" + "".join(f"{k:>24s}" for k in arms))
for met, b in base.items():
    s = f"{met:24s}"
    for k in arms:
        d = res[k][met]; g = np.isfinite(d) & np.isfinite(b)
        t = lambda w: 100 * ((w[..., g] @ d[g]) / (w[..., g] @ b[g]) - 1)
        lo, hi = np.percentile(t(W), [2.5, 97.5]); s += f"{t(np.ones(n)):+8.2f} [{lo:+5.2f},{hi:+5.2f}]"
    print(s)
